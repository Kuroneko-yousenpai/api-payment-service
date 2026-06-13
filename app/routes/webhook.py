from decimal import Decimal, InvalidOperation

from sanic import Blueprint
from sanic import json as sanic_json
from sanic.request import Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.database import async_session
from app.models import Account, Transaction, User
from app.services.auth import verify_webhook_signature
from app.config import SECRET_KEY

webhook_bp = Blueprint("webhook", url_prefix="/api")


@webhook_bp.post("/webhook/payment")
async def payment_webhook(request: Request):
    data = request.json
    if not data:
        return sanic_json({"error": "JSON body required"}, status=400)

    required = ["transaction_id", "user_id", "account_id", "amount", "signature"]
    missing = [f for f in required if f not in data]
    if missing:
        return sanic_json({"error": f"Missing fields: {', '.join(missing)}"}, status=400)

    transaction_id = str(data["transaction_id"]).strip()
    signature = str(data["signature"]).strip()

    try:
        user_id = int(data["user_id"])
        account_id = int(data["account_id"])
        amount = Decimal(str(data["amount"]))
    except (ValueError, TypeError, InvalidOperation):
        return sanic_json({"error": "Invalid types for user_id, account_id, or amount"}, status=400)

    if amount <= 0:
        return sanic_json({"error": "Amount must be positive"}, status=400)

    if not verify_webhook_signature(
        transaction_id=transaction_id,
        account_id=account_id,
        user_id=user_id,
        amount=data["amount"],
        signature=signature,
        secret_key=SECRET_KEY,
    ):
        return sanic_json({"error": "Invalid signature"}, status=400)

    async with async_session() as session:
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if not user:
            return sanic_json({"error": "User not found"}, status=404)

        tx_result = await session.execute(
            select(Transaction).where(Transaction.transaction_id == transaction_id)
        )
        if tx_result.scalar_one_or_none():
            return sanic_json(
                {"error": "Transaction already processed", "transaction_id": transaction_id},
                status=409,
            )

        acc_result = await session.execute(
            select(Account).where(
                Account.id == account_id,
                Account.user_id == user_id,
            )
        )
        account = acc_result.scalar_one_or_none()

        if not account:
            account = Account(id=account_id, user_id=user_id, balance=Decimal("0.00"))
            session.add(account)
            await session.flush()

        transaction = Transaction(
            transaction_id=transaction_id,
            account_id=account.id,
            user_id=user_id,
            amount=amount,
        )
        session.add(transaction)

        account.balance += amount

        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()
            return sanic_json(
                {"error": "Transaction already processed (concurrent request)"},
                status=409,
            )

    return sanic_json({
        "message": "Payment processed successfully",
        "transaction_id": transaction_id,
        "account_id": account.id,
        "new_balance": str(account.balance),
    })
