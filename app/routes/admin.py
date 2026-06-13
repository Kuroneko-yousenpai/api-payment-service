from sanic import Blueprint
from sanic import json as sanic_json
from sanic.request import Request
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import async_session
from app.models import Admin, User, Account
from app.middleware.auth import require_auth
from app.services.auth import verify_password, create_access_token, hash_password

admin_bp = Blueprint("admin", url_prefix="/api/admin")


@admin_bp.post("/login")
async def admin_login(request: Request):
    data = request.json
    if not data:
        return sanic_json({"error": "JSON body required"}, status=400)

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return sanic_json({"error": "email and password are required"}, status=400)

    async with async_session() as session:
        result = await session.execute(
            select(Admin).where(Admin.email == email, Admin.is_active == True)
        )
        admin = result.scalar_one_or_none()

    if not admin or not verify_password(password, admin.hashed_password):
        return sanic_json({"error": "Invalid email or password"}, status=401)

    token = create_access_token(admin.id, role="admin")
    return sanic_json({"access_token": token, "token_type": "bearer"})


@admin_bp.get("/me")
@require_auth(role="admin")
async def get_me(request: Request):
    async with async_session() as session:
        result = await session.execute(select(Admin).where(Admin.id == request.ctx.user_id))
        admin = result.scalar_one_or_none()

    if not admin:
        return sanic_json({"error": "Admin not found"}, status=404)

    return sanic_json({
        "id": admin.id,
        "email": admin.email,
        "full_name": admin.full_name,
    })


@admin_bp.get("/users")
@require_auth(role="admin")
async def list_users(request: Request):
    async with async_session() as session:
        result = await session.execute(
            select(User).options(selectinload(User.accounts))
        )
        users = result.scalars().all()

    return sanic_json([
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat(),
            "accounts": [
                {
                    "id": acc.id,
                    "balance": str(acc.balance),
                    "created_at": acc.created_at.isoformat(),
                }
                for acc in u.accounts
            ],
        }
        for u in users
    ])


@admin_bp.post("/users")
@require_auth(role="admin")
async def create_user(request: Request):
    data = request.json
    if not data:
        return sanic_json({"error": "JSON body required"}, status=400)

    email = data.get("email", "").strip().lower()
    full_name = data.get("full_name", "").strip()
    password = data.get("password", "")

    if not email or not full_name or not password:
        return sanic_json({"error": "email, full_name and password are required"}, status=400)

    async with async_session() as session:
        existing = await session.execute(select(User).where(User.email == email))
        if existing.scalar_one_or_none():
            return sanic_json({"error": "Email already in use"}, status=409)

        user = User(
            email=email,
            full_name=full_name,
            hashed_password=hash_password(password),
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

    return sanic_json({
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat(),
    }, status=201)


@admin_bp.put("/users/<user_id:int>")
@require_auth(role="admin")
async def update_user(request: Request, user_id: int):
    data = request.json
    if not data:
        return sanic_json({"error": "JSON body required"}, status=400)

    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return sanic_json({"error": "User not found"}, status=404)

        if "email" in data:
            new_email = data["email"].strip().lower()
            # Check uniqueness if changing email
            if new_email != user.email:
                existing = await session.execute(select(User).where(User.email == new_email))
                if existing.scalar_one_or_none():
                    return sanic_json({"error": "Email already in use"}, status=409)
            user.email = new_email

        if "full_name" in data:
            user.full_name = data["full_name"].strip()

        if "password" in data:
            user.hashed_password = hash_password(data["password"])

        if "is_active" in data:
            user.is_active = bool(data["is_active"])

        await session.commit()
        await session.refresh(user)

    return sanic_json({
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat(),
    })


@admin_bp.delete("/users/<user_id:int>")
@require_auth(role="admin")
async def delete_user(request: Request, user_id: int):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return sanic_json({"error": "User not found"}, status=404)

        await session.delete(user)
        await session.commit()

    return sanic_json({"message": f"User {user_id} deleted successfully"})
