from sanic import Sanic
from sanic import json as sanic_json

from app.routes.user import user_bp
from app.routes.admin import admin_bp
from app.routes.webhook import webhook_bp

app = Sanic("PaymentAPI")

app.blueprint(user_bp)
app.blueprint(admin_bp)
app.blueprint(webhook_bp)


@app.get("/health")
async def health_check(request):
    return sanic_json({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False, workers=1)