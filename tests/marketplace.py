"""Standalone Flask integration suite with simulated Clerk identities. No .env reads."""
import os, sys, re, sqlite3, unittest
from types import SimpleNamespace
from pathlib import Path
from contextlib import contextmanager
from decimal import Decimal
from flask import Flask

root = Path(os.environ.get("FM_SOURCE", Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(root/"backend"))
pg = os.getenv("FM_TEST_POSTGRES") == "1"
os.environ.update(CLERK_SECRET_KEY="fixture",CLERK_JWT_KEY="fixture",CLERK_AUTHORIZED_PARTIES="http://localhost:5173")

os.environ["FM_APPROVED_CLERK_IDS"] = "buyer,other,north,south"

class Offline:
    def __init__(self, schema):
        self.db = sqlite3.connect(":memory:",isolation_level=None)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.row_factory = lambda c,row: {
            col[0]:Decimal(str(v)) if col[0] in ("unit_price","total_amount","subtotal","price_at_purchase") else v
            for col,v in zip(c.description,row)}
        self.db.executescript(schema.replace("BIGINT GENERATED ALWAYS AS IDENTITY","INTEGER")
                              .replace("NOW()","CURRENT_TIMESTAMP"))

    def execute(self,sql,args=()):
        sql=re.sub(r"FOR UPDATE(?: OF p)?","",sql)
        return self.db.execute(sql.replace("%s","?").replace("NOW()","CURRENT_TIMESTAMP"),
                               tuple(str(x) if isinstance(x,Decimal) else x for x in args))

@contextmanager
def connect():
    if pg:
        with db.transaction():
            yield db
    else:
        db.execute("BEGIN")
        try:
            yield db
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise

def identity(request,options):
    user=request.headers["Authorization"].split()[-1]
    return SimpleNamespace(is_signed_in=user!="expired",payload=dict(sub=user,azp="http://localhost:5173"))

sys.modules["database"]=SimpleNamespace(get_db_connection=connect)
sys.modules["dotenv"]=SimpleNamespace(load_dotenv=lambda *a,**k:None)
sys.modules["clerk_backend_api"]=SimpleNamespace(authenticate_request=identity,AuthenticateRequestOptions=dict)
import orders, forecast
app=Flask(__name__)
app.testing=True
app.register_blueprint(orders.orders_bp)
app.register_blueprint(forecast.forecast_bp)

class Market(unittest.TestCase):
    def setUp(self):
        global db
        schema=(root/"backend/schema.sql").read_text(encoding="utf-8-sig")
        if pg:
            import psycopg
            from psycopg.rows import dict_row
            db=psycopg.connect("host=127.0.0.1 dbname=fm_test user=postgres",autocommit=True,row_factory=dict_row)
            self.addCleanup(db.close)
            db.execute("SET search_path TO pg_temp")
            db.execute(schema.replace("CREATE TABLE","CREATE TEMP TABLE"))
        else:
            db=Offline(schema)
            self.addCleanup(db.db.close)
        for i,key in enumerate(("buyer","other","north","south"),1):
            role="consumer" if i<3 else "farmer"
            db.execute("INSERT INTO users(clerk_id,full_name,email,role) VALUES(%s,%s,%s,%s)",
                       (key,key,key+"@example.invalid",role))
            if i<3:
                db.execute("INSERT INTO customer_profiles(user_id) VALUES(%s)",(i,))
            else:
                db.execute("INSERT INTO farmer_profiles(user_id,farm_name,location) VALUES(%s,%s,'Test')",(i,key))
        db.execute("""INSERT INTO products(farmer_id,category_id,name,unit_price,stock_quantity)
                   VALUES (1,1,'Onion',20.25,10),(2,1,'Tomato',12.50,5),(1,1,'Carrot',7,6)""")
        self.client=app.test_client()

    def call(self,method,path,expected_http=200,user="buyer",**data):
        headers={"Authorization":"Bearer "+user} if user else {}
        res=self.client.open("/api/"+path,method=method,headers=headers,json=data)
        self.assertEqual(res.status_code,expected_http,(method,path,res.json))
        return res.json.get("data")

    def stock(self):
        return [i["stock_quantity"] for i in db.execute("SELECT stock_quantity FROM products ORDER BY id").fetchall()]

    def add(self,p=1,q=1,status=201,user="buyer"):
        self.call("POST","cart",status,user,product_id=p,quantity=q)

    def buy(self,status=201,user="buyer"):
        return self.call("POST","checkout",status,user,delivery_address="1 Test Road, Nashik")

    def test_cart(self):
        for q in (0,-1,True,"1",1.5,None):
            self.add(1,q,400)
        self.add(1,2)
        self.add(1,3)
        self.add(1,6,409)
        cart=self.call("GET","cart")
        self.assertEqual(cart["count"],1)
        self.assertEqual(Decimal(str(cart["total"])),Decimal("101.25"))
        self.call("PUT","cart/1",quantity=4)
        self.call("PUT","cart/1",409,quantity=11)
        self.call("DELETE","cart/1")
        self.assertEqual(self.call("GET","cart")["items"],[])
        self.assertEqual(self.stock(),[10,5,6])

    def test_split_and_purchase_price(self):
        self.add(1,2)
        self.add(2,3)
        self.add(3)
        self.call("POST","checkout",400,delivery_address="short")
        self.assertEqual(len(self.buy()["orders"]),2)
        self.assertEqual(self.stock(),[8,2,5])
        self.buy(409)
        db.execute("UPDATE products SET unit_price=99")
        self.assertEqual(len(self.call("GET","consumer/orders")),2)
        for who,total,count in (("north","47.50",2),("south","37.50",1)):
            rows=self.call("GET","farmer/orders",200,who)
            self.assertEqual(len(rows),1)
            self.assertEqual(len(rows[0]["items"]),count)
            self.assertEqual(Decimal(str(rows[0]["total_amount"])),Decimal(total))
            self.assertEqual(sum(Decimal(str(i["subtotal"])) for i in rows[0]["items"]),Decimal(total))

    def test_cancel_once(self):
        self.add(1,4)
        self.buy()
        self.call("PATCH","consumer/orders/1/cancel")
        self.call("PATCH","consumer/orders/1/cancel",409)
        self.assertEqual(self.stock(),[10,5,6])

    def test_farmer_status(self):
        self.add(2,2)
        self.buy()
        path="farmer/orders/1/status"
        self.call("PATCH",path,409,"south",status="completed")
        self.call("PATCH",path,200,"south",status="confirmed")
        self.call("PATCH","consumer/orders/1/cancel",409)
        self.call("PATCH",path,200,"south",status="cancelled")
        self.call("PATCH",path,409,"south",status="cancelled")
        self.assertEqual(self.stock(),[10,5,6])

    def test_last_stock(self):
        self.add(1,10)
        self.add(user="other")
        self.buy()
        self.buy(409,"other")
        self.assertEqual(self.stock(),[0,5,6])
        self.assertEqual(self.call("GET","cart",200,"other")["count"],1)

    def test_rollback_after_first_farm(self):
        self.add(1,2)
        self.add(2,1)
        db.execute("CREATE UNIQUE INDEX at_most_one ON orders(customer_id)")
        if pg:
            from psycopg.errors import UniqueViolation as Expected
        else:
            Expected=sqlite3.IntegrityError
        with self.assertRaises(Expected):
            self.buy()
        self.assertEqual(self.stock(),[10,5,6])
        self.assertEqual(self.call("GET","consumer/orders"),[])
        self.assertEqual(self.call("GET","cart")["count"],2)

    def test_access(self):
        self.call("GET","cart",401,"")
        self.call("GET","cart",401,"expired")
        self.call("GET","cart",403,"north")
        self.call("GET","farmer/forecast",403)
        self.assertEqual(len(self.call("GET","farmer/forecast",200,"north")["history"]),36)
        self.add()
        self.call("PUT","cart/1",404,"other",quantity=2)
        self.call("DELETE","cart/1",404,"other")
        self.buy()
        self.call("PATCH","consumer/orders/1/cancel",404,"other")
        self.call("PATCH","farmer/orders/1/status",404,"south",status="confirmed")
        self.assertEqual(self.stock(),[9,5,6])

if __name__=="__main__":
    unittest.main(verbosity=2)
