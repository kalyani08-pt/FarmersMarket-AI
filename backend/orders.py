from collections import defaultdict
from decimal import Decimal

from flask import Blueprint, request, jsonify, g

from database import get_db_connection
from auth import require_role


orders_bp = Blueprint("orders", __name__)


def success(data=None, status=200):
    return jsonify({
        "success": True,
        "data": data
    }), status


def error(message, status=400):
    return jsonify({
        "success": False,
        "error": message
    }), status


class OrderError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


@orders_bp.errorhandler(OrderError)
def handle_order_error(exc):
    return error(exc.message, exc.status)


def customer_id(conn, lock=False):
    query = """
        SELECT id
        FROM customer_profiles
        WHERE user_id = %s
    """

    if lock:
        query += " FOR UPDATE"

    row = conn.execute(
        query, (g.user["id"],)
    ).fetchone()

    if not row:
        raise OrderError("Customer profile not found.", 404)

    return row["id"]


def farmer_id(conn):
    row = conn.execute(
        """
        SELECT id
        FROM farmer_profiles
        WHERE user_id = %s
        """,
        (g.user["id"],)
    ).fetchone()

    if not row:
        raise OrderError("Farmer profile not found.", 404)

    return row["id"]


def positive_integer(value, maximum):
    if type(value) is not int:
        raise OrderError("Invalid numeric value.")

    if value < 1 or value > maximum:
        raise OrderError("Numeric value is outside the allowed range.")

    return value


# ==========================================
# SHOPPING CART
# ==========================================

@orders_bp.get("/api/cart")
@require_role("consumer")
def get_cart():

    with get_db_connection() as conn:

        cid = customer_id(conn)

        items = conn.execute(
            """
            SELECT
                c.id,
                c.product_id,
                c.quantity,
                p.name,
                p.unit,
                p.unit_price,
                p.stock_quantity,
                p.is_active,
                p.image_url,
                f.farm_name,
                c.quantity * p.unit_price AS subtotal
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            JOIN farmer_profiles f ON f.id = p.farmer_id
            WHERE c.customer_id = %s
            ORDER BY c.added_at DESC
            """,
            (cid,)
        ).fetchall()

        total = sum(
            (item["subtotal"] for item in items),
            Decimal("0.00")
        )

    return success({
        "items": items,
        "total": total,
        "count": len(items)
    })


@orders_bp.post("/api/cart")
@require_role("consumer")
def add_to_cart():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request.")

    product_id = positive_integer(
        data.get("product_id"), 9223372036854775807
    )

    quantity = positive_integer(
        data.get("quantity", 1), 1000000
    )

    with get_db_connection() as conn:

        cid = customer_id(conn, lock=True)

        product = conn.execute(
            """
            SELECT id, stock_quantity, is_active
            FROM products
            WHERE id = %s
            FOR UPDATE
            """,
            (product_id,)
        ).fetchone()

        if not product or not product["is_active"]:
            raise OrderError("Product unavailable.", 404)

        existing = conn.execute(
            """
            SELECT quantity
            FROM cart_items
            WHERE customer_id = %s AND product_id = %s
            """,
            (cid, product_id)
        ).fetchone()

        new_quantity = quantity

        if existing:
            new_quantity += existing["quantity"]

        if new_quantity > product["stock_quantity"]:
            raise OrderError("Insufficient available stock.", 409)

        conn.execute(
            """
            INSERT INTO cart_items
                (customer_id, product_id, quantity)
            VALUES (%s, %s, %s)
            ON CONFLICT (customer_id, product_id)
            DO UPDATE SET quantity = EXCLUDED.quantity
            """,
            (cid, product_id, new_quantity)
        )

    return success({
        "message": "Product added to cart."
    }, 201)


