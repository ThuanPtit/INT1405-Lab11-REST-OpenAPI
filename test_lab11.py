"""test_lab11.py - Automated unit tests (Flask test client) for Lab 11."""

import unittest
import app as app_module


class TestLab11(unittest.TestCase):
    def setUp(self):
        app_module._orders.clear()
        app_module._next_id[0] = 101
        self.client = app_module.app.test_client()
        r = self.client.post("/api/v1/auth/token", json={"username": "tester"})
        self.token = r.get_json()["access_token"]
        self.h = {"Authorization": f"Bearer {self.token}"}

    def _create(self):
        r = self.client.post("/api/v1/orders", json={"item": "Book", "quantity": 1, "price": 10}, headers=self.h)
        self.assertEqual(r.status_code, 201)
        return r.get_json()["id"]

    def test_full_commit_lifecycle(self):
        oid = self._create()
        r = self.client.post(f"/api/v1/orders/{oid}/pay", headers=self.h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "PAID")
        self.assertIn("ship", r.get_json()["_links"])
        r = self.client.post(f"/api/v1/orders/{oid}/ship", headers=self.h)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["status"], "SHIPPED")

    def test_auth_required_on_mutations(self):
        r = self.client.post("/api/v1/orders", json={"item": "X", "quantity": 1, "price": 1})
        self.assertEqual(r.status_code, 401)
        oid = self._create()
        self.assertEqual(self.client.put(f"/api/v1/orders/{oid}", json={"quantity": 2}).status_code, 401)
        self.assertEqual(self.client.delete(f"/api/v1/orders/{oid}").status_code, 401)

    def test_conflicts(self):
        oid = self._create()
        self.client.post(f"/api/v1/orders/{oid}/pay", headers=self.h)
        self.assertEqual(self.client.delete(f"/api/v1/orders/{oid}", headers=self.h).status_code, 409)
        self.assertEqual(self.client.post(f"/api/v1/orders/{oid}/pay", headers=self.h).status_code, 409)
        self.assertEqual(self.client.post(f"/api/v1/orders/{oid}/cancel", headers=self.h).status_code, 200)
        self.assertEqual(self.client.post(f"/api/v1/orders/{oid}/ship", headers=self.h).status_code, 409)

    def test_validation_and_not_found(self):
        self.assertEqual(self.client.post("/api/v1/orders", json={"item": "", "quantity": 0}, headers=self.h).status_code, 400)
        self.assertEqual(self.client.get("/api/v1/orders/12345").status_code, 404)
        self.assertEqual(self.client.post("/api/v1/orders/12345/pay", headers=self.h).status_code, 404)

    def test_bad_jwt(self):
        r = self.client.get("/api/v1/orders", headers={"Authorization": "Bearer abc.def.ghi"})
        self.assertEqual(r.status_code, 200)  # GET is public
        r = self.client.post("/api/v1/orders", json={"item": "A", "quantity": 1, "price": 1},
                             headers={"Authorization": "Bearer abc.def.ghi"})
        self.assertEqual(r.status_code, 401)


if __name__ == "__main__":
    unittest.main()
