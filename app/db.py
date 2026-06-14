import sqlite3
from pathlib import Path

from .paths import DB_PATH


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def require_database():
    if not Path(DB_PATH).exists():
        raise FileNotFoundError("Database not found. Run: python import_data.py")


def authenticate(login, password):
    with connect() as conn:
        return conn.execute(
            """
            SELECT users.id, users.full_name, users.login, roles.name AS role
            FROM users
            JOIN roles ON roles.id = users.role_id
            WHERE users.login = ? AND users.password = ?
            """,
            (login, password),
        ).fetchone()


def list_products(search="", supplier="", sort_stock=""):
    clauses = []
    params = []
    if supplier and supplier != "Все поставщики":
        clauses.append("suppliers.name = ?")
        params.append(supplier)
    if search:
        like = f"%{search.lower()}%"
        text_fields = [
            "products.article",
            "products.name",
            "units.name",
            "suppliers.name",
            "manufacturers.name",
            "categories.name",
            "products.description",
        ]
        clauses.append("(" + " OR ".join(f"LOWER({field}) LIKE ?" for field in text_fields) + ")")
        params.extend([like] * len(text_fields))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    order = ""
    if sort_stock == "Остаток по возрастанию":
        order = "ORDER BY products.stock ASC"
    elif sort_stock == "Остаток по убыванию":
        order = "ORDER BY products.stock DESC"
    else:
        order = "ORDER BY products.id ASC"
    with connect() as conn:
        return conn.execute(
            f"""
            SELECT
                products.id, products.article, products.name, products.price,
                products.discount, products.stock, products.description, products.image_path,
                units.name AS unit, suppliers.name AS supplier,
                manufacturers.name AS manufacturer, categories.name AS category
            FROM products
            JOIN units ON units.id = products.unit_id
            JOIN suppliers ON suppliers.id = products.supplier_id
            JOIN manufacturers ON manufacturers.id = products.manufacturer_id
            JOIN categories ON categories.id = products.category_id
            {where}
            {order}
            """,
            params,
        ).fetchall()


def get_product(product_id):
    with connect() as conn:
        return conn.execute(
            """
            SELECT
                products.*, units.name AS unit, suppliers.name AS supplier,
                manufacturers.name AS manufacturer, categories.name AS category
            FROM products
            JOIN units ON units.id = products.unit_id
            JOIN suppliers ON suppliers.id = products.supplier_id
            JOIN manufacturers ON manufacturers.id = products.manufacturer_id
            JOIN categories ON categories.id = products.category_id
            WHERE products.id = ?
            """,
            (product_id,),
        ).fetchone()


def options(table):
    with connect() as conn:
        if table == "pickup_points":
            return [row["address"] for row in conn.execute("SELECT address FROM pickup_points ORDER BY address")]
        return [row["name"] for row in conn.execute(f"SELECT name FROM {table} ORDER BY name")]


def get_or_create(conn, table, name):
    conn.execute(f"INSERT OR IGNORE INTO {table}(name) VALUES (?)", (name.strip(),))
    return conn.execute(f"SELECT id FROM {table} WHERE name = ?", (name.strip(),)).fetchone()[0]