@orders_bp.put("/api/cart/<int:item_id>")
@require_role("consumer")
def update_cart(item_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request.")

    quantity = positive_integer(
        data.get("quantity"), 1000000
    )

    with get_db_connection() as conn:

        cid = customer_id(conn, lock=True)

        item = conn.execute(
            """
            SELECT
                c.id,
                p.stock_quantity,
                p.is_active
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            WHERE c.id = %s AND c.customer_id = %s
            FOR UPDATE OF p
            """,
            (item_id, cid)
        ).fetchone()

        if not item:
            raise OrderError("Cart item not found.", 404)

        if not item["is_active"]:
            raise OrderError("Product is unavailable.", 409)

        if quantity > item["stock_quantity"]:
            raise OrderError("Insufficient stock.", 409)

        conn.execute(
            """
            UPDATE cart_items
            SET quantity = %s
            WHERE id = %s AND customer_id = %s
            """,
            (quantity, item_id, cid)
        )

    return success({
        "message": "Cart updated."
    })


@orders_bp.delete("/api/cart/<int:item_id>")
@require_role("consumer")
def remove_cart_item(item_id):

    with get_db_connection() as conn:

        cid = customer_id(conn, lock=True)

        result = conn.execute(
            """
            DELETE FROM cart_items
            WHERE id = %s AND customer_id = %s
            RETURNING id
            """,
            (item_id, cid)
        ).fetchone()

        if not result:
            raise OrderError("Cart item not found.", 404)

    return success({
        "message": "Item removed."
    })


# ==========================================
# TRANSACTION-SAFE CHECKOUT
# ==========================================

@orders_bp.post("/api/checkout")
@require_role("consumer")
def checkout():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request.")

    address = data.get("delivery_address")

    if not isinstance(address, str):
        return error("Delivery address is required.")

    address = address.strip()

    if len(address) < 10 or len(address) > 1000:
        return error("Enter a valid delivery address.")

    created_orders = []

    with get_db_connection() as conn:

        cid = customer_id(conn, lock=True)

        items = conn.execute(
            """
            SELECT
                c.product_id,
                c.quantity,
                p.name,
                p.farmer_id,
                p.unit,
                p.unit_price,
                p.stock_quantity,
                p.is_active
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            WHERE c.customer_id = %s
            ORDER BY p.id
            FOR UPDATE OF p
            """,
            (cid,)
        ).fetchall()

        if not items:
            raise OrderError("Your cart is empty.", 409)

        grouped = defaultdict(list)

        for item in items:

            if not item["is_active"]:
                raise OrderError(
                    f"{item['name']} is unavailable.", 409
                )

            if item["quantity"] > item["stock_quantity"]:
                raise OrderError(
                    f"Insufficient stock for {item['name']}.",
                    409
                )

            grouped[item["farmer_id"]].append(item)

        for fid, products in grouped.items():

            total = sum(
                (
                    item["unit_price"] * item["quantity"]
                    for item in products
                ),
                Decimal("0.00")
            )

            if total > Decimal("999999999999.99"):
                raise OrderError("Order value exceeds the allowed limit.")

            order = conn.execute(
                """
                INSERT INTO orders
                    (
                        customer_id,
                        farmer_id,
                        total_amount,
                        delivery_address
                    )
                VALUES (%s, %s, %s, %s)
                RETURNING id, total_amount, status
                """,
                (cid, fid, total, address)
            ).fetchone()

            for item in products:

                conn.execute(
                    """
                    INSERT INTO order_items
                        (
                            order_id,
                            product_id,
                            product_name,
                            quantity,
                            unit,
                            price_at_purchase
                        )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        order["id"],
                        item["product_id"],
                        item["name"],
                        item["quantity"],
                        item["unit"],
                        item["unit_price"]
                    )
                )

                result = conn.execute(
                    """
                    UPDATE products
                    SET
                        stock_quantity = stock_quantity - %s,
                        updated_at = NOW()
                    WHERE id = %s
                        AND stock_quantity >= %s
                    RETURNING id
                    """,
                    (
                        item["quantity"],
                        item["product_id"],
                        item["quantity"]
                    )
                ).fetchone()

                if not result:
                    raise OrderError("Stock changed. Please try again.", 409)

            created_orders.append(order)

        conn.execute(
            """
            DELETE FROM cart_items
            WHERE customer_id = %s
            """,
            (cid,)
        )

    return success({
        "message": "Orders placed successfully.",
        "orders": created_orders
    }, 201)


# ==========================================
# ORDER HISTORY
# ==========================================

def attach_items(conn, orders):

    for order in orders:

        order["items"] = conn.execute(
            """
            SELECT
                product_name,
                quantity,
                unit,
                price_at_purchase,
                subtotal
            FROM order_items
            WHERE order_id = %s
            ORDER BY id
            """,
            (order["id"],)
        ).fetchall()

    return orders


@orders_bp.get("/api/consumer/orders")
@require_role("consumer")
def consumer_orders():

    with get_db_connection() as conn:

        cid = customer_id(conn)

        orders = conn.execute(
            """
            SELECT
                o.*,
                f.farm_name,
                f.location
            FROM orders o
            JOIN farmer_profiles f ON f.id = o.farmer_id
            WHERE o.customer_id = %s
            ORDER BY o.created_at DESC
            LIMIT 100
            """,
            (cid,)
        ).fetchall()

        return success(attach_items(conn, orders))


@orders_bp.get("/api/farmer/orders")
@require_role("farmer")
def farmer_orders():

    with get_db_connection() as conn:

        fid = farmer_id(conn)

        orders = conn.execute(
            """
            SELECT
                o.*,
                u.full_name AS customer_name
            FROM orders o
            JOIN customer_profiles c ON c.id = o.customer_id
            JOIN users u ON u.id = c.user_id
            WHERE o.farmer_id = %s
            ORDER BY o.created_at DESC
            LIMIT 100
            """,
            (fid,)
        ).fetchall()

        return success(attach_items(conn, orders))


# ==========================================
# ORDER STATUS AND STOCK RESTORATION
# ==========================================

def restore_stock(conn, order_id):

    items = conn.execute(
        """
        SELECT product_id, quantity
        FROM order_items
        WHERE order_id = %s
        ORDER BY product_id
        """,
        (order_id,)
    ).fetchall()

    for item in items:

        conn.execute(
            """
            UPDATE products
            SET
                stock_quantity = stock_quantity + %s,
                updated_at = NOW()
            WHERE id = %s
            """,
            (item["quantity"], item["product_id"])
        )


@orders_bp.patch("/api/farmer/orders/<int:order_id>/status")
@require_role("farmer")
def update_order_status(order_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error("Invalid request.")

    new_status = data.get("status")

    if new_status not in (
        "confirmed", "completed", "cancelled"
    ):
        return error("Invalid order status.")

    transitions = {
        "pending": ["confirmed", "cancelled"],
        "confirmed": ["completed", "cancelled"],
        "completed": [],
        "cancelled": []
    }

    with get_db_connection() as conn:

        fid = farmer_id(conn)

        order = conn.execute(
            """
            SELECT id, status
            FROM orders
            WHERE id = %s AND farmer_id = %s
            FOR UPDATE
            """,
            (order_id, fid)
        ).fetchone()

        if not order:
            raise OrderError("Order not found.", 404)

        if new_status not in transitions[order["status"]]:
            raise OrderError("Invalid status transition.", 409)

        if new_status == "cancelled":
            restore_stock(conn, order_id)

        conn.execute(
            """
            UPDATE orders
            SET status = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (new_status, order_id)
        )

    return success({
        "message": "Order status updated."
    })


@orders_bp.patch("/api/consumer/orders/<int:order_id>/cancel")
@require_role("consumer")
def cancel_order(order_id):

    with get_db_connection() as conn:

        cid = customer_id(conn, lock=True)

        order = conn.execute(
            """
            SELECT id, status
            FROM orders
            WHERE id = %s AND customer_id = %s
            FOR UPDATE
            """,
            (order_id, cid)
        ).fetchone()

        if not order:
            raise OrderError("Order not found.", 404)

        if order["status"] != "pending":
            raise OrderError(
                "Only pending orders can be cancelled.",
                409
            )

        restore_stock(conn, order_id)

        conn.execute(
            """
            UPDATE orders
            SET status = 'cancelled', updated_at = NOW()
            WHERE id = %s
            """,
            (order_id,)
        )

    return success({
        "message": "Order cancelled successfully."
    })