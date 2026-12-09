import os
import asyncio
from flask import Flask, request, jsonify, g
from functools import wraps
from dotenv import load_dotenv
from auth0_api_python import ApiClient, ApiClientOptions
from auth0_api_python.errors import BaseAuthError


load_dotenv()


app = Flask(__name__)


api_client = ApiClient(ApiClientOptions(
    domain=os.getenv("AUTH0_DOMAIN"),
    audience=os.getenv("AUTH0_AUDIENCE")
))


# ------------------------------------
# Authentication decorator
# ------------------------------------
def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid authorization header"}), 401
        
        token = auth_header.split(" ")[1]
        
        try:
            claims = asyncio.run(api_client.verify_access_token(token))
            g.user_claims = claims
            return f(*args, **kwargs)
        except BaseAuthError as e:
            return (
                jsonify({"error": str(e)}),
                e.get_status_code(),
                e.get_headers()
            )
    
    return decorated_function


# --------------------------------------------------
# Public endpoint, no authentication required
# --------------------------------------------------
@app.route("/api/public", methods=["GET"])
def public():
    return jsonify({"message": "This endpoint is public"})


# ------------------------------------------------
# Protected endpoint, requires authentication
# ------------------------------------------------
@app.route("/api/private", methods=["GET"])
@require_auth
def private():
    return jsonify({
        "message": "This endpoint requires authentication",
        "user": g.user_claims.get("sub")
    })



def require_scope(*required_scopes, require_all=True):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            claims = getattr(g, "user_claims", None)

            if not claims:
                return jsonify({
                    "error": "Unauthorized"
                }), 401

            # Auth0 RBAC permissions
            permissions = claims.get("permissions", [])

            # OAuth scopes
            scopes = claims.get("scope", "")

            if isinstance(scopes, str):
                scopes = scopes.split()

            # Normalize granted permissions
            granted = set(permissions) | set(scopes)

            required = set(required_scopes)

            if require_all:
                authorized = required.issubset(granted)
            else:
                authorized = bool(required.intersection(granted))

            if not authorized:
                return jsonify({
                    "error": "Insufficient permissions",
                    "required_permissions": list(required),
                    "granted_permissions": list(granted)
                }), 403

            return f(*args, **kwargs)

        return wrapper
    return decorator


@app.route("/api/admin")
@require_auth
@require_scope("read:messages")
def admin_endpoint():
    return jsonify({
        "message": "Admin access granted",
        "user": g.user_claims.get("sub")
    })


# -----------------------------------------------
# Protected endpoint with permission validation
# -----------------------------------------------
@app.route("/api/private-scoped", methods=["GET"])
@require_auth
@require_scope("read:messages")
def private_scoped():
    print(g.user_claims)
    return jsonify({
        "message": "Private scoped endpoint - read:messages permission granted",
        "user": g.user_claims.get("sub")
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)