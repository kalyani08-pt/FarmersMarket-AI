from decimal import Decimal, InvalidOperation

from flask import Blueprint, request, jsonify, g

from database import get_db_connection
from auth import require_auth, require_role


products_bp = Blueprint("products", __name__)

ALLOWED_UNITS = {
    "kg", "gram", "litre",
    "piece", "dozen", "bunch"
}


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


def validate_product(data):

    if not isinstance(data, dict):

        raise ValueError("Invalid product data.")

    name = str(data.get("name") or "").strip()

    description = str(
        data.get("description") or ""
    ).strip()

    unit = str(
        data.get("unit") or "kg"
    ).strip()

    image_url = str(
        data.get("image_url") or ""
    ).strip()

    if not name or len(name) > 150:

        raise ValueError("Enter a valid product name.")

    if len(description) > 2000:

        raise ValueError("Description is too long.")

    if unit not in ALLOWED_UNITS:

        raise ValueError("Invalid product unit.")

    if image_url and (
        not image_url.startswith("https://")
        or len(image_url) > 2000
    ):

        raise ValueError(
            "Image URL must be a valid HTTPS link."
        )

    try:

        price = Decimal(str(data.get("unit_price")))

        stock = int(str(data.get("stock_quantity")))

        category_id = int(str(data.get("category_id")))

    except (ValueError, TypeError, InvalidOperation):

        raise ValueError(
            "Invalid price, stock or category."
        )

    if (
        not price.is_finite()
        or price <= 0
        or price > Decimal("999999.99")
    ):

        raise ValueError("Enter a valid positive price.")

    if price != price.quantize(Decimal("0.01")):

        raise ValueError(
            "Price must have at most two decimal places."
        )

    if stock < 0 or stock > 1000000:

        raise ValueError("Invalid stock quantity.")

    if category_id <= 0:

        raise ValueError("Invalid category.")

    return {

        "name": name,
        "description": description,
        "unit_price": price,
        "stock_quantity": stock,
        "unit": unit,
        "category_id": category_id,
        "image_url": image_url or None

    }


def get_farmer_id(conn):

    farmer = conn.execute(
        """
        SELECT id FROM farmer_profiles
        WHERE user_id = %s
        """,
        (g.user["id"],)
    ).fetchone()

    return farmer["id"] if farmer else None


# ==========================================
# PUBLIC MARKETPLACE
# ==========================================

@products_bp.get("/api/products")
@require_auth
def marketplace_products():

    search = request.args.get(
        "search", ""
    ).strip()[:150]

    category = request.args.get(
        "category", ""
    ).strip()

    sort = request.args.get(
        "sort", "newest"
    )

    sorting = {

        "newest": "p.created_at DESC, p.id DESC",

        "price_low": "p.unit_price ASC, p.id ASC",

        "price_high": "p.unit_price DESC, p.id ASC",

        "name": "p.name ASC, p.id ASC"

    }

    order_by = sorting.get(
        sort, sorting["newest"]
    )

    conditions = ["p.is_active = TRUE"]

    params = []

    if search:

        conditions.append(
            """
            (
                p.name ILIKE %s
                OR p.description ILIKE %s
                OR f.farm_name ILIKE %s
                OR f.location ILIKE %s
            )
            """
        )

        params.extend([f"%{search}%"] * 4)

    if category:

        try:

            category_id = int(category)

        except ValueError:

            return error("Invalid category.")

        conditions.append("p.category_id = %s")

        params.append(category_id)

    where_clause = " AND ".join(conditions)

    with get_db_connection() as conn:

        rows = conn.execute(

            f"""
            SELECT
                p.id,
                p.name,
                p.description,
                p.unit_price,
                p.stock_quantity,
                p.unit,
                p.image_url,
                p.category_id,
                c.name AS category_name,
                f.farm_name,
                f.location,
                p.created_at
            FROM products p
            JOIN categories c
                ON c.id = p.category_id
            JOIN farmer_profiles f
                ON f.id = p.farmer_id
            WHERE {where_clause}
            ORDER BY {order_by}
            LIMIT 100
            """,

            params

        ).fetchall()

    return success(rows)


# ==========================================
# FARMER INVENTORY
# ==========================================

@products_bp.get("/api/farmer/products")
@require_role("farmer")
def farmer_products():

    with get_db_connection() as conn:

        farmer_id = get_farmer_id(conn)

        if farmer_id is None:

            return error("Farmer profile not found.", 404)

        rows = conn.execute(

            """
            SELECT p.*, c.name AS category_name
            FROM products p
            JOIN categories c
                ON c.id = p.category_id
            WHERE p.farmer_id = %s
            ORDER BY p.created_at DESC, p.id DESC
            """,

            (farmer_id,)

        ).fetchall()

    return success(rows)


