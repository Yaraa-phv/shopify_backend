# E-Commerce REST API (FastAPI + Python 3.11)

Storefront + admin API built from the ShopFront flowchart and schema.
Covers auth, catalog, cart, checkout, orders, and the admin dashboard.

## Structure

```
app/
├── main.py                 # FastAPI app, routers, startup seeding, exception handlers
├── config.py               # Settings from .env
├── database.py             # SQLAlchemy engine/session/Base + str_enum helper
├── deps.py                 # get_db, get_current_user, get_current_admin (HTTP Bearer)
├── security.py             # Password hashing + JWT access tokens
├── exception_handlers.py   # Friendly validation / DB / unexpected-error responses
│
├── models/                 # SQLAlchemy ORM
│   ├── user.py             # Roles, Users, UserAddresses, RefreshTokens (legacy table)
│   ├── category.py
│   ├── item.py             # Products, ProductImages, ProductVariants, Reviews
│   ├── cart.py
│   ├── order.py
│   ├── payment.py
│   ├── shipping.py
│   ├── promotion.py
│   └── setting.py
│
├── schemas/                # Pydantic request/response models (+ OpenAPI enums/selects)
│   ├── user.py, category.py, item.py, cart.py, order.py, admin.py, types.py
│
├── services/               # Business logic (routers call these)
│   ├── auth_service.py
│   ├── user_service.py
│   ├── cart_service.py
│   ├── checkout_service.py
│   ├── category_service.py
│   ├── product_service.py
│   ├── order_service.py
│   └── admin_service.py
│
└── routes/                 # Thin HTTP layer only
    ├── auth.py             # /auth/*  (register, login, logout, me)
    ├── users.py            # /users/me, /users/me/addresses
    ├── categories.py       # /categories
    ├── items.py            # /products (+ variants, reviews, /upload)
    ├── cart.py             # /cart  (includes computed `total`)
    ├── checkout.py         # /checkout/{address,shipping,payment,confirm}
    ├── orders.py           # /orders (customer history)
    └── admin.py            # /admin/{dashboard,orders,customers,analytics,settings}
```

Layering: **route → service → model/DB**. Keep HTTP concerns in `routes/`;
put queries and business rules in `services/`.

## Setup

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
# If SSL errors on pip, add:
#   --trusted-host pypi.org --trusted-host files.pythonhosted.org --trusted-host pypi.python.org

cp .env.example .env
# Edit .env: SECRET_KEY, DATABASE_URL (Postgres recommended)

uvicorn app.main:app --reload
```

Open Swagger UI: [http://localhost:8000/docs](http://localhost:8000/docs)

### Dependencies note

`requirements.txt` should include `psycopg2-binary` when using Postgres/Neon.
SQLAlchemy uses it for `postgresql://...` URLs.

## Environment

