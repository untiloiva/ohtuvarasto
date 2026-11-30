import math
import os
import secrets
import sqlite3

from flask import (
    Blueprint,
    Flask,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

warehouse_routes = Blueprint("warehouse", __name__)


def _database_connection(database=None):
    if database is None:
        database = current_app.config["DATABASE"]
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _initialize_database(database):
    with _database_connection(database) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS warehouses (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                capacity REAL NOT NULL CHECK (capacity >= 0)
            );
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY,
                warehouse_id INTEGER NOT NULL REFERENCES warehouses(id)
                    ON DELETE CASCADE,
                name TEXT NOT NULL,
                weight REAL NOT NULL CHECK (weight > 0)
            );
            """
        )


def _positive_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def _nonnegative_number(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return number


def _save_item(warehouse_id, name, weight):
    with _database_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        warehouse = connection.execute(
            """
            SELECT warehouses.capacity,
                   COALESCE(SUM(items.weight), 0) AS used_capacity
            FROM warehouses
            LEFT JOIN items ON items.warehouse_id = warehouses.id
            WHERE warehouses.id = ?
            GROUP BY warehouses.id
            """,
            (warehouse_id,),
        ).fetchone()
        if warehouse is None:
            connection.rollback()
            return "not_found"
        remaining_capacity = warehouse["capacity"] - warehouse["used_capacity"]
        if weight > remaining_capacity:
            connection.rollback()
            return "over_capacity"
        connection.execute(
            "INSERT INTO items (warehouse_id, name, weight) VALUES (?, ?, ?)",
            (warehouse_id, name, weight),
        )
    return None


@warehouse_routes.get("/")
def index():
    with _database_connection() as connection:
        warehouses = connection.execute(
            """
            SELECT warehouses.id, warehouses.name, warehouses.capacity,
                   COALESCE(SUM(items.weight), 0) AS used_capacity
            FROM warehouses
            LEFT JOIN items ON items.warehouse_id = warehouses.id
            GROUP BY warehouses.id
            ORDER BY warehouses.capacity ASC, warehouses.id ASC
            """
        ).fetchall()
        items = connection.execute(
            "SELECT id, warehouse_id, name, weight FROM items ORDER BY id"
        ).fetchall()
    items_by_warehouse = {}
    for item in items:
        items_by_warehouse.setdefault(item["warehouse_id"], []).append(item)
    return render_template(
        "index.html",
        warehouses=warehouses,
        items_by_warehouse=items_by_warehouse,
    )


@warehouse_routes.post("/warehouses")
def create_warehouse():
    name = request.form.get("name", "").strip()
    capacity = _nonnegative_number(request.form.get("capacity"))
    if not name or capacity is None:
        flash("Enter a warehouse name and a valid non-negative capacity.")
        return redirect(url_for("warehouse.index"))
    with _database_connection() as connection:
        connection.execute(
            "INSERT INTO warehouses (name, capacity) VALUES (?, ?)",
            (name, capacity),
        )
    flash("Warehouse created.")
    return redirect(url_for("warehouse.index"))


@warehouse_routes.post("/warehouses/<int:warehouse_id>/items")
def add_item(warehouse_id):
    name = request.form.get("name", "").strip()
    weight = _positive_number(request.form.get("weight"))
    if not name or weight is None:
        flash("Enter an item name and a valid positive weight.")
        return redirect(url_for("warehouse.index"))
    result = _save_item(warehouse_id, name, weight)
    if result == "not_found":
        return "Warehouse not found", 404
    if result == "over_capacity":
        flash("The item is too heavy for the remaining warehouse capacity.")
        return redirect(url_for("warehouse.index"))
    flash("Item added.")
    return redirect(url_for("warehouse.index"))


@warehouse_routes.post("/items/<int:item_id>/delete")
def remove_item(item_id):
    with _database_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM items WHERE id = ?", (item_id,)
        )
    if cursor.rowcount == 0:
        return "Item not found", 404
    flash("Item removed.")
    return redirect(url_for("warehouse.index"))


def create_app(database=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = (
        os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    )
    if database is None:
        os.makedirs(app.instance_path, exist_ok=True)
        database = os.path.join(app.instance_path, "warehouse.db")
    app.config["DATABASE"] = database
    _initialize_database(database)
    app.register_blueprint(warehouse_routes)
    return app


if __name__ == "__main__":
    create_app().run(debug=False)
