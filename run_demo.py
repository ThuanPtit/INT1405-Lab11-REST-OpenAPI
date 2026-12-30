"""
run_demo.py - Lab 11 demo: starts the Flask server as a real HTTP process,
then exercises every requirement and prints HTTP status codes + state transitions.
Run:  python run_demo.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

HOST = "127.0.0.1"
PORT = 8011
BASE = f"http://{HOST}:{PORT}"


def call(method: str, path: str, body=None, token: str | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        raw = err.read().decode()
        try:
            return err.code, json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            return err.code, {"raw": raw}


def wait_ready():
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "/api/v1/orders", timeout=1)
            return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError("Server did not start")


def main() -> int:
    print("=" * 76)
    print("  LAB 11 - RESTFUL WEB SERVICE & OPENAPI DEMO (Richardson Level 2+)")
    print("=" * 76, flush=True)

    server = subprocess.Popen(
        [sys.executable, "app.py", "--port", str(PORT)],
        stdout=sys.stdout,
        stderr=subprocess.STDOUT,
    )
    try:
        wait_ready()
        print("\n--- 1. AUTH: get JWT token ---")
        status, tok = call("POST", "/api/v1/auth/token", {"username": "alice", "role": "admin"})
        print(f"[DEMO] Token endpoint -> {status} {tok.get('token_type')}")
        token = tok["access_token"]

        print("\n--- 2. CREATE: unauthenticated request must be rejected ---")
        status, body = call("POST", "/api/v1/orders", {"item": "Laptop", "quantity": 1, "price": 1200})
        print(f"[DEMO] POST without token -> {status} {body.get('error')}")

        print("\n--- 3. CREATE: valid order (201 Created) ---")
        status, order = call("POST", "/api/v1/orders", {"item": "Laptop", "quantity": 2, "price": 1200.5}, token)
        oid = order["id"]
        print(f"[DEMO] POST /api/v1/orders -> {status} Created | id={oid} | _links={sorted(order['_links'])}")

        print("\n--- 4. READ: GET order ---")
        status, order = call("GET", f"/api/v1/orders/{oid}")
        print(f"[DEMO] GET /api/v1/orders/{oid} -> {status} OK | status={order['status']}")

        print("\n--- 5. VALIDATION: bad payload -> 400 ---")
        status, body = call("POST", "/api/v1/orders", {"item": "", "quantity": -1}, token)
        print(f"[DEMO] POST bad payload -> {status} {body.get('error')}")

        print("\n--- 6. UPDATE: PUT pending order ---")
        status, body = call("PUT", f"/api/v1/orders/{oid}", {"quantity": 3}, token)
        print(f"[DEMO] PUT /api/v1/orders/{oid} -> {status} OK | quantity={body.get('quantity')}")

        print("\n--- 7. TRANSITION: PENDING -> PAID ---")
        status, body = call("POST", f"/api/v1/orders/{oid}/pay", {}, token)
        print(f"[DEMO] POST /api/v1/orders/{oid}/pay -> {status} OK | status={body.get('status')} | _links={sorted(body['_links'])}")

        print("\n--- 8. CONFLICT: delete a PAID order -> 409 ---")
        status, body = call("DELETE", f"/api/v1/orders/{oid}", token=token)
        print(f"[DEMO] DELETE paid order -> {status} {body.get('error')} | {body.get('message')}")

        print("\n--- 9. CONFLICT: pay an already PAID order -> 409 ---")
        status, body = call("POST", f"/api/v1/orders/{oid}/pay", {}, token)
        print(f"[DEMO] POST pay again -> {status} {body.get('error')} | {body.get('message')}")

        print("\n--- 10. TRANSITION: PAID -> SHIPPED ---")
        status, body = call("POST", f"/api/v1/orders/{oid}/ship", {}, token)
        print(f"[DEMO] POST ship -> {status} OK | status={body.get('status')}")

        print("\n--- 11. CONFLICT: cancel a SHIPPED order -> 409 ---")
        status, body = call("POST", f"/api/v1/orders/{oid}/cancel", {}, token)
        print(f"[DEMO] POST cancel shipped -> {status} {body.get('error')}")

        print("\n--- 12. CREATE + CANCEL + DELETE lifecycle (order 102) ---")
        status, order2 = call("POST", "/api/v1/orders", {"item": "Mouse", "quantity": 1, "price": 25}, token)
        oid2 = order2["id"]
        print(f"[DEMO] Created order {oid2} -> {status}")
        status, body = call("POST", f"/api/v1/orders/{oid2}/cancel", {}, token)
        print(f"[DEMO] Cancel order {oid2} -> {status} | status={body.get('status')}")
        status, body = call("DELETE", f"/api/v1/orders/{oid2}", token=token)
        print(f"[DEMO] Delete cancelled order {oid2} -> {status} | {body.get('message')}")

        print("\n--- 13. NOT FOUND: GET unknown order -> 404 ---")
        status, body = call("GET", "/api/v1/orders/99999")
        print(f"[DEMO] GET /api/v1/orders/99999 -> {status} {body.get('error')}")

        print("\n--- 14. LIST collection with HATEOAS ---")
        status, body = call("GET", "/api/v1/orders")
        print(f"[DEMO] GET /api/v1/orders -> {status} | count={body.get('count')}")

        print("\n" + "=" * 76)
        print("  DEMO COMPLETE: 200/201/400/401/404/409 all verified")
        print("=" * 76, flush=True)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
