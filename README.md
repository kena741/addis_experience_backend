# Addis Experience backend

FastAPI + SQLAlchemy (async) + PostgreSQL API for the Addis Experience apps: customer, provider (host), admin and website.

It follows the same layout as the TinaVerify backend (`zuludine-backend`):

```
app/
  api/                     FastAPI app factory, exception handlers
    v1/routers/            one router per area, thin: parse → call service → return schema
    v1/dependency.py       repository wiring, auth (current user / provider / admin)
  core/
    domain/<area>/         dataclass entities + repository interfaces (no SQLAlchemy)
    services/<area>_services/   business rules + Pydantic schemas
    security/              JWT (access + refresh) and bcrypt
  persistence/sqlalchemy/
    models/                Tables, imperatively mapped onto the domain entities
    repository_imp/        repository implementations
    migrations/            Alembic
  config.py                Dev / Staging / Prod settings from env vars
scripts/                   seed data, create an admin
tests/                     API tests (SQLite by default, Postgres with TEST_DATABASE_URL)
```

One request is one database transaction: repositories only `flush`, and `get_db_router` commits at the end or rolls back on error. So a booking payment either debits the wallet *and* marks the booking paid, or does neither.

## Run it

### With Docker

```bash
cp .env.example .env            # then set JWT_SECRET
docker compose up -d db
docker compose run --rm alembic upgrade head
docker compose run --rm app python -m scripts.seed
docker compose up app
```

API on http://localhost:8000, docs on http://localhost:8000/docs.

### Without Docker

Needs Python 3.12+, [uv](https://docs.astral.sh/uv/) and a Postgres database.

```bash
cp .env.example .env            # set DEVELOPMENT_DATABASE_URL and JWT_SECRET
uv sync
uv run alembic -c app/persistence/sqlalchemy/alembic.ini upgrade head
uv run python -m scripts.seed
uv run python -m scripts.create_admin --email you@example.com
uv run uvicorn app.main:app --reload
```

### Migrations

```bash
uv run alembic -c app/persistence/sqlalchemy/alembic.ini revision --autogenerate -m "describe change"
uv run alembic -c app/persistence/sqlalchemy/alembic.ini upgrade head
```

### Tests

```bash
uv run pytest                                   # SQLite
TEST_DATABASE_URL=postgresql+asyncpg://user@localhost:5432/addis_test uv run pytest   # Postgres (database is wiped)
```

## API

All routes are under `/api/v1`. Send `Authorization: Bearer <access_token>`. Money is in ETB, as JSON numbers.

| Area | Routes |
|---|---|
| Auth & profile | `POST /users/register`, `POST /users/login` (email or phone + password), `POST /users/refresh`, `GET/PATCH /users/me`, `POST /users/me/password` |
| Addresses | `GET/POST /users/me/addresses`, `PATCH/DELETE /users/me/addresses/{id}` |
| Favourites | `GET /users/me/favourites`, `PUT/DELETE /users/me/favourites/{experience_id}` |
| Categories | `GET /categories`; admin: `POST`, `PATCH /{id}`, `DELETE /{id}`, `GET /all` |
| Providers (hosts) | `GET /providers`, `GET /providers/{id}` (+ `/experiences`, `/reviews`), `POST /providers` (become a host), `GET/PATCH /providers/me`, `GET /providers/me/experiences`, `GET /providers/me/bookings` |
| Experiences | `GET /experiences` (search: `q`, `category_id`, `sub_category`, `provider_id`, `featured`, `min_price`, `max_price`, `sort`), `GET /experiences/{id}` (+ `/reviews`); host: `POST`, `PATCH /{id}`, `DELETE /{id}` |
| Bookings | `POST /bookings`, `GET /bookings`, `GET /bookings/{id}`; customer: `/pay`, `/cancel`; host: `/accept`, `/reject`, `/start`, `/complete` |
| Reviews | `POST /reviews` (completed bookings, once each) |
| Coupons | `GET /coupons`, `POST /coupons/validate`; admin: `POST`, `PATCH /{id}`, `DELETE /{id}`, `GET /all` |
| Wallet | `GET /wallet`, `GET /wallet/transactions`, `POST /wallet/top-up` (development only) |
| Chat | `POST /chats`, `GET /chats`, `GET/PATCH/DELETE /chats/{id}`, `/read`, `/clear`, `PUT /pin`, `GET/POST /chats/{id}/messages`, `PATCH/DELETE /chats/messages/{id}`, `POST /chats/messages/{id}/reactions` |
| Notifications | `GET /notifications`, `POST /notifications/read-all`, `POST /notifications/{id}/read`, `DELETE /notifications` |
| Banners | `GET /banners`, `POST /banners/{id}/click`; admin: `POST`, `PATCH /{id}`, `DELETE /{id}`, `GET /all` |
| Admin | `GET /admin/stats`, `GET/PATCH /admin/users`, `GET/PATCH /admin/providers` (verify / suspend), `PATCH /admin/experiences/{id}` (feature / hide), `GET /admin/bookings`, `POST /admin/bookings/{id}/cancel`, `POST /admin/wallets/{user_id}/adjust` |

### Booking lifecycle

```
pending ──accept──▶ accepted ──start (code)──▶ on_going ──complete──▶ completed
   │                   │
   └──cancel/reject────┴──▶ cancelled   (anything paid is refunded to the customer's wallet)
```

- Price is the experience's discounted price × quantity, minus any coupon.
- If the experience has `prepay_percent`, the customer can pay that deposit first (`option: "deposit"`) and the rest later (`option: "full"`).
- The customer sees a 4-digit `start_otp` and gives it to the host on arrival; the host can only start the booking with it.
- On completion the host's wallet is credited with what was paid in the app, minus `PLATFORM_COMMISSION_PERCENT`.

## Not built yet

- **Payment gateway** (Telebirr / Chapa). Payments come from the in-app wallet; outside development there is no way to top it up except an admin adjustment.
- **Phone OTP by SMS** for sign-up and password reset. Sign-in is email or phone + password.
- **File uploads**. Images, logos and voice notes are URLs.
- **Real-time chat and push notifications**. Clients poll `GET /chats/{id}/messages?after=…`.