def save_product(data, product_id=None):
    with connect() as conn:
        unit_id = get_or_create(conn, "units", data["unit"])
        supplier_id = get_or_create(conn, "suppliers", data["supplier"])
        manufacturer_id = get_or_create(conn, "manufacturers", data["manufacturer"])
        category_id = get_or_create(conn, "categories", data["category"])
        values = (
            data["article"],
            data["name"],
            unit_id,
            data["price"],
            supplier_id,
            manufacturer_id,
            category_id,
            data["discount"],
            data["stock"],
            data["description"],
            data["image_path"],
        )
        if product_id:
            conn.execute(
                """
                UPDATE products SET article=?, name=?, unit_id=?, price=?, supplier_id=?,
                    manufacturer_id=?, category_id=?, discount=?, stock=?, description=?, image_path=?
                WHERE id=?
                """,
                values + (product_id,),
            )
        else:
            product_id = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM products").fetchone()[0]
            conn.execute(
                """
                INSERT INTO products(
                    id, article, name, unit_id, price, supplier_id, manufacturer_id,
                    category_id, discount, stock, description, image_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (product_id,) + values,
            )
        conn.commit()


def product_in_orders(product_id):
    with connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM order_items WHERE product_id = ?", (product_id,)
        ).fetchone()[0]
        return count > 0


def delete_product(product_id):
    with connect() as conn:
        conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()


def suppliers_for_filter():
    return ["Все поставщики"] + options("suppliers")


def list_orders():
    with connect() as conn:
        return conn.execute(
            """
            SELECT
                orders.id, orders.order_date, orders.delivery_date, orders.client_name,
                orders.receive_code, orders.status, pickup_points.address AS pickup_point,
                GROUP_CONCAT(products.article || ' x' || order_items.quantity, ', ') AS items
            FROM orders
            LEFT JOIN pickup_points ON pickup_points.id = orders.pickup_point_id
            LEFT JOIN order_items ON order_items.order_id = orders.id
            LEFT JOIN products ON products.id = order_items.product_id
            GROUP BY orders.id
            ORDER BY orders.id
            """
        ).fetchall()


def get_order(order_id):
    with connect() as conn:
        order = conn.execute(
            """
            SELECT orders.*, pickup_points.address AS pickup_point
            FROM orders
            LEFT JOIN pickup_points ON pickup_points.id = orders.pickup_point_id
            WHERE orders.id = ?
            """,
            (order_id,),
        ).fetchone()
        items = conn.execute(
            """
            SELECT products.article, order_items.quantity
            FROM order_items
            JOIN products ON products.id = order_items.product_id
            WHERE order_items.order_id = ?
            ORDER BY order_items.id
            """,
            (order_id,),
        ).fetchall()
        return order, items


def save_order(data, items, order_id=None):
    with connect() as conn:
        pickup_id = conn.execute(
            "SELECT id FROM pickup_points WHERE address = ?", (data["pickup_point"],)
        ).fetchone()
        if pickup_id is None:
            conn.execute("INSERT INTO pickup_points(address) VALUES (?)", (data["pickup_point"],))
            pickup_id = conn.execute("SELECT last_insert_rowid()").fetchone()
        if order_id:
            final_id = order_id
            conn.execute(
                """
                UPDATE orders SET order_date=?, delivery_date=?, pickup_point_id=?,
                    client_name=?, receive_code=?, status=?
                WHERE id=?
                """,
                (
                    data["order_date"],
                    data["delivery_date"],
                    pickup_id[0],
                    data["client_name"],
                    data["receive_code"],
                    data["status"],
                    final_id,
                ),
            )
            conn.execute("DELETE FROM order_items WHERE order_id = ?", (final_id,))
        else:
            final_id = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM orders").fetchone()[0]
            conn.execute(
                """
                INSERT INTO orders(id, order_date, delivery_date, pickup_point_id, client_name, receive_code, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    final_id,
                    data["order_date"],
                    data["delivery_date"],
                    pickup_id[0],
                    data["client_name"],
                    data["receive_code"],
                    data["status"],
                ),
            )
        for article, quantity in items:
            product = conn.execute("SELECT id FROM products WHERE article = ?", (article,)).fetchone()
            if product is None:
                raise ValueError(f"Товар с артикулом {article} не найден")
            conn.execute(
                "INSERT INTO order_items(order_id, product_id, quantity) VALUES (?, ?, ?)",
                (final_id, product[0], quantity),
            )
        conn.commit()


def delete_order(order_id):
    with connect() as conn:
        conn.execute("DELETE FROM orders WHERE id = ?", (order_id,))
        conn.commit()
