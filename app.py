import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_jwt_extended import JWTManager, create_access_token, get_jwt_identity, jwt_required
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()
db = SQLAlchemy()


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)


class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    __table_args__ = (db.UniqueConstraint("user_id", "product_id"),)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY", "local-dev-only-change-me"),
        JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY", "local-jwt-secret-change-me"),
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(hours=2),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///smartcart.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    JWTManager(app)

    @app.get("/health")
    def health():
        return jsonify(status="ok", service="SmartCart API")

    @app.post("/api/auth/register")
    def register():
        data = request.get_json(silent=True) or {}
        username = str(data.get("username", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        if not username or not email or len(password) < 8:
            return jsonify(error="username, email and password (min 8 chars) are required"), 400
        if User.query.filter((User.username == username) | (User.email == email)).first():
            return jsonify(error="username or email already exists"), 409
        user = User(username=username, email=email, password_hash=generate_password_hash(password))
        db.session.add(user)
        db.session.commit()
        return jsonify(message="Account created", user_id=user.id), 201

    @app.post("/api/auth/login")
    def login():
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, password):
            return jsonify(error="Invalid email or password"), 401
        token = create_access_token(identity=str(user.id))
        return jsonify(access_token=token, token_type="Bearer"), 200

    @app.get("/api/products")
    def list_products():
        return jsonify([serialize_product(p) for p in Product.query.order_by(Product.id).all()])

    @app.get("/api/products/<int:product_id>")
    def get_product(product_id):
        product = db.session.get(Product, product_id)
        if not product:
            return jsonify(error="Product not found"), 404
        return jsonify(serialize_product(product))

    @app.post("/api/products")
    @jwt_required()
    def create_product():
        data = request.get_json(silent=True) or {}
        name = str(data.get("name", "")).strip()
        try:
            price = float(data.get("price"))
            stock = int(data.get("stock", 0))
        except (TypeError, ValueError):
            return jsonify(error="price must be numeric and stock must be an integer"), 400
        if not name or price < 0 or stock < 0:
            return jsonify(error="valid name, non-negative price and stock are required"), 400
        product = Product(name=name, description=str(data.get("description", "")), price=price, stock=stock)
        db.session.add(product)
        db.session.commit()
        return jsonify(serialize_product(product)), 201

    @app.post("/api/cart/items")
    @jwt_required()
    def add_cart_item():
        data = request.get_json(silent=True) or {}
        try:
            product_id = int(data.get("product_id"))
            quantity = int(data.get("quantity", 1))
        except (TypeError, ValueError):
            return jsonify(error="product_id and quantity must be integers"), 400
        if quantity < 1:
            return jsonify(error="quantity must be at least 1"), 400
        user_id = int(get_jwt_identity())
        product = db.session.get(Product, product_id)
        if not product:
            return jsonify(error="Product not found"), 404
        item = CartItem.query.filter_by(user_id=user_id, product_id=product_id).first()
        new_quantity = quantity + (item.quantity if item else 0)
        if new_quantity > product.stock:
            return jsonify(error="Requested quantity exceeds available stock"), 400
        if item:
            item.quantity = new_quantity
        else:
            db.session.add(CartItem(user_id=user_id, product_id=product_id, quantity=quantity))
        db.session.commit()
        return jsonify(message="Cart updated"), 200

    @app.get("/api/cart")
    @jwt_required()
    def view_cart():
        user_id = int(get_jwt_identity())
        result, total = [], 0.0
        for item in CartItem.query.filter_by(user_id=user_id).all():
            product = db.session.get(Product, item.product_id)
            if product:
                subtotal = round(product.price * item.quantity, 2)
                total += subtotal
                result.append({"product": serialize_product(product), "quantity": item.quantity, "subtotal": subtotal})
        return jsonify(items=result, total=round(total, 2))

    @app.delete("/api/cart/items/<int:product_id>")
    @jwt_required()
    def remove_cart_item(product_id):
        item = CartItem.query.filter_by(user_id=int(get_jwt_identity()), product_id=product_id).first()
        if not item:
            return jsonify(error="Cart item not found"), 404
        db.session.delete(item)
        db.session.commit()
        return jsonify(message="Item removed from cart")

    with app.app_context():
        db.create_all()
    return app


def serialize_product(product):
    return {"id": product.id, "name": product.name, "description": product.description,
            "price": product.price, "stock": product.stock}


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
