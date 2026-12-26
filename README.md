# SmartCart Ecommerce API

A beginner-friendly e-commerce backend built with **Python, Flask, SQLite, MongoDB (optional integration point), and JWT authentication**.

## Features
- Register and log in with password hashing and JWT tokens.
- Browse products and retrieve product details.
- Add items to a user's cart, view the cart, and remove items.
- SQLite database for local development.
- Environment-based configuration; secrets are not hard-coded.
- Basic automated tests with pytest.

> This repository is a runnable starter backend. It is not a production payment system and does not process real payments.

## Tech stack
Python 3.10+, Flask, Flask-SQLAlchemy, Flask-JWT-Extended, SQLite, PyMongo (optional), pytest.

## Run locally
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Windows
# cp .env.example .env   # macOS/Linux
flask --app app run --debug
```

The API starts at http://127.0.0.1:5000. The SQLite database is created automatically.

## API endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | /health | No | Health check |
| POST | /api/auth/register | No | Create account |
| POST | /api/auth/login | No | Get JWT access token |
| GET | /api/products | No | List products |
| GET | /api/products/<id> | No | Get product |
| POST | /api/products | Yes | Create product |
| POST | /api/cart/items | Yes | Add product to cart |
| GET | /api/cart | Yes | View current user's cart |
| DELETE | /api/cart/items/<product_id> | Yes | Remove item from cart |

### Example requests

Register:
```json
{"username":"arun","email":"arun@example.com","password":"StrongPass123"}
```

Login:
```json
{"email":"arun@example.com","password":"StrongPass123"}
```

Send the returned token on protected endpoints:
```
Authorization: Bearer <access_token>
```

Create a product:
```json
{"name":"Wireless Mouse","description":"Ergonomic USB mouse","price":799.0,"stock":20}
```

Add to cart:
```json
{"product_id":1,"quantity":2}
```

## Configuration
Copy `.env.example` to `.env` and set a unique `JWT_SECRET_KEY`. Never commit real secrets.

`DATABASE_URL` defaults to SQLite. `MONGODB_URI` is provided as an optional integration setting for extending the project with MongoDB-backed catalog storage; the current API uses SQLite so it runs without an external database.

## Tests
```bash
pytest -q
```

## Suggested next improvements
- Add order checkout and payment-provider sandbox integration.
- Add pagination, filtering, and role-based admin permissions.
- Add MongoDB repository implementation and integration tests.
- Add Docker Compose and CI workflow.

## Security notes
Use HTTPS, rotate secrets, configure CORS narrowly, add rate limiting, validate input more strictly, and use a managed database before any public deployment.