| Variable | Default | Meaning |
|----------|---------|---------|
| `DATABASE_URL` | `sqlite:///./ecommerce.db` | SQLAlchemy connection string |
| `SECRET_KEY` | (change me) | JWT signing secret |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_DAYS` | `7` | Access token lifetime |
| `UPLOAD_DIR` | `./uploads` | Product image upload folder |

Postgres / Neon example:

```env
DATABASE_URL=postgresql://user:pass@host:5432/dbname?sslmode=require
```

Or with an explicit driver:

```env
DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/ecommerce
```

## Startup seeding

On first run the app creates tables and seeds:

- Roles: `Admin`, `Customer`
- Default admin: **admin@shopfront.dev** / **ChangeMe123!**
- Shipping methods: `standard` ($9.99, ~5 days), `express` ($19.99, ~2 days)

Change the admin password before any shared/non-local use.

## Auth

- Scheme: **HTTP Bearer** (Swagger → Authorize → paste `access_token` only).
- `POST /auth/register` — creates a Customer + empty cart.
- `POST /auth/login` — returns a long-lived access token (default **7 days**).
  ```json
  { "access_token": "...", "token_type": "bearer" }
  ```
- Refresh tokens are **not** used. Adjust lifetime via `ACCESS_TOKEN_EXPIRE_DAYS`.
- `POST /auth/logout` — client-side only (discard the token).
- `GET /auth/me` / `GET /users/me` — profile + addresses; backfills `phone` from
  an address when profile phone is empty.
- Admin routes use `get_current_admin` (`role.name == "Admin"`).

## Checkout flow

Run these in order (same server process; in-memory step state is lost on reload):

1. `POST /checkout/address` — saves address (also syncs profile `phone`)
2. `POST /checkout/shipping` — body uses a select, not a UUID:
   ```json
   { "shippingMethod": "standard" }
   ```
3. `POST /checkout/payment` — e.g. `{ "paymentMethod": "Card", "paymentToken": null }`
4. `POST /checkout/confirm` — creates order, clears cart  

If address/shipping were cleared by a reload, confirm falls back to the user’s
latest saved address and `standard` shipping. Payment must still be submitted
in the current process.

Payment is **simulated** (always succeeds). `paymentToken` is optional and not
validated (placeholder for a real gateway token).

## Cart

`GET /cart` (and other cart responses) include a computed `total` = sum of
item `subtotal`s.

## Admin dashboard

`GET /admin/dashboard` excludes **Cancelled** orders from `total_orders`,
`total_revenue`, and average order value.

## OpenAPI enums / selects

Enum request fields and query params are documented so Swagger shows dropdowns,
for example:

- Shipping: `standard` | `express`
- Payment: `Card` | `PayPal` | `Bank` | `Cash`
- Product sort: `newest` | `price_asc` | `price_desc`
- Order / product / category status filters and updates

## Errors

Global handlers (`exception_handlers.py`) return clear JSON instead of raw
stack traces:

| Situation | Typical status | `detail` style |
|-----------|----------------|----------------|
| Validation / wrong enum | `422` | Field-level `errors` list |
| Auth / business rule | `4xx` | Plain message |
| DB conflict (duplicate, FK) | `409` | Friendly conflict message |
| Bad DB value | `400` | Invalid data message |
| DB unavailable | `503` | Try again later |
| Unexpected bug | `500` | Generic message (details in server logs only) |

## Deploy on Render

This repo is ready for a **Web Service** deploy.

### 1. Push only this folder (clean)

Do **not** commit `.env`, `venv/`, `__pycache__/`, or `*.db`.  
A hardened `.gitignore` is included. Confirm before the first push:

```bash
git status
# should NOT list .env or venv/
```

### 2. Create the service

1. [Render Dashboard](https://dashboard.render.com) → **New** → **Web Service**
2. Connect the GitHub repo (root = this `ecommerce-api` folder, or set
   **Root Directory** to `ecommerce-api` if the repo is a monorepo)
3. Settings:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`  
     (also defined in `Procfile`)

> **Important:** Do **not** use Python 3.14 on Render. This stack needs **3.11**
> (prebuilt wheels). Without that, `pydantic-core` tries to compile Rust and the
> build fails with a read-only filesystem error.

### 3. Environment variables (Render → Environment)

| Key | Value |
|-----|--------|
| `PYTHON_VERSION` | `3.11.11` (**required** — stops Render from using 3.14) |
| `DATABASE_URL` | Your Neon/Render Postgres URL (`postgres://` is OK — auto-normalized) |
| `SECRET_KEY` | Long random string (required in production) |
| `ALGORITHM` | `HS256` |
| `ACCESS_TOKEN_EXPIRE_DAYS` | `7` |
| `UPLOAD_DIR` | `/tmp/uploads` (Render disk is ephemeral; uploads won’t persist across deploys) |

For Neon, prefer a URL with `sslmode=require`. If `channel_binding=require`
causes connection errors on Render, remove that query param from the URL.

### 4. After deploy

- Health: `GET https://<your-service>.onrender.com/`
- Docs: `https://<your-service>.onrender.com/docs`
- Default admin (seeded on first boot): `admin@shopfront.dev` / `ChangeMe123!`  
  **Change this password** after first login.

### Notes for Render

- Free tier spins down after idle; the first request can be slow.
- Uploaded product images on the free filesystem are **not durable** — use
  S3/Cloudinary for real media later.
- Checkout step state is in-memory per instance; fine for demos, not for
  multi-instance production.

## Known simplifications

- Checkout step state is **in-memory** (`checkout_service`); use Redis/DB for
  production multi-worker deploys.
- No real payment gateway — confirm always marks payment Success.
- Shipping methods / coupons have no admin CRUD; shipping is seeded on startup.
- Prefer Postgres/Neon for real data; SQLite remains fine for quick local demos.
- Local disk uploads are ephemeral on Render.
