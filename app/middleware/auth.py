from functools import wraps
from sanic import json as sanic_json
from sanic.request import Request

from app.services.auth import decode_token


def require_auth(role: str = None):
    def decorator(f):
        @wraps(f)
        async def decorated_function(request: Request, *args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return sanic_json({"error": "Missing or invalid Authorization header"}, status=401)

            token = auth_header[len("Bearer "):]
            payload = decode_token(token)

            if payload is None:
                return sanic_json({"error": "Invalid or expired token"}, status=401)

            if role and payload.get("role") != role:
                return sanic_json({"error": "Forbidden: insufficient permissions"}, status=403)

            request.ctx.user_id = int(payload["sub"])
            request.ctx.role = payload["role"]

            return await f(request, *args, **kwargs)
        return decorated_function
    return decorator
