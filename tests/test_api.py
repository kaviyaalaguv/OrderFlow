import unittest, tempfile, os
from pathlib import Path
from unittest.mock import patch
import database
from app import app

class OrderFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p=patch.object(database,'DATABASE',Path(self.tmp.name)/'test.db'); self.p.start(); self.addCleanup(self.p.stop)
        self.env=patch.dict(os.environ,{'ORDERFLOW_READ_ONLY':'0'}); self.env.start(); self.addCleanup(self.env.stop)
        database.init_db(); self.c=app.test_client()
        self.assertEqual(self.c.post('/api/products',json={'name':'Lamp','price':'49.99','stock':50}).status_code,201)
        self.assertEqual(self.c.post('/api/customers',json={'name':'Hotel','email':'hotel@example.com'}).status_code,201)
    def order(self,q): return self.c.post('/api/orders',json={'customer_id':1,'product_id':1,'quantity':q})
    def stock(self): return self.c.get('/api/products').json[0]['stock']
    def status(self,i,s): return self.c.patch(f'/api/orders/{i}/status',json={'status':s})
    def test_lifecycle(self):
        r=self.order(5); self.assertEqual(r.status_code,201); self.assertEqual(r.json['total'],249.95); self.assertEqual(self.stock(),45)
        self.assertEqual(self.status(1,'Processing').status_code,200); self.assertEqual(self.c.get('/api/dashboard').json['revenue'],0)
        self.assertEqual(self.status(1,'Completed').status_code,200); self.assertEqual(self.c.get('/api/dashboard').json['revenue'],249.95)
        self.assertEqual(self.status(1,'Cancelled').status_code,400)
    def test_insufficient(self):
        self.assertEqual(self.order(100).status_code,409); self.assertEqual(self.stock(),50); self.assertEqual(self.c.get('/api/orders').json,[])
    def test_cancel(self):
        self.order(3); self.assertEqual(self.stock(),47); self.assertEqual(self.status(1,'Cancelled').status_code,200); self.assertEqual(self.stock(),50); self.assertEqual(self.status(1,'Cancelled').status_code,400); self.assertEqual(self.stock(),50)
    def test_validation(self):
        self.assertEqual(self.order(0).status_code,400); self.assertEqual(self.c.post('/api/customers',json={'name':'A','email':'a@b.com','phone':'Leave empty'}).status_code,400)
        self.assertEqual(self.c.post('/api/orders',json=[1]).status_code,400)
    def test_analytics(self):
        self.order(2); self.status(1,'Processing'); self.status(1,'Completed'); d=self.c.get('/api/analytics').json; self.assertEqual(d['trend'][0]['total'],99.98); self.assertEqual(d['statuses'][0]['count'],1)
    def test_read_only(self):
        with patch.dict(os.environ,{'ORDERFLOW_READ_ONLY':'1'}):
            self.assertEqual(self.order(1).status_code,403); self.assertEqual(self.c.get('/api/dashboard').status_code,200)
    def test_pages(self):
        for path in ['/','/products','/customers','/orders']: self.assertEqual(self.c.get(path).status_code,200)
