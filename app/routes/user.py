from sanic import Blueprint
from sanic import json as sanic_json
from sanic.request import Request
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import async_session
from app.models import User, Account, Transaction
from app.middleware.auth import require_auth
from app.services.auth import verify_password, create_access_token

user_bp = Blueprint("user", url_prefix="/api/user")


@user_bp.post("/login")
async def user_login(request: Request):
    data = request.json
    if not data:
        return sanic_json({"error": "JSON body required"}, status=400)

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return sanic_json({"error": "email and password are required"}, status=400)

    async with async_session() as session:
        result = await session.execute(select(User).where(User.email == email, User.is_active == True))
        user = result.scalar_one_or_none()

    if not user or not verify_password(password, user.hashed_password):
        return sanic_json({"error": "Invalid email or password"}, status=401)

    token = create_access_token(user.id, role="user")
    return sanic_json({"access_token": token, "token_type": "bearer"})


@user_bp.get("/me")
@require_auth(role="user")
async def get_me(request: Request):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.id == request.ctx.user_id))
        user = result.scalar_one_or_none()

    if not user:
        return sanic_json({"error": "User not found"}, status=404)

    return sanic_json({
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
    })


@user_bp.get("/accounts")
@require_auth(role="user")
async def get_accounts(request: Request):
    async with async_session() as session:
        result = await session.execute(
            select(Account).where(Account.user_id == request.ctx.user_id)
        )
        accounts = result.scalars().all()

    return sanic_json([
        {
            "id": acc.id,
            "balance": str(acc.balance),
            "created_at": acc.created_at.isoformat(),
        }
        for acc in accounts
    ])


@user_bp.get("/payments")
@require_auth(role="user")
async def get_payments(request: Request):
    async with async_session() as session:
        result = await session.execute(
            select(Transaction).where(Transaction.user_id == request.ctx.user_id)
            .order_by(Transaction.created_at.desc())
        )
        transactions = result.scalars().all()

    return sanic_json([
        {
            "id": tx.id,
            "transaction_id": tx.transaction_id,
            "account_id": tx.account_id,
            "amount": str(tx.amount),
            "created_at": tx.created_at.isoformat(),
        }
        for tx in transactions
    ])
