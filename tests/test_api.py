import pytest
from app import create_app, db, Product


@pytest.fixture()
def client(tmp_path):
    database = tmp_path / "test.db"
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database}",
        "JWT_SECRET_KEY": "test-secret",
    })
    with app.app_context():
        db.drop_all()
        db.create_all()
    with app.test_client() as client:
        yield client
    with app.app_context():
        db.session.remove()
        db.drop_all()


def register_and_login(client):
    response = client.post("/api/auth/register", json={
        "username": "tester", "email": "tester@example.com", "password": "StrongPass123"
    })
    assert response.status_code == 201
    response = client.post("/api/auth/login", json={
        "email": "tester@example.com", "password": "StrongPass123"
    })
    return response.get_json()["access_token"]


def test_health(client):
    assert client.get("/health").get_json()["status"] == "ok"


def test_register_and_login(client):
    token = register_and_login(client)
    assert token


def test_product_creation_requires_auth(client):
    response = client.post("/api/products", json={"name": "Keyboard", "price": 500, "stock": 4})
    assert response.status_code == 401


def test_cart_flow(client):
    token = register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/products", headers=headers, json={
        "name": "Keyboard", "description": "Mechanical", "price": 500, "stock": 5
    })
    assert response.status_code == 201
    product_id = response.get_json()["id"]

    response = client.post("/api/cart/items", headers=headers,
                           json={"product_id": product_id, "quantity": 2})
    assert response.status_code == 200
    cart = client.get("/api/cart", headers=headers).get_json()
    assert cart["total"] == 1000.0
    assert cart["items"][0]["quantity"] == 2
