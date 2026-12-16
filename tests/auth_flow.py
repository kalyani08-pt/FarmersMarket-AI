"""Isolated Flask + Clerk SDK + temporary PostgreSQL contract tests."""
import os
import sys
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jwt
import psycopg
from psycopg.rows import dict_row
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

if os.getenv("FM_TEST_POSTGRES") != "1":
    raise SystemExit("Run only in the disposable fm_test job")
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
origin = "https://market.example.invalid"
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
public = key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
os.environ.update(FM_APPROVED_CLERK_IDS="buyer, north,south", CLERK_SECRET_KEY="sk_test_offline", CLERK_JWT_KEY=public.decode(),
                  CLERK_AUTHORIZED_PARTIES=origin, PYTHON_DOTENV_DISABLED="1")


@contextmanager
def connect():
    with db.transaction():
        yield db


sys.modules["database"] = SimpleNamespace(get_db_connection=connect, check_database=lambda: True)
from app import app


def token(user, **claims):
    now = int(time.time())
    payload = dict(sub=user, azp=origin, sid="sess_local", iat=now-5,
                   nbf=now-5, exp=now+120, iss="https://example.clerk.accounts.dev")
    payload.update(claims)
    return jwt.encode(payload, key, algorithm="RS256", headers={"kid":"local"})


class Flow(unittest.TestCase):
    def setUp(self):
        global db
        db = psycopg.connect("host=127.0.0.1 dbname=fm_test user=postgres",
                             autocommit=True, row_factory=dict_row)
        self.addCleanup(db.close)
        db.execute("SET search_path TO pg_temp")
        sql = (root/"backend/schema.sql").read_text(encoding="utf-8-sig")
        db.execute(sql.replace("CREATE TABLE","CREATE TEMP TABLE"))
        self.client = app.test_client()
        self.item = dict(name="Fresh Milk", unit_price="57.00", stock_quantity=40, category_id=1)

    def call(self, method, path, code, user=None, bearer=None, **kwargs):
        if user:
            bearer = token(user)
        headers = {"Authorization":"Bearer "+bearer} if bearer else {}
        res = self.client.open("/api/"+path, method=method, headers=headers, **kwargs)
        self.assertEqual(res.status_code,code,(path,res.get_json(silent=True)))
        for header,value in [("Cache-Control","no-store"),("X-Frame-Options","DENY"),
                             ("X-Content-Type-Options","nosniff"),("Referrer-Policy","no-referrer")]:
            self.assertEqual(res.headers.get(header),value)
        return res.get_json()

    def register(self,user,role="consumer",code=201,verified=True):
        record = dict(primary_email_address_id="em1",first_name="Test",
                      email_addresses=[dict(id="em1",email_address=user+"@example.invalid",
                      verification={"status":"verified" if verified else "unverified"})])
        with patch("app.httpx.get") as get:
            get.return_value.json.return_value = record
            return self.call("POST","register",code,user,json=dict(role=role,farm_name="Test Farm",
                             location="Pune",email="ignored@example.invalid",clerk_id="ignored"))

    def test_sessions(self):
        self.call("GET","me",401)
        other = rsa.generate_private_key(public_exponent=65537,key_size=2048)
        other_public = other.public_key().public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo)
        with patch.dict(os.environ,CLERK_JWT_KEY=other_public.decode()):
            self.call("GET","me",401,"buyer")
        self.call("GET","me",401,bearer=token("buyer",azp="https://other.invalid"))
        self.call("GET","me",401,bearer=token("buyer",exp=int(time.time())-300))
        self.call("GET","me",200,"buyer")
        with patch.dict(os.environ,CLERK_JWT_KEY=""):
            self.call("GET","me",503,"buyer")

    def test_approval(self):
        self.call("GET", "products", 401)
        for verb, path in [("GET", "me"), ("GET", "products"), ("POST", "register"),
                           ("POST", "checkout"), ("GET", "consumer/orders"),
                           ("POST", "farmer/products"), ("GET", "farmer/orders"),
                           ("POST", "cart"), ("PATCH", "farmer/orders/1/status")]:
            res = self.call(verb, path, 403, "visitor", json={"clerk_id":"buyer"})
            self.assertEqual(res["code"], "approval_required")
        self.register("buyer")
        session = token("buyer")
        for ids in ("", "buyer2", "north, south"):
            with patch.dict(os.environ, FM_APPROVED_CLERK_IDS=ids):
                self.call("GET", "me", 403, bearer=session)
                self.call("POST", "checkout", 403, bearer=session)
        self.call("GET", "me", 200, bearer=session)

    def test_registration(self):
        self.register("buyer",code=400,verified=False)
        self.assertFalse(self.call("GET","me",200,"buyer")["registered"])
        record = self.register("buyer")["data"]
        self.assertEqual(record["email"],"buyer@example.invalid")
        self.assertEqual(record["clerk_id"],"buyer")
        self.register("buyer","farmer",409)
        self.assertEqual(self.call("GET","me",200,"buyer")["data"]["role"],"consumer")
        self.call("GET","farmer/products",403,"buyer")
        self.call("GET","farmer/forecast",403,"buyer")

    def test_listings(self):
        self.register("north","farmer")
        self.register("south","farmer")
        self.call("GET","cart",403,"north")
        self.call("GET","farmer/forecast",200,"north")
        for value in ["0","-1","1.001","NaN"]:
            self.call("POST","farmer/products",400,"north",json=dict(self.item,unit_price=value))
        self.call("POST","farmer/products",201,"north",json=self.item)
        self.call("PUT","farmer/products/1",404,"south",json=self.item)
        path = "farmer/products/1/status"
        self.call("PATCH",path,404,"south",json={"is_active":False})
        self.assertEqual(len(self.call("GET","products?search=milk",200,"buyer")["data"]),1)
        self.call("PATCH",path,200,"north",json={"is_active":False})
        self.assertEqual(self.call("GET","products",200,"buyer")["data"],[])

    def test_checkout(self):
        self.register("north","farmer")
        self.register("buyer")
        self.call("POST","farmer/products",201,"north",json=self.item)
        self.call("POST","cart",201,"buyer",json=dict(product_id=1,quantity=2))
        self.call("POST","checkout",201,"buyer",json=dict(delivery_address="1 Test Road, Pune"))
        for path,user in [("consumer/orders","buyer"),("farmer/orders","north")]:
            self.assertEqual(len(self.call("GET",path,200,user)["data"]),1)
        self.assertEqual(db.execute("SELECT stock_quantity FROM products").fetchone()["stock_quantity"],38)
        self.call("PATCH","consumer/orders/1/cancel",200,"buyer")
        self.assertEqual(db.execute("SELECT stock_quantity FROM products").fetchone()["stock_quantity"],40)

    def test_limits(self):
        self.call("POST","register",413,"buyer",data=b" "*(1024*1024+1),content_type="application/json")
        self.call("GET","missing",404)
        self.call("POST","me",405)


if __name__=="__main__":
    unittest.main(verbosity=2)
