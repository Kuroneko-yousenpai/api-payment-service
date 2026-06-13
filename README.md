# Payment API

Асинхронный REST API-сервис для управления пользователями, счетами и платежами.

Сервис позволяет:
- авторизовывать пользователей и администраторов по JWT;
- управлять пользователями через административный интерфейс;
- обрабатывать входящие платежи через вебхук от сторонней платёжной системы;
- зачислять средства на счета пользователей с защитой от дублирования транзакций.

## Запуск

```bash
docker compose up --build
```

Сервис доступен на `http://localhost:8000`.

Для полного сброса окружения (включая данные БД):

```bash
docker compose down -v
docker compose up --build
```

## Учётные данные по умолчанию

Создаются автоматически при первом запуске через миграцию.

| Роль          | Email                 | Пароль     |
|---------------|-----------------------|------------|
| Пользователь  | user@example.com      | user1234   |
| Администратор | admin@example.com     | testpw123  |

## API

### Авторизация

```
POST /api/user/login
POST /api/admin/login
```

```json
{
  "email": "user@example.com",
  "password": "user1234"
}
```

Возвращает `access_token`. Все защищённые эндпоинты требуют заголовок:

```
Authorization: Bearer <access_token>
```

### Пользователь

```
GET /api/user/me         — профиль текущего пользователя
GET /api/user/accounts   — список счетов с балансами
GET /api/user/payments   — история платежей
```

### Администратор

```
GET    /api/admin/me              — профиль администратора
GET    /api/admin/users           — список всех пользователей со счетами
POST   /api/admin/users           — создать пользователя
PUT    /api/admin/users/{id}      — обновить пользователя
DELETE /api/admin/users/{id}      — удалить пользователя
```

### Вебхук платёжной системы

```
POST /api/webhook/payment
```

```json
{
  "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
  "user_id": 1,
  "account_id": 1,
  "amount": 100,
  "signature": "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
}
```

Подпись формируется как SHA256 от конкатенации значений в алфавитном порядке ключей и секретного ключа:

```
SHA256("{account_id}{amount}{transaction_id}{user_id}{secret_key}")
```

Одна транзакция зачисляется только один раз — повторный запрос с тем же `transaction_id` вернёт `409`.

## Запуск без Docker

```bash
psql -U postgres -c "CREATE DATABASE payment_api;"

pip install -r requirements.txt

cp .env.example .env

alembic upgrade head

python main.py
```

## Запуск тестов

```bash
psql -U postgres -c "CREATE DATABASE payment_api_test;"

pytest tests/ -v
```

## Стек

- Python 3.12
- Sanic 23.12
- SQLAlchemy 2 (async)
- asyncpg
- PostgreSQL 16
- Alembic
- bcrypt
- python-jose
- Docker Compose