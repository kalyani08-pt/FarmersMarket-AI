import os

from pathlib import Path
from functools import wraps

from dotenv import load_dotenv
from flask import request, jsonify, g, current_app

from clerk_backend_api import (
    authenticate_request,
    AuthenticateRequestOptions
)

from database import get_db_connection

# ==========================================
# ENVIRONMENT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

# ==========================================
# AUTHENTICATION DECORATOR
# ==========================================

def require_auth(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        secret_key = os.getenv(
            "CLERK_SECRET_KEY", ""
        ).strip()

        jwt_key = os.getenv(
            "CLERK_JWT_KEY", ""
        ).strip().replace("\\n", "\n")

        authorized_parties = [
            origin.strip()
            for origin in os.getenv(
                "CLERK_AUTHORIZED_PARTIES", ""
            ).split(",")
            if origin.strip()
        ]

        if not secret_key or not jwt_key or not authorized_parties:

            current_app.logger.error(
                "Authentication configuration missing"
            )

            return jsonify({
                "success": False,
                "error": "Authentication is unavailable."
            }), 503

        authorization = request.headers.get(
            "Authorization", ""
        )

        if not authorization.startswith("Bearer "):

            return jsonify({
                "success": False,
                "error": "Authentication required."
            }), 401

        try:

            state = authenticate_request(
                request,
                AuthenticateRequestOptions(
                    secret_key=secret_key,
                    jwt_key=jwt_key,
                    authorized_parties=authorized_parties
                )
            )

            if not state.is_signed_in or not state.payload:

                return jsonify({
                    "success": False,
                    "error": "Invalid or expired session."
                }), 401

            if state.payload.get("azp") not in authorized_parties:

                return jsonify({
                    "success": False,
                    "error": "Unauthorized application origin."
                }), 401

            clerk_id = state.payload.get("sub")

            if not isinstance(clerk_id, str) or not clerk_id:

                return jsonify({
                    "success": False,
                    "error": "Invalid user identity."
                }), 401

            # Only trust the verified subject. Missing configuration denies access.
            approved = {item.strip() for item in
                        os.getenv("FM_APPROVED_CLERK_IDS", "").split(",") if item.strip()}
            if clerk_id not in approved:
                return jsonify(success=False, code="approval_required",
                               error="This account needs owner approval."), 403

            g.clerk_id = clerk_id

        except Exception as exc:

            current_app.logger.error(
                "Authentication failed: %s",
                type(exc).__name__
            )

            return jsonify({
                "success": False,
                "error": "Invalid or expired session."
            }), 401

        return func(*args, **kwargs)

    return wrapper


# ==========================================
# REGISTERED USER VERIFICATION
# ==========================================

def require_registered_user(func):

    @wraps(func)
    @require_auth
    def wrapper(*args, **kwargs):

        with get_db_connection() as conn:

            user = conn.execute(
                """
                SELECT id, clerk_id, full_name, email, role
                FROM users
                WHERE clerk_id = %s
                """,
                (g.clerk_id,)
            ).fetchone()

        if not user:

            return jsonify({
                "success": False,
                "error": "Complete your account registration.",
                "registration_required": True
            }), 403

        g.user = user

        return func(*args, **kwargs)

    return wrapper


# ==========================================
# ROLE-BASED ACCESS CONTROL
# ==========================================

def require_role(*allowed_roles):

    def decorator(func):

        @wraps(func)
        @require_registered_user
        def wrapper(*args, **kwargs):

            if g.user["role"] not in allowed_roles:

                return jsonify({
                    "success": False,
                    "error": "You do not have permission to perform this action."
                }), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator