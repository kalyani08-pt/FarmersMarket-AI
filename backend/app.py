import os

from pathlib import Path

import httpx

from flask import Flask, jsonify, request, g
from werkzeug.exceptions import HTTPException
from dotenv import load_dotenv

from database import (
    get_db_connection,
    check_database
)

from auth import (
    require_auth,
    require_registered_user,
    require_role
)

# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)

app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

app.config["JSON_SORT_KEYS"] = False


# ==========================================
# RESPONSE HELPERS
# ==========================================

def success_response(data=None, status=200):

    return jsonify({
        "success": True,
        "data": data
    }), status


def error_response(message, status=400):

    return jsonify({
        "success": False,
        "error": message
    }), status


# ==========================================
# INPUT VALIDATION
# ==========================================

def clean_text(value, max_length):

    if not isinstance(value, str):
        return ""

    return value.strip()[:max_length]


# ==========================================
# CLERK USER INFORMATION
# ==========================================

def fetch_clerk_user(clerk_id):

    secret_key = os.getenv("CLERK_SECRET_KEY", "")

    response = httpx.get(

        f"https://api.clerk.com/v1/users/{clerk_id}",

        headers={
            "Authorization": f"Bearer {secret_key}"
        },

        timeout=15

    )

    response.raise_for_status()

    user = response.json()

    primary_email_id = user.get(
        "primary_email_address_id"
    )

    email = ""

    for address in user.get("email_addresses", []):

        verification = address.get("verification") or {}

        if (
            address.get("id") == primary_email_id
            and verification.get("status") == "verified"
        ):

            email = address.get("email_address", "")
            break

    if not email:

        raise ValueError(
            "A verified primary email is required."
        )

    full_name = " ".join(

        part for part in [
            user.get("first_name"),
            user.get("last_name")
        ]

        if part

    ).strip()

    return {

        "email": email.strip().lower(),

        "full_name": full_name or "Market User",

        "profile_image_url": user.get("image_url")

    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/api/health")
def health():

    try:

        connected = check_database()

        return jsonify({

            "success": connected,

            "status": (
                "healthy" if connected
                else "unhealthy"
            ),

            "database": (
                "connected" if connected
                else "disconnected"
            )

        }), 200 if connected else 503

    except Exception as exc:

        app.logger.error(
            "Database health check failed: %s",
            type(exc).__name__
        )

        return error_response(
            "Database unavailable.",
            503
        )


# ==========================================
# CURRENT USER
# ==========================================

@app.get("/api/me")
@require_auth
def current_user():

    with get_db_connection() as conn:

        user = conn.execute(

            """
            SELECT id, clerk_id, full_name,
                   email, role, profile_image_url
            FROM users
            WHERE clerk_id = %s
            """,

            (g.clerk_id,)

        ).fetchone()

    return jsonify({

        "success": True,

        "registered": user is not None,

        "data": user

    })


# ==========================================
# USER REGISTRATION
# ==========================================

@app.post("/api/register")
@require_auth
def register_user():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return error_response(
            "Invalid registration data."
        )

    role = data.get("role")

    if role not in ("farmer", "consumer"):

        return error_response(
            "Select either farmer or consumer."
        )

    # VALIDATE FARMER DETAILS

    farm_name = clean_text(
        data.get("farm_name"), 150
    )

    location = clean_text(
        data.get("location"), 200
    )

    description = clean_text(
        data.get("description"), 2000
    )

    if role == "farmer":

        if not farm_name or not location:

            return error_response(
                "Farm name and location are required."
            )

    # VALIDATE CONSUMER DETAILS

    delivery_address = clean_text(
        data.get("delivery_address"), 500
    )

    city = clean_text(
        data.get("city"), 100
    )

    postal_code = clean_text(
        data.get("postal_code"), 15
    )

    # FETCH VERIFIED IDENTITY FROM CLERK

    try:

        identity = fetch_clerk_user(g.clerk_id)

    except ValueError as exc:

        return error_response(str(exc), 400)

    except Exception as exc:

        app.logger.error(
            "Clerk user retrieval failed: %s",
            type(exc).__name__
        )

        return error_response(
            "Unable to verify your account details.",
            503
        )

    # CREATE USER AND PROFILE ATOMICALLY

    with get_db_connection() as conn:

        user = conn.execute(

            """
            INSERT INTO users (
                clerk_id,
                full_name,
                email,
                role,
                profile_image_url
            )

            VALUES (%s, %s, %s, %s, %s)

            ON CONFLICT (clerk_id) DO NOTHING

            RETURNING id, clerk_id, full_name,
                      email, role, profile_image_url
            """,

            (
                g.clerk_id,

                identity["full_name"],

                identity["email"],

                role,

                identity["profile_image_url"]
            )

        ).fetchone()

        if not user:

            return error_response(
                "This account is already registered.",
                409
            )

        if role == "farmer":

            conn.execute(

                """
                INSERT INTO farmer_profiles (
                    user_id,
                    farm_name,
                    location,
                    description
                )

                VALUES (%s, %s, %s, %s)
                """,

                (
                    user["id"],
                    farm_name,
                    location,
                    description
                )

            )

        else:

            conn.execute(

                """
                INSERT INTO customer_profiles (
                    user_id,
                    delivery_address,
                    city,
                    postal_code
                )

                VALUES (%s, %s, %s, %s)
                """,

                (
                    user["id"],
                    delivery_address,
                    city,
                    postal_code
                )

            )

    return success_response(user, 201)


# ==========================================
# PRODUCT CATEGORIES
# ==========================================

@app.get("/api/categories")
def get_categories():

    with get_db_connection() as conn:

        categories = conn.execute(

            """
            SELECT id, name, description
            FROM categories
            ORDER BY name
            """

        ).fetchall()

    return success_response(categories)


# ==========================================
# FARMER PROFILE
# ==========================================

@app.get("/api/farmer/profile")
@require_role("farmer")
def farmer_profile():

    with get_db_connection() as conn:

        profile = conn.execute(

            """
            SELECT id, farm_name,
                   location, description,
                   created_at
            FROM farmer_profiles
            WHERE user_id = %s
            """,

            (g.user["id"],)

        ).fetchone()

    if not profile:

        return error_response(
            "Farmer profile not found.",
            404
        )

    return success_response(profile)


# ==========================================
# CONSUMER PROFILE
# ==========================================

@app.get("/api/consumer/profile")
@require_role("consumer")
def consumer_profile():

    with get_db_connection() as conn:

        profile = conn.execute(

            """
            SELECT id, delivery_address,
                   city, postal_code,
                   created_at
            FROM customer_profiles
            WHERE user_id = %s
            """,

            (g.user["id"],)

        ).fetchone()

    if not profile:

        return error_response(
            "Consumer profile not found.",
            404
        )

    return success_response(profile)


# ==========================================
# SECURITY HEADERS
# ==========================================

@app.after_request
def add_security_headers(response):

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = "no-referrer"

    if request.path.startswith("/api/"):

        response.headers["Cache-Control"] = "no-store"

    return response


# ==========================================
# ERROR HANDLING
# ==========================================

@app.errorhandler(404)
def not_found(error):

    return error_response(
        "Endpoint not found.",
        404
    )


@app.errorhandler(405)
def method_not_allowed(error):

    return error_response(
        "Method not allowed.",
        405
    )


@app.errorhandler(413)
def request_too_large(error):

    return error_response(
        "Request is too large.",
        413
    )


@app.errorhandler(Exception)
def handle_exception(error):

    if isinstance(error, HTTPException):

        return error_response(
            error.name,
            error.code
        )

    app.logger.error(
        "Application error: %s",
        type(error).__name__
    )

    return error_response(
        "An unexpected server error occurred.",
        500
    )


# ==========================================
# LOCAL DEVELOPMENT SERVER
# ==========================================

from products import products_bp
app.register_blueprint(products_bp)

from orders import orders_bp
app.register_blueprint(orders_bp)
from forecast import forecast_bp
app.register_blueprint(forecast_bp)


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )