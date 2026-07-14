# Frontend API Guide — E-Commerce REST API

How to call every endpoint from a frontend (Next.js / React / plain JS).  
Auth uses **HTTP Bearer** (`Authorization: Bearer <access_token>`).

---

## 1. Base URL

| Environment | Base URL |
|-------------|----------|
| Local | `http://localhost:8000` |
| Render | `https://<your-service>.onrender.com` |

Set in the frontend env (example for Next.js):

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
# production:
# NEXT_PUBLIC_API_URL=https://your-api.onrender.com
```

Interactive docs: `{API_URL}/docs`

---

## 2. Shared fetch helper

```ts
// lib/api.ts
const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function setToken(token: string) {
  localStorage.setItem("access_token", token);
}

export function clearToken() {
  localStorage.removeItem("access_token");
}

type ApiOptions = {
  method?: string;
  body?: unknown;
  auth?: boolean; // default true for protected routes
  formData?: FormData; // for file upload
};

export async function api<T>(path: string, options: ApiOptions = {}): Promise<T> {
  const { method = "GET", body, auth = false, formData } = options;

  const headers: Record<string, string> = {};
  if (!formData) headers["Content-Type"] = "application/json";

  if (auth) {
    const token = getToken();
    if (!token) throw new Error("Not logged in");
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: formData ? formData : body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (res.status === 204) return undefined as T;

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.errors)
          ? data.errors.join("; ")
          : `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data as T;
}
```

**Rules**
- Public routes: `auth: false` (or omit).
- Protected / admin routes: `auth: true`.
- Paste **only** the token value in `Authorization` (no extra `Bearer` inside the stored string).

---

## 3. Auth

### Register (public)

`POST /auth/register`

```ts
await api("/auth/register", {
  method: "POST",
  body: {
    name: "Yaraa Doe",
    email: "yaraa@example.com",
    password: "Secret123!",
  },
});
```

### Login (public) → store token

`POST /auth/login`

```ts
const data = await api<{ access_token: string; token_type: string }>("/auth/login", {
  method: "POST",
  body: {
    email: "yaraa@example.com",
    password: "Secret123!",
  },
});
setToken(data.access_token);
```

### Me (auth)

`GET /auth/me` or `GET /users/me`

```ts
const user = await api("/auth/me", { auth: true });
// user.addresses, user.phone, user.role.name, ...
```

### Logout (auth)

`POST /auth/logout`

```ts
await api("/auth/logout", { method: "POST", auth: true });
clearToken();
```

**Default admin (seeded):** `admin@shopfront.dev` / `ChangeMe123!`

---

## 4. User profile & addresses (auth)

| Method | Path | Body |
|--------|------|------|
| `GET` | `/users/me` | — |
| `PUT` | `/users/me` | `{ first_name?, last_name?, phone?, avatar_url? }` |
| `GET` | `/users/me/addresses` | — |
| `POST` | `/users/me/addresses` | address fields below |
| `PUT` | `/users/me/addresses/{address_id}` | partial address fields |
| `DELETE` | `/users/me/addresses/{address_id}` | — |

Address create body:

```ts
await api("/users/me/addresses", {
  method: "POST",
  auth: true,
  body: {
    recipient_name: "Yaraa",
    phone: "012345678",
    address_line1: "Street 123",
    address_line2: null,
    city: "Phnom Penh",
    state: null,
    postal_code: "12000",
    country: "Cambodia",
    is_default: true,
  },
});
```

```ts
await api("/users/me", {
  method: "PUT",
  auth: true,
  body: { phone: "012345678", first_name: "Yaraa" },
});
```

---

## 5. Categories

| Method | Path | Auth |
|--------|------|------|
| `GET` | `/categories` | Public |
| `POST` | `/categories` | Admin |
| `PUT` | `/categories/{category_id}` | Admin |
| `DELETE` | `/categories/{category_id}` | Admin |

```ts
// List
const categories = await api("/categories");

// Create (admin)
await api("/categories", {
  method: "POST",
  auth: true,
  body: {
    name: "Shoes",
    description: "Footwear",
    image_url: null,
    parent_id: null,
  },
});

// Update status: ACTIVE | DISABLED
await api(`/categories/${id}`, {
  method: "PUT",
  auth: true,
  body: { status: "ACTIVE" },
});
```

---

## 6. Products (catalog)

### List (public)

`GET /products?page=1&limit=20&category=&keyword=&sort=`

| Query | Values |
|-------|--------|
| `page` | number ≥ 1 |
| `limit` | 1–100 |
| `category` | category UUID |
| `keyword` | search string |
| `sort` | `newest` \| `price_asc` \| `price_desc` |

```ts
const qs = new URLSearchParams({
  page: "1",
  limit: "20",
  sort: "newest",
  keyword: "shirt",
});
const catalog = await api(`/products?${qs}`);
// { items, page, limit, total }
```

### Detail / CRUD

| Method | Path | Auth |
|--------|------|------|
| `GET` | `/products/{product_id}` | Public |
| `POST` | `/products` | Admin |
| `PUT` | `/products/{product_id}` | Admin |
| `DELETE` | `/products/{product_id}` | Admin |
| `PATCH` | `/products/{product_id}/status` | Admin |

```ts
const product = await api(`/products/${productId}`);

// Admin create
await api("/products", {
  method: "POST",
  auth: true,
  body: {
    name: "Running Shoe",
    description: "Light and fast",
    categoryId: "<category-uuid>",
    price: 49.99,
    stock: 100,
    weight: 0.5,
    sku: "SHOE-001",
  },
});

// Status: ACTIVE | DRAFT | DISABLED
await api(`/products/${productId}/status`, {
  method: "PATCH",
  auth: true,
  body: { status: "ACTIVE" },
});
```

### Variants

| Method | Path | Auth |
|--------|------|------|
| `GET` | `/products/{product_id}/variants` | Public |
| `POST` | `/products/{product_id}/variants` | Admin |
| `PUT` | `/products/{product_id}/variants/{variant_id}` | Admin |
| `DELETE` | `/products/{product_id}/variants/{variant_id}` | Admin |

```ts
await api(`/products/${productId}/variants`, {
  method: "POST",
  auth: true,
  body: {
    sku: "SHOE-001-BLK-42",
    color: "Black",
    size: "42",
    additional_price: 0,
    stock: 20,
  },
});
```

### Reviews

| Method | Path | Auth |
|--------|------|------|
| `GET` | `/products/{product_id}/reviews` | Public |
| `POST` | `/products/{product_id}/reviews` | Customer |

```ts
await api(`/products/${productId}/reviews`, {
  method: "POST",
  auth: true,
  body: { rating: 5, title: "Great", comment: "Love it" },
});
```

### Upload image (admin)

`POST /upload` — `multipart/form-data` field name: `file`

```ts
const form = new FormData();
form.append("file", fileInput.files[0]);

const { image_url } = await api<{ image_url: string }>("/upload", {
  method: "POST",
  auth: true,
  formData: form,
});
// Use image_url on product thumbnail / image_url fields
// Full URL: `${API_URL}${image_url}`  e.g. http://localhost:8000/static/uploads/...
```

---

## 7. Cart (auth — customer)

| Method | Path | Body |
|--------|------|------|
| `GET` | `/cart` | — → includes `items` + computed `total` |
| `POST` | `/cart/items` | `{ productId, variantId, quantity }` |
| `PUT` | `/cart/items/{item_id}` | `{ quantity }` |
| `DELETE` | `/cart/items/{item_id}` | — |
| `POST` | `/cart/apply-promo` | `{ promoCode }` |

```ts
const cart = await api("/cart", { auth: true });

await api("/cart/items", {
  method: "POST",
  auth: true,
  body: {
    productId: "<product-uuid>",
    variantId: "<variant-uuid>",
    quantity: 2,
  },
});

await api(`/cart/items/${itemId}`, {
  method: "PUT",
  auth: true,
  body: { quantity: 3 },
});

await api(`/cart/items/${itemId}`, { method: "DELETE", auth: true });

const promo = await api("/cart/apply-promo", {
  method: "POST",
  auth: true,
  body: { promoCode: "SAVE10" },
});
// { valid, discount, message }
```

---

## 8. Checkout (auth — customer)

Run **in order** in the same session (server restart clears in-memory steps):

1. Address → 2. Shipping → 3. Payment → 4. Confirm

### Step 1 — Address

`POST /checkout/address`

```ts
const { address_id } = await api("/checkout/address", {
  method: "POST",
  auth: true,
  body: {
    recipient: "Yaraa Doe",
    address: "Street 123",
    city: "Phnom Penh",
    phone: "012345678",
    address_line2: null,
    state: null,
    postal_code: "12000",
    country: "Cambodia",
  },
});
```

### Step 2 — Shipping

`POST /checkout/shipping`

| `shippingMethod` | Meaning |
|------------------|---------|
| `standard` | ~5 days, $9.99 |
| `express` | ~2 days, $19.99 |

```ts
await api("/checkout/shipping", {
  method: "POST",
  auth: true,
  body: { shippingMethod: "standard" }, // or "express"
});
```

### Step 3 — Payment

`POST /checkout/payment`

| `paymentMethod` | `Card` \| `PayPal` \| `Bank` \| `Cash` |
|-----------------|----------------------------------------|

```ts
await api("/checkout/payment", {
  method: "POST",
  auth: true,
  body: {
    paymentMethod: "Card",
    paymentToken: null, // optional; not validated in this API
  },
});
```

### Step 4 — Confirm order

`POST /checkout/confirm` → creates order, clears cart

```ts
const order = await api("/checkout/confirm", {
  method: "POST",
  auth: true,
});
// order.order_number, order.total, order.items, ...
```

---

## 9. Customer orders (auth)

| Method | Path |
|--------|------|
| `GET` | `/orders` |
| `GET` | `/orders/{order_id}` |

```ts
const myOrders = await api("/orders", { auth: true });
const detail = await api(`/orders/${orderId}`, { auth: true });
```

Order `status` values: `Pending` \| `Paid` \| `Processing` \| `Shipped` \| `Delivered` \| `Cancelled`

---

## 10. Admin (auth — Admin role only)

All paths under `/admin/*` require a logged-in **Admin** token.

### Dashboard & analytics

```ts
const dashboard = await api("/admin/dashboard", { auth: true });
// { total_revenue, total_orders, total_customers, average_order_value }
// (Cancelled orders excluded from totals)

await api("/admin/analytics/revenue", { auth: true });
await api("/admin/analytics/sales", { auth: true });
await api("/admin/analytics/top-products?limit=10", { auth: true });
await api("/admin/analytics/conversion-rate", { auth: true });
```

### Orders

```ts
// Optional filter: Pending | Paid | Processing | Shipped | Delivered | Cancelled
const orders = await api("/admin/orders?status=Paid", { auth: true });
const order = await api(`/admin/orders/${orderId}`, { auth: true });

await api(`/admin/orders/${orderId}/status`, {
  method: "PATCH",
  auth: true,
  body: { status: "Shipped" },
});

await api(`/admin/orders/${orderId}/refund`, {
  method: "PATCH",
  auth: true,
  body: { reason: "Customer request" },
});
```

### Customers

```ts
const customers = await api("/admin/customers", { auth: true });
const customer = await api(`/admin/customers/${customerId}`, { auth: true });
const theirOrders = await api(`/admin/customers/${customerId}/orders`, { auth: true });
```

### Settings

```ts
const settings = await api("/admin/settings", { auth: true });

await api("/admin/settings", {
  method: "PUT",
  auth: true,
  body: { currency: "USD", tax_rate: "0.10" },
});
```

---

## 11. Quick endpoint map

| Area | Method | Path | Auth |
|------|--------|------|------|
| Health | GET | `/` | — |
| Register | POST | `/auth/register` | — |
| Login | POST | `/auth/login` | — |
| Logout | POST | `/auth/logout` | Bearer |
| Me | GET | `/auth/me` | Bearer |
| Profile | GET/PUT | `/users/me` | Bearer |
| Addresses | GET/POST/PUT/DELETE | `/users/me/addresses...` | Bearer |
| Categories | GET | `/categories` | — |
| Categories | POST/PUT/DELETE | `/categories...` | Admin |
| Products | GET | `/products` | — |
| Products | POST/PUT/DELETE/PATCH | `/products...` | Admin |
| Variants | GET/POST/PUT/DELETE | `/products/.../variants...` | mix |
| Reviews | GET/POST | `/products/.../reviews` | mix |
| Upload | POST | `/upload` | Admin |
| Cart | GET/POST/PUT/DELETE | `/cart...` | Bearer |
| Checkout | POST | `/checkout/address\|shipping\|payment\|confirm` | Bearer |
| My orders | GET | `/orders` | Bearer |
| Admin | GET/PATCH/PUT | `/admin/...` | Admin |

---

## 12. Error handling tips

Responses look like:

```json
{ "detail": "Invalid email or password" }
```

Validation:

```json
{
  "detail": "Invalid request. Check the fields below.",
  "errors": ["shippingMethod: Input should be 'standard' or 'express'"]
}
```

```ts
try {
  await api("/cart", { auth: true });
} catch (e) {
  alert(e instanceof Error ? e.message : "Something went wrong");
}
```

| Status | Meaning |
|--------|---------|
| `401` | Missing/invalid token → login again |
| `403` | Not admin / inactive account |
| `404` | Resource not found |
| `409` | Conflict (duplicate email/SKU, etc.) |
| `422` | Bad body / wrong enum |
| `500` | Unexpected server error |

---

## 13. Suggested storefront flow

1. `POST /auth/register` or `POST /auth/login` → save `access_token`
2. `GET /products` → product list UI  
3. `GET /products/{id}` → detail + variants  
4. `POST /cart/items` → add to cart  
5. `GET /cart` → show items + `total`  
6. Checkout: address → shipping → payment → confirm  
7. `GET /orders` → order history  

Admin panel: login as admin → `/admin/dashboard`, manage `/products`, `/categories`, `/admin/orders`.

---

## 14. CORS

The API allows all origins (`*`) for demos. For production, restrict `allow_origins` in `app/main.py` to your frontend domain(s).
