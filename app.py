"""
app.py - Lab 11: RESTful Web Service (Richardson Level 2+) + OpenAPI 3.0
Order service /api/v1/orders with:
  * Full HTTP verbs GET/POST/PUT/DELETE
  * Proper status codes: 200/201/204/400/401/404/409
  * HATEOAS _links computed from current order state
  * JWT (HS256, stdlib HMAC) authentication filter on write endpoints
  * OpenAPI 3.0 contract in openapi.yaml

Run:  python app.py --port 8011
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import secrets
import sys
import time
from threading import Lock

from flask import Flask, jsonify, request

JWT_SECRET = b"PTIT-INT1405-LAB11-JWT-DEMO-SECRET-KEY-CHANGE-IN-PROD"
JWT_TTL_SECONDS = 3600
JWT_ALG = "HS256"

app = Flask(__name__)
_lock = Lock()
_orders: dict[int, dict] = {}
_next_id = [101]
_revoked: set[str] = set()

VALID_STATES = {"PENDING", "PAID", "SHIPPED", "CANCELLED"}


def log(line: str) -> None:
    print(line, flush=True)


# --------------------------------------------------------------------------- #
#  Minimal JWT (HS256) implementation - no external library needed
# --------------------------------------------------------------------------- #

def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def encode_jwt(subject: str, role: str = "user") -> str:
    header = {"alg": JWT_ALG, "typ": "JWT"}
    now = int(time.time())
    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + JWT_TTL_SECONDS,
        "jti": secrets.token_hex(8),
    }
    h = _b64url(json.dumps(header, separators=(",", ":")).encode())
    p = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{h}.{p}".encode("ascii")
    sig = hmac.new(JWT_SECRET, signing_input, hashlib.sha256).digest()
    return f"{h}.{p}.{_b64url(sig)}"


def decode_jwt(token: str) -> dict:
    try:
        h_b64, p_b64, s_b64 = token.split(".")
        signing_input = f"{h_b64}.{p_b64}".encode("ascii")
        expected = hmac.new(JWT_SECRET, signing_input, hashlib.sha256).digest()
        provided = _b64url_decode(s_b64)
        if not hmac.compare_digest(expected, provided):
            raise ValueError("bad signature")
        header = json.loads(_b64url_decode(h_b64))
        if header.get("alg") != JWT_ALG:
            raise ValueError("unsupported alg")
        payload = json.loads(_b64url_decode(p_b64))
        if payload.get("exp", 0) < int(time.time()):
            raise ValueError("token expired")
        if payload.get("jti") in _revoked:
            raise ValueError("token revoked")
        return payload
    except Exception as exc:
        raise ValueError(f"invalid token: {exc}") from exc


def _bearer_token() -> str | None:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[len("Bearer "):].strip()
    return None


def auth_filter():
    """Return (payload, None) or (None, error_response)."""
    token = _bearer_token()
    if not token:
        log(f"[AUTH] Missing Bearer token on {request.method} {request.path} -> 401 Unauthorized")
        return None, (jsonify({"error": "Unauthorized", "message": "Missing Bearer token"}), 401)
    try:
        payload = decode_jwt(token)
    except ValueError as exc:
        log(f"[AUTH] JWT Rejected: {exc} -> 401 Unauthorized")
        return None, (jsonify({"error": "Unauthorized", "message": str(exc)}), 401)
    log(f"[AUTH] JWT Validated | sub={payload['sub']} role={payload['role']} exp={payload['exp']}")
    return payload, None


# --------------------------------------------------------------------------- #
#  Resource / HATEOAS helpers
# --------------------------------------------------------------------------- #

def order_links(order: dict) -> dict:
    oid = order["id"]
    base = f"/api/v1/orders/{oid}"
    links = {"self": {"href": base, "method": "GET"}}
    state = order["status"]
    if state == "PENDING":
        links["update"] = {"href": base, "method": "PUT"}
        links["pay"] = {"href": f"{base}/pay", "method": "POST"}
        links["cancel"] = {"href": f"{base}/cancel", "method": "POST"}
        links["delete"] = {"href": base, "method": "DELETE"}
    elif state == "PAID":
        links["ship"] = {"href": f"{base}/ship", "method": "POST"}
        links["cancel"] = {"href": f"{base}/cancel", "method": "POST"}
    links["collection"] = {"href": "/api/v1/orders", "method": "GET"}
    return links


def serialize(order: dict) -> dict:
    data = {
        "id": order["id"],
        "item": order["item"],
        "quantity": order["quantity"],
        "price": order["price"],
        "status": order["status"],
        "created_at": order["created_at"],
        "updated_at": order["updated_at"],
    }
    data["_links"] = order_links(order)
    return data


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _validate_body(body, require_all: bool = True):
    if not isinstance(body, dict):
        return None, "Request body must be a JSON object"
    errors = []
    item = body.get("item")
    qty = body.get("quantity")
    price = body.get("price")
    if require_all or "item" in body:
        if not isinstance(item, str) or not item.strip():
            errors.append("item must be a non-empty string")
    if require_all or "quantity" in body:
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            errors.append("quantity must be a positive integer")
    if require_all or "price" in body:
        if not isinstance(price, (int, float)) or isinstance(price, bool) or price < 0:
            errors.append("price must be a non-negative number")
    if errors:
        return None, "; ".join(errors)
    return body, None


def _find(order_id: int):
    return _orders.get(order_id)


@app.after_request
def log_response(response):
    log(f"[HTTP {request.method} {request.path}] -> {response.status_code} {response.status}")
    return response


# --------------------------------------------------------------------------- #
#  Endpoints
# --------------------------------------------------------------------------- #

@app.post("/api/v1/auth/token")
def issue_token():
    body = request.get_json(silent=True) or {}
    username = body.get("username", "demo-user")
    role = body.get("role", "user")
    if not isinstance(username, str) or not username.strip():
        return jsonify({"error": "Bad Request", "message": "username is required"}), 400
    token = encode_jwt(username, role)
    log(f"[AUTH] Token issued for {username} (role={role})")
    return jsonify({"access_token": token, "token_type": "Bearer", "expires_in": JWT_TTL_SECONDS}), 200


@app.get("/api/v1/orders")
def list_orders():
    with _lock:
        items = [serialize(o) for o in sorted(_orders.values(), key=lambda x: x["id"])]
    return jsonify({"count": len(items), "orders": items, "_links": {"self": {"href": "/api/v1/orders", "method": "GET"}, "create": {"href": "/api/v1/orders", "method": "POST"}}}), 200


@app.post("/api/v1/orders")
def create_order():
    _, err = auth_filter()
    if err:
        return err
    body = request.get_json(silent=True)
    _, msg = _validate_body(body, require_all=True)
    if msg:
        log(f"[HTTP] 400 Bad Request | {msg}")
        return jsonify({"error": "Bad Request", "message": msg}), 400
    with _lock:
        oid = _next_id[0]
        _next_id[0] += 1
        order = {
            "id": oid,
            "item": body["item"].strip(),
            "quantity": body["quantity"],
            "price": body["price"],
            "status": "PENDING",
            "created_at": _now(),
            "updated_at": _now(),
        }
        _orders[oid] = order
        data = serialize(order)
    log(f"[STATE] Order {oid} Created | status=PENDING")
    return jsonify(data), 201


@app.get("/api/v1/orders/<int:order_id>")
def get_order(order_id: int):
    with _lock:
        order = _find(order_id)
        if not order:
            log(f"[HTTP] 404 Not Found | Order {order_id} does not exist")
            return jsonify({"error": "Not Found", "message": f"Order {order_id} not found"}), 404
        return jsonify(serialize(order)), 200


@app.put("/api/v1/orders/<int:order_id>")
def update_order(order_id: int):
    _, err = auth_filter()
    if err:
        return err
    body = request.get_json(silent=True)
    _, msg = _validate_body(body, require_all=False)
    if msg:
        return jsonify({"error": "Bad Request", "message": msg}), 400
    with _lock:
        order = _find(order_id)
        if not order:
            return jsonify({"error": "Not Found", "message": f"Order {order_id} not found"}), 404
        if order["status"] != "PENDING":
            log(f"[HTTP] 409 Conflict | Cannot update order {order_id} in state {order['status']}")
            return jsonify({"error": "Conflict", "message": f"Cannot update order in state {order['status']}"}), 409
        for field in ("item", "quantity", "price"):
            if field in body:
                order[field] = body[field]
        order["updated_at"] = _now()
        data = serialize(order)
    log(f"[STATE] Order {order_id} Updated | status=PENDING")
    return jsonify(data), 200


def _transition(order_id: int, action: str, target: str, allowed_from: set[str]) -> tuple:
    payload, err = auth_filter()
    if err:
        return err
    with _lock:
        order = _find(order_id)
        if not order:
            return jsonify({"error": "Not Found", "message": f"Order {order_id} not found"}), 404
        current = order["status"]
        if current not in allowed_from:
            log(f"[HTTP] 409 Conflict | Cannot {action} order {order_id} in state {current}")
            if action == "delete":
                log("[STATE] 409 Conflict | Cannot delete paid order") if current == "PAID" else None
            return jsonify({
                "error": "Conflict",
                "message": f"Cannot {action} order {order_id} in state {current}",
                "current_state": current,
                "allowed_from": sorted(allowed_from),
            }), 409
        order["status"] = target
        order["updated_at"] = _now()
        data = serialize(order)
    log(f"[STATE] JWT Validated | State Updated to {target} (order {order_id}, by {payload['sub']})")
    return jsonify(data), 200


@app.post("/api/v1/orders/<int:order_id>/pay")
def pay_order(order_id: int):
    return _transition(order_id, "pay", "PAID", {"PENDING"})


@app.post("/api/v1/orders/<int:order_id>/ship")
def ship_order(order_id: int):
    return _transition(order_id, "ship", "SHIPPED", {"PAID"})


@app.post("/api/v1/orders/<int:order_id>/cancel")
def cancel_order(order_id: int):
    return _transition(order_id, "cancel", "CANCELLED", {"PENDING", "PAID"})


@app.delete("/api/v1/orders/<int:order_id>")
def delete_order(order_id: int):
    _, err = auth_filter()
    if err:
        return err
    with _lock:
        order = _find(order_id)
        if not order:
            return jsonify({"error": "Not Found", "message": f"Order {order_id} not found"}), 404
        if order["status"] in ("PAID", "SHIPPED"):
            if order["status"] == "PAID":
                log("[STATE] 409 Conflict | Cannot delete paid order")
            else:
                log(f"[STATE] 409 Conflict | Cannot delete shipped order")
            return jsonify({"error": "Conflict", "message": f"Cannot delete {order['status'].lower()} order"}), 409
        del _orders[order_id]
    log(f"[STATE] Order {order_id} Deleted | status=DELETED")
    return jsonify({"message": f"Order {order_id} deleted"}), 200


@app.errorhandler(400)
def bad_request(_e):
    return jsonify({"error": "Bad Request", "message": "Malformed request"}), 400


@app.errorhandler(404)
def not_found(_e):
    return jsonify({"error": "Not Found", "message": "Resource not found"}), 404


@app.errorhandler(405)
def method_not_allowed(_e):
    return jsonify({"error": "Method Not Allowed", "message": "HTTP method not allowed on this resource"}), 405


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Lab 11 RESTful Order Service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8011)
    args = parser.parse_args(argv)
    log("=" * 70)
    log("  LAB 11 - RESTFUL WEB SERVICE & OPENAPI SIMULATOR (Richardson L2+)")
    log(f"  Listening on http://{args.host}:{args.port}")
    log("  Contract: openapi.yaml (OpenAPI 3.0) | Auth: Bearer JWT (HS256)")
    log("=" * 70)
    app.run(host=args.host, port=args.port, debug=False, use_reloader=False, threaded=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