# ==========================================
# CREATE PRODUCT
# ==========================================

@products_bp.post("/api/farmer/products")
@require_role("farmer")
def create_product():

    try:

        data = validate_product(
            request.get_json(silent=True)
        )

    except ValueError as exc:

        return error(str(exc))

    with get_db_connection() as conn:

        farmer_id = get_farmer_id(conn)

        if farmer_id is None:

            return error("Farmer profile not found.", 404)

        category = conn.execute(
            "SELECT id FROM categories WHERE id = %s",
            (data["category_id"],)
        ).fetchone()

        if not category:

            return error("Category does not exist.")

        product = conn.execute(

            """
            INSERT INTO products (
                farmer_id,
                category_id,
                name,
                description,
                unit_price,
                stock_quantity,
                unit,
                image_url
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            RETURNING *
            """,

            (
                farmer_id,
                data["category_id"],
                data["name"],
                data["description"],
                data["unit_price"],
                data["stock_quantity"],
                data["unit"],
                data["image_url"]
            )

        ).fetchone()

    return success(product, 201)


# ==========================================
# UPDATE PRODUCT
# ==========================================

@products_bp.put("/api/farmer/products/<int:product_id>")
@require_role("farmer")
def update_product(product_id):

    try:

        data = validate_product(
            request.get_json(silent=True)
        )

    except ValueError as exc:

        return error(str(exc))

    with get_db_connection() as conn:

        farmer_id = get_farmer_id(conn)

        if farmer_id is None:

            return error("Farmer profile not found.", 404)

        category = conn.execute(
            "SELECT id FROM categories WHERE id = %s",
            (data["category_id"],)
        ).fetchone()

        if not category:

            return error("Category does not exist.")

        product = conn.execute(

            """
            UPDATE products
            SET
                name = %s,
                description = %s,
                category_id = %s,
                unit_price = %s,
                stock_quantity = %s,
                unit = %s,
                image_url = %s,
                updated_at = NOW()
            WHERE id = %s
              AND farmer_id = %s
            RETURNING *
            """,

            (
                data["name"],
                data["description"],
                data["category_id"],
                data["unit_price"],
                data["stock_quantity"],
                data["unit"],
                data["image_url"],
                product_id,
                farmer_id
            )

        ).fetchone()

    if not product:

        return error("Product not found.", 404)

    return success(product)


# ==========================================
# ACTIVATE / DEACTIVATE PRODUCT
# ==========================================

@products_bp.patch(
    "/api/farmer/products/<int:product_id>/status"
)
@require_role("farmer")
def update_product_status(product_id):

    data = request.get_json(silent=True)

    if (
        not isinstance(data, dict)
        or not isinstance(data.get("is_active"), bool)
    ):

        return error("Invalid product status.")

    with get_db_connection() as conn:

        farmer_id = get_farmer_id(conn)

        if farmer_id is None:

            return error("Farmer profile not found.", 404)

        product = conn.execute(

            """
            UPDATE products
            SET is_active = %s,
                updated_at = NOW()
            WHERE id = %s
              AND farmer_id = %s
            RETURNING id, is_active
            """,

            (
                data["is_active"],
                product_id,
                farmer_id
            )

        ).fetchone()

    if not product:

        return error("Product not found.", 404)

    return success(product)


# ==========================================
# INVENTORY STATISTICS
# ==========================================

@products_bp.get("/api/farmer/statistics")
@require_role("farmer")
def farmer_statistics():

    with get_db_connection() as conn:

        farmer_id = get_farmer_id(conn)

        if farmer_id is None:

            return error("Farmer profile not found.", 404)

        stats = conn.execute(

            """
            SELECT
                COUNT(*) AS total_products,

                COUNT(*) FILTER (
                    WHERE is_active = TRUE
                ) AS active_products,

                COUNT(*) FILTER (
                    WHERE stock_quantity BETWEEN 1 AND 5
                    AND is_active = TRUE
                ) AS low_stock,

                COUNT(*) FILTER (
                    WHERE stock_quantity = 0
                    AND is_active = TRUE
                ) AS out_of_stock,

                COALESCE(
                    SUM(unit_price * stock_quantity)
                    FILTER (WHERE is_active = TRUE),
                    0
                ) AS inventory_value

            FROM products
            WHERE farmer_id = %s
            """,

            (farmer_id,)

        ).fetchone()

    return success(stats)