"""
GroceryPro v2 — Advanced Grocery Store Management System
"""
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, make_response
import sqlite3, hashlib, os, csv, io
from datetime import datetime, date, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = 'grocypro_secret_key_v2_2024'
DB = 'grocery.db'

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def expiry_status(d):
    if not d: return 'unknown'
    try:
        exp = date.fromisoformat(str(d)[:10]); today = date.today()
        if exp < today: return 'expired'
        if exp <= today + timedelta(30): return 'expiring_soon'
        return 'ok'
    except: return 'unknown'

def init_db():
    conn = get_db(); c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,username TEXT UNIQUE NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'staff',full_name TEXT,email TEXT,phone TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,category TEXT,contact_person TEXT,phone TEXT,email TEXT,address TEXT,gstin TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,category TEXT NOT NULL,barcode TEXT UNIQUE,price REAL NOT NULL,mrp REAL,cost_price REAL,stock REAL NOT NULL DEFAULT 0,unit TEXT NOT NULL DEFAULT 'piece',low_stock_alert REAL NOT NULL DEFAULT 10,manufacture_date TEXT,expiry_date TEXT,brand TEXT,batch_no TEXT,hsn_code TEXT,gst_percent REAL NOT NULL DEFAULT 0,image_emoji TEXT DEFAULT '🛒',image_color TEXT DEFAULT '#f0f4ff',supplier_id INTEGER,supplier_name TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(supplier_id) REFERENCES suppliers(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,phone TEXT UNIQUE,email TEXT,address TEXT,loyalty_points INTEGER NOT NULL DEFAULT 0,total_spent REAL NOT NULL DEFAULT 0,visit_count INTEGER NOT NULL DEFAULT 0,created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS bills(id INTEGER PRIMARY KEY AUTOINCREMENT,bill_number TEXT UNIQUE NOT NULL,customer_id INTEGER,customer_name TEXT,customer_mobile TEXT,subtotal REAL NOT NULL DEFAULT 0,discount_type TEXT DEFAULT 'flat',discount_value REAL NOT NULL DEFAULT 0,discount_amount REAL NOT NULL DEFAULT 0,gst_amount REAL NOT NULL DEFAULT 0,loyalty_points_used INTEGER NOT NULL DEFAULT 0,loyalty_points_earned INTEGER NOT NULL DEFAULT 0,total REAL NOT NULL,payment_method TEXT DEFAULT 'cash',notes TEXT,created_at TEXT NOT NULL,created_by TEXT NOT NULL,FOREIGN KEY(customer_id) REFERENCES customers(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS bill_items(id INTEGER PRIMARY KEY AUTOINCREMENT,bill_id INTEGER NOT NULL,product_id INTEGER NOT NULL,product_name TEXT NOT NULL,quantity REAL NOT NULL,price REAL NOT NULL,gst_percent REAL NOT NULL DEFAULT 0,gst_amount REAL NOT NULL DEFAULT 0,subtotal REAL NOT NULL,FOREIGN KEY(bill_id) REFERENCES bills(id),FOREIGN KEY(product_id) REFERENCES products(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS purchase_orders(id INTEGER PRIMARY KEY AUTOINCREMENT,po_number TEXT UNIQUE NOT NULL,supplier_id INTEGER,supplier_name TEXT,total_value REAL NOT NULL DEFAULT 0,status TEXT NOT NULL DEFAULT 'pending',expected_date TEXT,notes TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,created_by TEXT NOT NULL,received_at TEXT,FOREIGN KEY(supplier_id) REFERENCES suppliers(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS purchase_order_items(id INTEGER PRIMARY KEY AUTOINCREMENT,po_id INTEGER NOT NULL,product_id INTEGER NOT NULL,product_name TEXT NOT NULL,quantity REAL NOT NULL,unit_cost REAL NOT NULL DEFAULT 0,total_cost REAL NOT NULL DEFAULT 0,FOREIGN KEY(po_id) REFERENCES purchase_orders(id),FOREIGN KEY(product_id) REFERENCES products(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS returns(id INTEGER PRIMARY KEY AUTOINCREMENT,return_number TEXT UNIQUE NOT NULL,bill_id INTEGER,bill_number TEXT,product_name TEXT NOT NULL,quantity REAL NOT NULL,refund_amount REAL NOT NULL,refund_method TEXT DEFAULT 'cash',reason TEXT,notes TEXT,status TEXT NOT NULL DEFAULT 'approved',customer_name TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,created_by TEXT NOT NULL,FOREIGN KEY(bill_id) REFERENCES bills(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS activity_log(id INTEGER PRIMARY KEY AUTOINCREMENT,user TEXT NOT NULL,action TEXT NOT NULL,details TEXT,ip_address TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')

    for uname,pw,role,fn in[('admin','admin123','admin','System Admin'),('manager','manager123','manager','Store Manager'),('staff','staff123','staff','Sales Staff')]:
        hpw=hashlib.sha256(pw.encode()).hexdigest()
        c.execute("INSERT OR IGNORE INTO users(username,password,role,full_name)VALUES(?,?,?,?)",(uname,hpw,role,fn))

    today=date.today().isoformat(); soon=(date.today()+timedelta(10)).isoformat()
    lng=(date.today()+timedelta(180)).isoformat(); mr=(date.today()-timedelta(5)).isoformat(); mo=(date.today()-timedelta(60)).isoformat()

    prods=[('Rice (Sona Masoori)','Grains','8901030001',55,60,42,100,'kg',20,mo,lng,'India Gate','BTH001','1006',0,'🍚','#fef9e7'),
           ('Wheat Flour (Atta)','Grains','8901030002',45,50,38,80,'kg',15,mo,lng,'Aashirvaad','BTH002','1101',0,'🌾','#fdf2e9'),
           ('Toor Dal','Pulses','8901030003',120,130,98,60,'kg',10,mo,lng,'Tata Sampann','BTH003','0713',0,'🫘','#fef5e4'),
           ('Sunflower Oil','Oils','8901030004',160,175,128,40,'litre',5,mo,lng,'Fortune','BTH004','1512',5,'🫙','#fff9c4'),
           ('Tomato','Vegetables','8901030005',30,None,20,25,'kg',5,today,soon,'Fresh Farm','BTH005','0702',0,'🍅','#fdecea'),
           ('Sugar','Grocery','8901030006',42,45,34,70,'kg',10,mo,lng,'Uttam','BTH006','1701',5,'🧂','#f8f9fa'),
           ('Milk (Full Cream)','Dairy','8901030007',58,60,44,30,'litre',10,mr,soon,'Amul','BTH007','0401',5,'🥛','#e8f4f8'),
           ('Bread (Whole Wheat)','Bakery','8901030008',45,48,36,20,'pack',5,mr,soon,'Britannia','BTH008','1905',12,'🍞','#fef5e4'),
           ('Tea Powder','Beverages','8901030009',280,300,210,20,'kg',5,mo,lng,'Tata Tea','BTH009','0902',5,'🍵','#e8f5e9'),
           ('Eggs (Farm Fresh)','Dairy','8901030010',90,None,64,15,'dozen',3,mr,soon,'Suguna','BTH010','0407',0,'🥚','#fffde7'),
           ('Potato','Vegetables','8901030011',20,None,13,60,'kg',10,today,soon,'Fresh Farm','BTH011','0701',0,'🥔','#fdf2e9'),
           ('Salt (Iodized)','Grocery','8901030012',18,20,12,90,'kg',15,mo,lng,'Tata Salt','BTH012','2501',0,'🧂','#f8f9fa'),
           ('Onion','Vegetables','8901030013',25,None,17,60,'kg',10,today,soon,'Fresh Farm','BTH013','0703',0,'🧅','#fef5e4'),
           ('Carrot','Vegetables','8901030014',40,None,28,30,'kg',5,today,soon,'Fresh Farm','BTH014','0706',0,'🥕','#fef9c3'),
           ('Banana','Fruits','8901030015',50,55,36,40,'dozen',5,today,soon,'Fresh Farm','BTH015','0803',0,'🍌','#fffde7'),
           ('Apple (Shimla)','Fruits','8901030016',160,180,120,25,'kg',5,today,soon,'Himachal Fresh','BTH016','0808',0,'🍎','#fdecea'),
           ('Curd (Dahi) 400g','Dairy','8901030017',35,38,26,25,'pack',5,mr,soon,'Amul','BTH017','0403',5,'🥛','#e8f4f8'),
           ('Paneer 200g','Dairy','8901030018',80,85,62,20,'pack',5,mr,soon,'Mother Dairy','BTH018','0406',5,'🧀','#fff9c4'),
           ('Butter 500g','Dairy','8901030019',260,280,196,15,'pack',3,mr,lng,'Amul','BTH019','0405',12,'🧈','#fffde7'),
           ('Chips (Salted)','Snacks','8901030020',20,20,14,60,'pack',10,mo,lng,"Lay's",'BTH020','2005',12,'🍟','#fef5e4'),
           ('Biscuits (Parle-G)','Snacks','8901030021',10,10,7,100,'pack',20,mo,lng,'Parle','BTH021','1905',18,'🍪','#fef9e7'),
           ('Turmeric Powder','Spices','8901030022',35,40,26,60,'pack',10,mo,lng,'MDH','BTH022','0910',5,'🌿','#fff9c4'),
           ('Red Chilli Powder','Spices','8901030023',40,45,30,55,'pack',10,mo,lng,'Everest','BTH023','0904',5,'🌶️','#fdecea'),
           ('Mineral Water 1L','Beverages','8901030024',20,20,12,100,'bottle',20,mr,lng,'Bisleri','BTH024','2201',0,'💧','#e8f4f8'),
           ('Cola 2L','Beverages','8901030025',95,100,68,50,'bottle',10,mo,lng,'Coca-Cola','BTH025','2202',28,'🥤','#e8f4f8'),
           ('Soap Bar 100g','Personal Care','8901030026',35,40,24,80,'piece',15,mo,lng,'Dettol','BTH026','3401',18,'🧼','#e8f4f8'),
           ('Shampoo 200ml','Personal Care','8901030027',120,135,88,30,'bottle',5,mo,lng,'Dove','BTH027','3305',18,'🧴','#ede7f6'),
           ('Ghee 500ml','Dairy','8901030028',310,340,236,10,'bottle',3,mo,lng,'Amul','BTH028','0405',12,'🫙','#fff9c4'),
           ('Frozen Peas 500g','Frozen','8901030029',65,70,48,20,'pack',5,mr,lng,'McCain','BTH029','0710',5,'🫛','#e8f5e9'),
           ('Coffee Powder 100g','Beverages','8901030030',180,200,136,25,'pack',5,mo,lng,'Nescafe','BTH030','0901',5,'☕','#fdf2e9'),]
    for p in prods:
        try: c.execute("INSERT OR IGNORE INTO products(name,category,barcode,price,mrp,cost_price,stock,unit,low_stock_alert,manufacture_date,expiry_date,brand,batch_no,hsn_code,gst_percent,image_emoji,image_color)VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",p)
        except: pass

    for cust in[('Rahul Sharma','+919876543210','rahul@email.com','Koramangala, Bangalore',150,2400.0,8),('Priya Nair','+919845678901','priya@email.com','Indiranagar, Bangalore',80,1200.0,5),('Suresh Kumar','+919743210987',None,'Jayanagar, Bangalore',40,650.0,3)]:
        try: c.execute("INSERT OR IGNORE INTO customers(name,phone,email,address,loyalty_points,total_spent,visit_count)VALUES(?,?,?,?,?,?,?)",cust)
        except: pass
    c.execute("INSERT OR IGNORE INTO suppliers(id,name,category,contact_person,phone,email)VALUES(1,'Fresh Farm Distributors','Vegetables & Fruits','Ramu Naidu','9900112233','ramu@freshfarm.in')")
    c.execute("INSERT OR IGNORE INTO suppliers(id,name,category,contact_person,phone)VALUES(2,'Amul Distribution','Dairy Products','Priya Singh','9811223344')")
    conn.commit(); conn.close()

def log_activity(action,details=''):
    try:
        conn=get_db(); ip=request.remote_addr if request else None
        conn.execute("INSERT INTO activity_log(user,action,details,ip_address)VALUES(?,?,?,?)",(session.get('user','system'),action,details,ip))
        conn.commit(); conn.close()
    except: pass

def login_required(f):
    @wraps(f)
    def d(*a,**k):
        if 'user' not in session: return redirect(url_for('login'))
        return f(*a,**k)
    return d

def role_required(*roles):
    def dec(f):
        @wraps(f)
        def d(*a,**k):
            if 'user' not in session: return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash('Permission denied.','danger'); return redirect(url_for('dashboard'))
            return f(*a,**k)
        return d
    return dec

@app.context_processor
def inject_globals():
    if 'user' not in session: return {}
    conn=get_db(); ts=date.today().isoformat(); ss=(date.today()+timedelta(30)).isoformat()
    low=conn.execute("SELECT COUNT(*) FROM products WHERE stock<=low_stock_alert").fetchone()[0]
    exp=conn.execute("SELECT COUNT(*) FROM products WHERE expiry_date IS NOT NULL AND expiry_date<?", (ts,)).fetchone()[0]
    conn.close()
    return {'unread_alerts':low+exp,'now':datetime.now(),'today_s':ts}

@app.route('/',methods=['GET','POST'])
def login():
    if 'user' in session: return redirect(url_for('dashboard'))
    if request.method=='POST':
        uname=request.form['username'].strip()
        pw=hashlib.sha256(request.form['password'].encode()).hexdigest()
        conn=get_db(); user=conn.execute("SELECT * FROM users WHERE username=? AND password=?",(uname,pw)).fetchone(); conn.close()
        if user:
            session.update({'user':user['username'],'role':user['role'],'full_name':user['full_name'] or user['username']})
            log_activity('LOGIN',f"User {uname} logged in")
            flash(f"Welcome back, {user['full_name'] or uname}!",'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.','danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    log_activity('LOGOUT'); session.clear(); flash('Logged out.','info'); return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn=get_db(); ts=date.today().isoformat(); ms=date.today().replace(day=1).isoformat(); ss=(date.today()+timedelta(30)).isoformat()
    stats={'total_products':conn.execute("SELECT COUNT(*) FROM products").fetchone()[0],
           'low_stock':conn.execute("SELECT COUNT(*) FROM products WHERE stock<=low_stock_alert").fetchone()[0],
           'expired':conn.execute("SELECT COUNT(*) FROM products WHERE expiry_date IS NOT NULL AND expiry_date<?", (ts,)).fetchone()[0],
           'expiring':conn.execute("SELECT COUNT(*) FROM products WHERE expiry_date BETWEEN ? AND ?", (ts,ss)).fetchone()[0],
           'total_bills':conn.execute("SELECT COUNT(*) FROM bills").fetchone()[0],
           'today_bills':conn.execute("SELECT COUNT(*) FROM bills WHERE DATE(created_at)=?", (ts,)).fetchone()[0],
           'today_sales':conn.execute("SELECT COALESCE(SUM(total),0) FROM bills WHERE DATE(created_at)=?", (ts,)).fetchone()[0],
           'month_sales':conn.execute("SELECT COALESCE(SUM(total),0) FROM bills WHERE DATE(created_at)>=?", (ms,)).fetchone()[0],
           'total_customers':conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]}
    recent_bills=conn.execute("SELECT * FROM bills ORDER BY id DESC LIMIT 8").fetchall()
    low_stock_items=conn.execute("SELECT * FROM products WHERE stock<=low_stock_alert ORDER BY stock ASC LIMIT 6").fetchall()
    expiring_items=conn.execute("SELECT * FROM products WHERE expiry_date IS NOT NULL AND expiry_date<=? ORDER BY expiry_date ASC LIMIT 6",(ss,)).fetchall()
    recent_activity=conn.execute("SELECT * FROM activity_log ORDER BY id DESC LIMIT 10").fetchall()
    top_products=conn.execute("SELECT bi.product_name,SUM(bi.quantity) as qty,SUM(bi.subtotal) as amt FROM bill_items bi JOIN bills b ON bi.bill_id=b.id WHERE DATE(b.created_at)>=? GROUP BY bi.product_name ORDER BY amt DESC LIMIT 5",((date.today()-timedelta(30)).isoformat(),)).fetchall()
    weekly_sales=[]
    for i in range(6,-1,-1):
        d=(date.today()-timedelta(i)).isoformat()
        t=conn.execute("SELECT COALESCE(SUM(total),0) FROM bills WHERE DATE(created_at)=?",(d,)).fetchone()[0]
        weekly_sales.append({'d':d,'t':float(t)})
    conn.close()
    return render_template('dashboard.html',stats=stats,recent_bills=recent_bills,low_stock_items=low_stock_items,expiring_items=expiring_items,recent_activity=recent_activity,top_products=[dict(r) for r in top_products],weekly_sales=weekly_sales,today_s=ts)

@app.route('/products')
@login_required
def products():
    search=request.args.get('search',''); category=request.args.get('category','')
    expiry_filter=request.args.get('expiry',''); stock_filter=request.args.get('stock','')
    ts=date.today().isoformat(); ss=(date.today()+timedelta(30)).isoformat()
    conn=get_db()
    q="SELECT p.*,s.name as supplier_name FROM products p LEFT JOIN suppliers s ON p.supplier_id=s.id WHERE 1=1"; params=[]
    if search: q+=" AND (p.name LIKE ? OR p.barcode LIKE ? OR p.brand LIKE ?)"; params.extend([f'%{search}%']*3)
    if category: q+=" AND p.category=?"; params.append(category)
    if expiry_filter=='expired': q+=" AND p.expiry_date IS NOT NULL AND p.expiry_date<?"; params.append(ts)
    elif expiry_filter=='expiring': q+=" AND p.expiry_date BETWEEN ? AND ?"; params.extend([ts,ss])
    if stock_filter=='low': q+=" AND p.stock<=p.low_stock_alert AND p.stock>0"
    elif stock_filter=='out': q+=" AND p.stock<=0"
    q+=" ORDER BY p.name"
    prods=conn.execute(q,params).fetchall(); categories=conn.execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall(); conn.close()
    return render_template('products.html',products=[{**dict(p),'expiry_status':expiry_status(p['expiry_date'])} for p in prods],categories=categories,search=search,selected_category=category,expiry_filter=expiry_filter,stock_filter=stock_filter)

@app.route('/products/add',methods=['GET','POST'])
@role_required('admin','manager')
def add_product():
    conn=get_db(); suppliers=conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
    if request.method=='POST':
        f=request.form
        try:
            sname=None
            if f.get('supplier_id'):
                row=conn.execute("SELECT name FROM suppliers WHERE id=?",(f['supplier_id'],)).fetchone()
                sname=row['name'] if row else None
            conn.execute("INSERT INTO products(name,category,barcode,price,mrp,cost_price,stock,unit,low_stock_alert,manufacture_date,expiry_date,brand,batch_no,hsn_code,gst_percent,image_emoji,image_color,supplier_id,supplier_name)VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(f['name'],f['category'],f.get('barcode') or None,float(f['price']),float(f['mrp']) if f.get('mrp') else None,float(f['cost_price']) if f.get('cost_price') else None,float(f['stock']),f['unit'],float(f['low_stock_alert']),f.get('manufacture_date') or None,f.get('expiry_date') or None,f.get('brand') or None,f.get('batch_no') or None,f.get('hsn_code') or None,float(f.get('gst_percent',0)),f.get('image_emoji','🛒'),f.get('image_color','#f0f4ff'),int(f['supplier_id']) if f.get('supplier_id') else None,sname))
            conn.commit(); log_activity('ADD_PRODUCT',f['name']); flash('Product added!','success')
        except sqlite3.IntegrityError: flash('Barcode already exists.','danger')
        finally: conn.close()
        return redirect(url_for('products'))
    conn.close(); return render_template('product_form.html',product=None,action='Add',suppliers=suppliers)

@app.route('/products/edit/<int:pid>',methods=['GET','POST'])
@role_required('admin','manager')
def edit_product(pid):
    conn=get_db(); product=conn.execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone(); suppliers=conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
    if request.method=='POST':
        f=request.form
        try:
            sname=None
            if f.get('supplier_id'):
                row=conn.execute("SELECT name FROM suppliers WHERE id=?",(f['supplier_id'],)).fetchone()
                sname=row['name'] if row else None
            conn.execute("UPDATE products SET name=?,category=?,barcode=?,price=?,mrp=?,cost_price=?,stock=?,unit=?,low_stock_alert=?,manufacture_date=?,expiry_date=?,brand=?,batch_no=?,hsn_code=?,gst_percent=?,image_emoji=?,image_color=?,supplier_id=?,supplier_name=? WHERE id=?",(f['name'],f['category'],f.get('barcode') or None,float(f['price']),float(f['mrp']) if f.get('mrp') else None,float(f['cost_price']) if f.get('cost_price') else None,float(f['stock']),f['unit'],float(f['low_stock_alert']),f.get('manufacture_date') or None,f.get('expiry_date') or None,f.get('brand') or None,f.get('batch_no') or None,f.get('hsn_code') or None,float(f.get('gst_percent',0)),f.get('image_emoji','🛒'),f.get('image_color','#f0f4ff'),int(f['supplier_id']) if f.get('supplier_id') else None,sname,pid))
            conn.commit(); log_activity('EDIT_PRODUCT',f['name']); flash('Product updated!','success')
        except sqlite3.IntegrityError: flash('Barcode already exists.','danger')
        finally: conn.close()
        return redirect(url_for('products'))
    conn.close(); return render_template('product_form.html',product=product,action='Edit',suppliers=suppliers)

@app.route('/products/delete/<int:pid>',methods=['POST'])
@role_required('admin','manager')
def delete_product(pid):
    conn=get_db(); p=conn.execute("SELECT name FROM products WHERE id=?",(pid,)).fetchone()
    conn.execute("DELETE FROM products WHERE id=?",(pid,)); conn.commit(); conn.close()
    log_activity('DELETE_PRODUCT',p['name'] if p else str(pid)); flash('Product deleted.','info')
    return redirect(url_for('products'))

@app.route('/products/restock/<int:pid>',methods=['POST'])
@role_required('admin','manager')
def restock_product(pid):
    qty=float(request.form.get('qty',0)); conn=get_db()
    conn.execute("UPDATE products SET stock=stock+? WHERE id=?",(qty,pid)); conn.commit(); conn.close()
    log_activity('RESTOCK',f"Product {pid} +{qty}"); flash(f'Stock updated +{qty}.','success')
    return redirect(request.referrer or url_for('products'))

@app.route('/billing')
@login_required
def billing():
    conn=get_db(); prods=conn.execute("SELECT * FROM products WHERE stock>0 ORDER BY category,name").fetchall(); conn.close()
    return render_template('billing.html',products=prods,now=datetime.now(),timedelta=timedelta)

@app.route('/billing/create',methods=['POST'])
@login_required
def create_bill():
    data=request.get_json()
    if not data: return jsonify({'error':'No data'}),400
    items=data.get('items',[])
    if not items: return jsonify({'error':'Cart is empty'}),400
    cname=data.get('customer_name','Walk-in Customer') or 'Walk-in Customer'
    cid=data.get('customer_id'); cmobile=data.get('customer_mobile','')
    dtype=data.get('discount_type','flat'); dval=float(data.get('discount_value',0))
    pmethod=data.get('payment_method','cash'); lused=int(data.get('loyalty_points_used',0))
    notes=data.get('notes','')
    conn=get_db()
    try:
        bno=f"BILL{datetime.now().strftime('%Y%m%d%H%M%S')}"; cat=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        sub=sum(i['subtotal'] for i in items)
        damt=round(sub*dval/100,2) if dtype=='pct' else min(dval,sub)
        gst=sum(i.get('gst_amount',0) for i in items)
        ldisc=round(lused*0.10,2); total=round(max(0,sub-damt+gst-ldisc),2); pts=int(total//100)
        conn.execute("INSERT INTO bills(bill_number,customer_id,customer_name,customer_mobile,subtotal,discount_type,discount_value,discount_amount,gst_amount,loyalty_points_used,loyalty_points_earned,total,payment_method,notes,created_at,created_by)VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(bno,cid,cname,cmobile,sub,dtype,dval,damt,gst,lused,pts,total,pmethod,notes,cat,session['user']))
        bid=conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        for item in items:
            p=conn.execute("SELECT stock FROM products WHERE id=?",(item['product_id'],)).fetchone()
            if not p or p['stock']<item['quantity']: conn.rollback(); return jsonify({'error':f"Insufficient stock: {item['product_name']}"}),400
            conn.execute("INSERT INTO bill_items(bill_id,product_id,product_name,quantity,price,gst_percent,gst_amount,subtotal)VALUES(?,?,?,?,?,?,?,?)",(bid,item['product_id'],item['product_name'],item['quantity'],item['price'],item.get('gst_percent',0),item.get('gst_amount',0),item['subtotal']))
            conn.execute("UPDATE products SET stock=stock-? WHERE id=?",(item['quantity'],item['product_id']))
        if cid: conn.execute("UPDATE customers SET loyalty_points=loyalty_points+?-?,total_spent=total_spent+?,visit_count=visit_count+1 WHERE id=?",(pts,lused,total,cid))
        conn.commit(); log_activity('CREATE_BILL',f"{bno} · ₹{total} · {cname}")
        return jsonify({'bill_id':bid,'bill_number':bno})
    except Exception as e: conn.rollback(); return jsonify({'error':str(e)}),500
    finally: conn.close()

@app.route('/billing/invoice/<int:bid>')
@login_required
def invoice(bid):
    conn=get_db(); bill=conn.execute("SELECT * FROM bills WHERE id=?",(bid,)).fetchone(); items=conn.execute("SELECT * FROM bill_items WHERE bill_id=?",(bid,)).fetchall(); conn.close()
    if not bill: flash('Invoice not found.','danger'); return redirect(url_for('billing'))
    return render_template('invoice.html',bill=bill,items=items)

@app.route('/billing/share/<int:bid>',methods=['POST'])
@login_required
def share_bill(bid):
    import re; data=request.get_json() or {}; mobile=re.sub(r'[^\d+]','',data.get('mobile',''))
    if mobile and not re.match(r'^\+?\d{10,13}$',mobile): return jsonify({'error':'Invalid mobile'}),400
    conn=get_db(); conn.execute("UPDATE bills SET customer_mobile=? WHERE id=?",(mobile or None,bid)); conn.commit(); conn.close()
    return jsonify({'ok':True,'invoice_url':request.host_url.rstrip('/')+url_for('invoice',bid=bid)})

@app.route('/customers')
@login_required
def customers():
    conn=get_db(); custs=conn.execute("SELECT * FROM customers ORDER BY total_spent DESC").fetchall(); conn.close()
    return render_template('customers.html',customers=custs)

@app.route('/customers/add',methods=['GET','POST'])
@login_required
def add_customer():
    if request.method=='POST':
        f=request.form; conn=get_db()
        try:
            phone=('+91'+f['phone'].strip()) if f.get('phone') else None
            conn.execute("INSERT INTO customers(name,phone,email,address)VALUES(?,?,?,?)",(f['name'],phone,f.get('email') or None,f.get('address') or None))
            conn.commit(); flash('Customer added!','success')
        except sqlite3.IntegrityError: flash('Phone already registered.','danger')
        finally: conn.close()
        return redirect(url_for('customers'))
    return render_template('customer_form.html')

@app.route('/customers/<int:cid>')
@login_required
def customer_detail(cid):
    conn=get_db(); cust=conn.execute("SELECT * FROM customers WHERE id=?",(cid,)).fetchone(); bills=conn.execute("SELECT * FROM bills WHERE customer_id=? ORDER BY id DESC",(cid,)).fetchall(); conn.close()
    if not cust: flash('Customer not found.','danger'); return redirect(url_for('customers'))
    return render_template('customer_detail.html',customer=cust,bills=bills)

@app.route('/suppliers')
@role_required('admin','manager')
def suppliers():
    conn=get_db(); sups=conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall(); conn.close()
    return render_template('suppliers.html',suppliers=sups)

@app.route('/suppliers/add',methods=['GET','POST'])
@role_required('admin','manager')
def add_supplier():
    if request.method=='POST':
        f=request.form; conn=get_db()
        conn.execute("INSERT INTO suppliers(name,category,contact_person,phone,email,address,gstin)VALUES(?,?,?,?,?,?,?)",(f['name'],f.get('category'),f.get('contact_person'),f.get('phone'),f.get('email'),f.get('address'),f.get('gstin')))
        conn.commit(); conn.close(); log_activity('ADD_SUPPLIER',f['name']); flash('Supplier added!','success')
        return redirect(url_for('suppliers'))
    return render_template('supplier_form.html',supplier=None,action='Add')

@app.route('/suppliers/edit/<int:sid>',methods=['GET','POST'])
@role_required('admin','manager')
def edit_supplier(sid):
    conn=get_db(); sup=conn.execute("SELECT * FROM suppliers WHERE id=?",(sid,)).fetchone()
    if request.method=='POST':
        f=request.form
        conn.execute("UPDATE suppliers SET name=?,category=?,contact_person=?,phone=?,email=?,address=?,gstin=? WHERE id=?",(f['name'],f.get('category'),f.get('contact_person'),f.get('phone'),f.get('email'),f.get('address'),f.get('gstin'),sid))
        conn.commit(); conn.close(); flash('Supplier updated!','success'); return redirect(url_for('suppliers'))
    conn.close(); return render_template('supplier_form.html',supplier=sup,action='Edit')

@app.route('/suppliers/delete/<int:sid>',methods=['POST'])
@role_required('admin')
def delete_supplier(sid):
    conn=get_db(); conn.execute("DELETE FROM suppliers WHERE id=?",(sid,)); conn.commit(); conn.close(); flash('Supplier deleted.','info'); return redirect(url_for('suppliers'))

@app.route('/purchase-orders')
@role_required('admin','manager')
def purchase_orders():
    conn=get_db(); orders=conn.execute("SELECT po.*,COUNT(poi.id) as item_count FROM purchase_orders po LEFT JOIN purchase_order_items poi ON po.id=poi.po_id GROUP BY po.id ORDER BY po.id DESC").fetchall(); conn.close()
    return render_template('purchase_orders.html',orders=orders)

@app.route('/purchase-orders/create',methods=['GET','POST'])
@role_required('admin','manager')
def create_po():
    conn=get_db(); suppliers=conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall(); prods=conn.execute("SELECT * FROM products ORDER BY name").fetchall()
    if request.method=='POST':
        f=request.form; pono=f"PO{datetime.now().strftime('%Y%m%d%H%M%S')}"
        sid=int(f['supplier_id']) if f.get('supplier_id') else None
        sname=conn.execute("SELECT name FROM suppliers WHERE id=?",(sid,)).fetchone()['name'] if sid else None
        pids=request.form.getlist('product_id[]'); qtys=request.form.getlist('quantity[]'); costs=request.form.getlist('unit_cost[]')
        total=sum(float(q)*float(c) for q,c in zip(qtys,costs) if q and c)
        conn.execute("INSERT INTO purchase_orders(po_number,supplier_id,supplier_name,total_value,expected_date,notes,created_by)VALUES(?,?,?,?,?,?,?)",(pono,sid,sname,total,f.get('expected_date') or None,f.get('notes'),session['user']))
        poid=conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        for pid,qty,cost in zip(pids,qtys,costs):
            if pid and qty:
                pn=conn.execute("SELECT name FROM products WHERE id=?",(pid,)).fetchone(); pn=pn['name'] if pn else ''
                conn.execute("INSERT INTO purchase_order_items(po_id,product_id,product_name,quantity,unit_cost,total_cost)VALUES(?,?,?,?,?,?)",(poid,int(pid),pn,float(qty),float(cost or 0),float(qty)*float(cost or 0)))
        conn.commit(); conn.close(); log_activity('CREATE_PO',pono); flash('Purchase Order created!','success')
        return redirect(url_for('purchase_orders'))
    conn.close(); return render_template('create_po.html',suppliers=[dict(s) for s in suppliers],products=[dict(p) for p in prods])

@app.route('/purchase-orders/<int:poid>')
@role_required('admin','manager')
def view_po(poid):
    conn=get_db(); po=conn.execute("SELECT * FROM purchase_orders WHERE id=?",(poid,)).fetchone(); items=conn.execute("SELECT * FROM purchase_order_items WHERE po_id=?",(poid,)).fetchall(); conn.close()
    return render_template('view_po.html',po=po,items=items)

@app.route('/purchase-orders/<int:poid>/receive',methods=['POST'])
@role_required('admin','manager')
def receive_po(poid):
    conn=get_db(); items=conn.execute("SELECT * FROM purchase_order_items WHERE po_id=?",(poid,)).fetchall()
    for item in items: conn.execute("UPDATE products SET stock=stock+?,cost_price=? WHERE id=?",(item['quantity'],item['unit_cost'],item['product_id']))
    conn.execute("UPDATE purchase_orders SET status='received',received_at=? WHERE id=?",(datetime.now().strftime('%Y-%m-%d %H:%M:%S'),poid))
    conn.commit(); conn.close(); log_activity('RECEIVE_PO',f"PO {poid}"); flash('PO received. Stock updated!','success')
    return redirect(url_for('purchase_orders'))

@app.route('/returns')
@login_required
def returns():
    conn=get_db(); rets=conn.execute("SELECT * FROM returns ORDER BY id DESC").fetchall(); conn.close()
    return render_template('returns.html',returns=rets)

@app.route('/returns/create',methods=['GET','POST'])
@login_required
def create_return():
    if request.method=='POST':
        f=request.form; rno=f"RET{datetime.now().strftime('%Y%m%d%H%M%S')}"; conn=get_db()
        bid=None; bnum=f.get('bill_number','')
        if bnum:
            b=conn.execute("SELECT id FROM bills WHERE bill_number=?",(bnum,)).fetchone()
            if b: bid=b['id']
        pname=f.get('product_name_manual') or f.get('product_name','')
        conn.execute("INSERT INTO returns(return_number,bill_id,bill_number,product_name,quantity,refund_amount,refund_method,reason,notes,status,customer_name,created_by)VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(rno,bid,bnum,pname,float(f['quantity']),float(f['refund_amount']),f.get('refund_method','cash'),f.get('reason'),f.get('notes'),'approved',f.get('customer_name'),session['user']))
        p=conn.execute("SELECT id FROM products WHERE name LIKE ?",(f'%{pname}%',)).fetchone()
        if p: conn.execute("UPDATE products SET stock=stock+? WHERE id=?",(float(f['quantity']),p['id']))
        conn.commit(); conn.close(); log_activity('RETURN',f"{rno} · {pname} · ₹{f['refund_amount']}"); flash(f'Return {rno} processed!','success')
        return redirect(url_for('returns'))
    return render_template('create_return.html')

@app.route('/alerts')
@login_required
def alerts():
    conn=get_db(); ts=date.today().isoformat(); ss=(date.today()+timedelta(30)).isoformat()
    ep=conn.execute("SELECT * FROM products WHERE expiry_date IS NOT NULL AND expiry_date<? ORDER BY expiry_date",(ts,)).fetchall()
    exps=conn.execute("SELECT * FROM products WHERE expiry_date BETWEEN ? AND ? ORDER BY expiry_date",(ts,ss)).fetchall()
    ls=conn.execute("SELECT p.*,s.name as supplier_name FROM products p LEFT JOIN suppliers s ON p.supplier_id=s.id WHERE p.stock<=p.low_stock_alert AND p.stock>0 ORDER BY p.stock").fetchall()
    oos=conn.execute("SELECT * FROM products WHERE stock<=0 ORDER BY name").fetchall(); conn.close()
    return render_template('alerts.html',expired_products=ep,expiring_products=exps,low_stock_products=ls,out_of_stock=oos,now=datetime.now())

@app.route('/reports')
@login_required
def reports():
    fd=request.args.get('from_date',date.today().replace(day=1).isoformat()); td=request.args.get('to_date',date.today().isoformat())
    conn=get_db(); bills=conn.execute("SELECT * FROM bills WHERE DATE(created_at) BETWEEN ? AND ? ORDER BY created_at DESC",(fd,td)).fetchall()
    tr=sum(b['total'] for b in bills); tb=len(bills); tdisc=sum(b['discount_amount'] or 0 for b in bills); tgst=sum(b['gst_amount'] or 0 for b in bills); avg=tr/tb if tb else 0
    tp=conn.execute("SELECT bi.product_name,SUM(bi.quantity) as qty,SUM(bi.subtotal) as amt FROM bill_items bi JOIN bills b ON bi.bill_id=b.id WHERE DATE(b.created_at) BETWEEN ? AND ? GROUP BY bi.product_name ORDER BY amt DESC LIMIT 10",(fd,td)).fetchall()
    ds=conn.execute("SELECT DATE(created_at) as d,SUM(total) as t,COUNT(*) as n FROM bills WHERE DATE(created_at) BETWEEN ? AND ? GROUP BY DATE(created_at) ORDER BY d",(fd,td)).fetchall()
    pb=conn.execute("SELECT payment_method,SUM(total) as amt,COUNT(*) as n FROM bills WHERE DATE(created_at) BETWEEN ? AND ? GROUP BY payment_method",(fd,td)).fetchall()
    cs=conn.execute("SELECT p.category,SUM(bi.subtotal) as amt FROM bill_items bi JOIN bills b ON bi.bill_id=b.id JOIN products p ON bi.product_id=p.id WHERE DATE(b.created_at) BETWEEN ? AND ? GROUP BY p.category ORDER BY amt DESC",(fd,td)).fetchall()
    conn.close()
    return render_template('reports.html',bills=bills,total_revenue=tr,total_bills=tb,total_discount=tdisc,total_gst=tgst,avg_bill=avg,top_products=[dict(r) for r in tp],daily_sales=[dict(r) for r in ds],payment_breakdown=[dict(r) for r in pb],category_sales=[dict(r) for r in cs],from_date=fd,to_date=td)

@app.route('/reports/export-csv')
@login_required
def export_csv():
    fd=request.args.get('from_date',date.today().replace(day=1).isoformat()); td=request.args.get('to_date',date.today().isoformat())
    conn=get_db(); bills=conn.execute("SELECT * FROM bills WHERE DATE(created_at) BETWEEN ? AND ? ORDER BY created_at",(fd,td)).fetchall(); conn.close()
    out=io.StringIO(); w=csv.writer(out)
    w.writerow(['Bill Number','Customer','Mobile','Payment','Subtotal','Discount','GST','Total','Date','Cashier'])
    for b in bills: w.writerow([b['bill_number'],b['customer_name'],b['customer_mobile'] or '',b['payment_method'],b['subtotal'],b['discount_amount'],b['gst_amount'],b['total'],b['created_at'],b['created_by']])
    resp=make_response(out.getvalue()); resp.headers['Content-Type']='text/csv'; resp.headers['Content-Disposition']=f'attachment; filename=bills_{fd}_{td}.csv'
    return resp

@app.route('/users')
@role_required('admin')
def users():
    conn=get_db(); all_users=conn.execute("SELECT * FROM users ORDER BY role,username").fetchall(); al=conn.execute("SELECT * FROM activity_log ORDER BY id DESC LIMIT 50").fetchall(); conn.close()
    return render_template('users.html',users=all_users,activity_log=al)

@app.route('/users/add',methods=['GET','POST'])
@role_required('admin')
def add_user():
    if request.method=='POST':
        f=request.form; pw=hashlib.sha256(f['password'].encode()).hexdigest(); conn=get_db()
        try:
            conn.execute("INSERT INTO users(username,password,role,full_name,email,phone)VALUES(?,?,?,?,?,?)",(f['username'],pw,f['role'],f.get('full_name') or None,f.get('email') or None,f.get('phone') or None))
            conn.commit(); log_activity('ADD_USER',f['username']); flash('User created!','success')
        except sqlite3.IntegrityError: flash('Username exists.','danger')
        finally: conn.close()
        return redirect(url_for('users'))
    return render_template('user_form.html',user=None)

@app.route('/users/edit/<int:uid>',methods=['GET','POST'])
@role_required('admin')
def edit_user(uid):
    conn=get_db(); user=conn.execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone()
    if request.method=='POST':
        f=request.form
        if f.get('password'): pw=hashlib.sha256(f['password'].encode()).hexdigest(); conn.execute("UPDATE users SET full_name=?,role=?,email=?,phone=?,password=? WHERE id=?",(f.get('full_name'),f['role'],f.get('email'),f.get('phone'),pw,uid))
        else: conn.execute("UPDATE users SET full_name=?,role=?,email=?,phone=? WHERE id=?",(f.get('full_name'),f['role'],f.get('email'),f.get('phone'),uid))
        conn.commit(); conn.close(); flash('User updated!','success'); return redirect(url_for('users'))
    conn.close(); return render_template('user_form.html',user=user)

@app.route('/users/delete/<int:uid>',methods=['POST'])
@role_required('admin')
def delete_user(uid):
    if uid==1: flash('Cannot delete primary admin.','danger'); return redirect(url_for('users'))
    conn=get_db(); conn.execute("DELETE FROM users WHERE id=?",(uid,)); conn.commit(); conn.close(); flash('User deleted.','info'); return redirect(url_for('users'))

def _pj(p):
    return {'id':p['id'],'name':p['name'],'category':p['category'],'barcode':p['barcode'],'price':p['price'],'mrp':p['mrp'],'stock':p['stock'],'unit':p['unit'],'manufacture_date':p['manufacture_date'],'expiry_date':p['expiry_date'],'brand':p['brand'],'gst_percent':p['gst_percent'],'image_emoji':p['image_emoji'],'image_color':p['image_color'],'expiry_status':expiry_status(p['expiry_date'])}

@app.route('/api/barcode/<barcode>')
@login_required
def get_product_by_barcode(barcode):
    conn=get_db(); p=conn.execute("SELECT * FROM products WHERE barcode=?",(barcode,)).fetchone(); conn.close()
    return jsonify(_pj(p)) if p else (jsonify({'error':'Not found'}),404)

@app.route('/api/products/search')
@login_required
def search_products_api():
    q=request.args.get('q','').strip(); conn=get_db()
    rows=conn.execute("SELECT * FROM products WHERE (name LIKE ? OR barcode LIKE ? OR brand LIKE ?) AND stock>0 LIMIT 10",(f'%{q}%',)*3).fetchall(); conn.close()
    return jsonify([_pj(r) for r in rows])

@app.route('/api/customer/lookup')
@login_required
def customer_lookup():
    phone=request.args.get('phone','').strip(); conn=get_db()
    c=conn.execute("SELECT * FROM customers WHERE phone=?",(phone,)).fetchone(); conn.close()
    if not c: return jsonify({'error':'Not found'}),404
    return jsonify({'id':c['id'],'name':c['name'],'phone':c['phone'],'loyalty_points':c['loyalty_points'],'total_spent':c['total_spent'],'visit_count':c['visit_count']})

@app.route('/api/bill/lookup')
@login_required
def bill_lookup():
    number=request.args.get('number',''); conn=get_db()
    b=conn.execute("SELECT * FROM bills WHERE bill_number=?",(number,)).fetchone()
    if not b: conn.close(); return jsonify({'error':'Not found'}),404
    items=conn.execute("SELECT * FROM bill_items WHERE bill_id=?",(b['id'],)).fetchall(); conn.close()
    return jsonify({'customer_name':b['customer_name'],'total':b['total'],'items':[{'product_name':i['product_name'],'quantity':i['quantity'],'price':i['price']} for i in items]})

if __name__=='__main__':
    init_db(); app.run(debug=True,host='0.0.0.0',port=5000)
