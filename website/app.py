import os
from functools import wraps
from decimal import Decimal
from flask import Flask, render_template, request, redirect, url_for, session, flash
from dotenv import load_dotenv
import pymysql
from pymysql.cursors import DictCursor
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "replace-this-demo-key")

def connect():
    return pymysql.connect(host=os.getenv("DB_HOST","localhost"),
        user=os.getenv("DB_USER","root"), password=os.getenv("DB_PASSWORD",""),
        database=os.getenv("DB_NAME","glowup_portfolio_v2"), charset="utf8mb4",
        cursorclass=DictCursor, autocommit=False)

def rows(sql, args=(), one=False):
    c=connect()
    try:
        with c.cursor() as cur:
            cur.execute(sql,args)
            return cur.fetchone() if one else cur.fetchall()
    finally: c.close()

def change(sql,args=()):
    c=connect()
    try:
        with c.cursor() as cur:
            cur.execute(sql,args); c.commit(); return cur.lastrowid
    except: c.rollback(); raise
    finally: c.close()


def customer(fn):
    @wraps(fn)
    def inner(*a, **k):
        if not session.get("uid"):
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))

        if session.get("role") != "customer":
            flash("Customer access only.", "warning")
            return redirect(url_for("home"))

        return fn(*a, **k)
    return inner


def admin(fn):
    @wraps(fn)
    def inner(*a,**k):
        if session.get("role")!="admin": flash("Admin access only.","danger"); return redirect(url_for("home"))
        return fn(*a,**k)
    return inner

@app.context_processor
def common():
    return {"cart_count":sum(int(x) for x in session.get("cart",{}).values())}


@app.route("/")
def home():
    q = request.args.get("q", "").strip()

    if q:
        search_term = f"%{q}%"

        products = rows("""
            SELECT p.*, c.name AS category
            FROM products p
            JOIN categories c ON c.id = p.category_id
            WHERE p.active = 1
              AND (
                  p.name LIKE %s
                  OR c.name LIKE %s
                  OR p.description LIKE %s
              )
            ORDER BY p.id DESC
        """, (search_term, search_term, search_term))

    else:
        products = rows("""
            SELECT p.*, c.name AS category
            FROM products p
            JOIN categories c ON c.id = p.category_id
            WHERE p.active = 1
            ORDER BY p.id DESC
        """)

    return render_template(
        "home.html",
        products=products,
        q=q
    )


@app.route("/product/<int:pid>")
def product(pid):
    p=rows("SELECT p.*,c.name category FROM products p JOIN categories c ON c.id=p.category_id WHERE p.id=%s AND p.active=1",(pid,),True)
    if not p: flash("Product not found.","danger"); return redirect(url_for("home"))
    variants=rows("""SELECT v.*, COALESCE(SUM(CASE WHEN b.expiry_date>=CURDATE() THEN b.quantity ELSE 0 END),0) available
                     FROM product_variants v LEFT JOIN inventory_batches b ON b.variant_id=v.id
                     WHERE v.product_id=%s AND v.active=1 GROUP BY v.id ORDER BY v.id""",(pid,))
    return render_template("product.html",p=p,variants=variants)

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form.get("name","").strip(); email=request.form.get("email","").strip().lower(); pw=request.form.get("password","")
        if not name or len(pw)<6: flash("Enter your name and a password of at least 6 characters.","danger")
        elif rows("SELECT id FROM users WHERE email=%s",(email,),True): flash("Email already registered.","danger")
        else:
            change("INSERT INTO users(name,email,password_hash,role) VALUES(%s,%s,%s,'customer')",(name,email,generate_password_hash(pw)))
            flash("Account created. Please log in.","success"); return redirect(url_for("login"))
    return render_template("auth.html",mode="register")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=rows("SELECT * FROM users WHERE email=%s",(request.form.get("email","").lower(),),True)
        if u and check_password_hash(u["password_hash"],request.form.get("password","")):
            session.clear(); session.update(uid=u["id"],name=u["name"],role=u["role"],cart={})
            return redirect(url_for("dashboard") if u["role"]=="admin" else url_for("home"))
        flash("Invalid email or password.","danger")
    return render_template("auth.html",mode="login")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))


@app.route("/account", methods=["GET", "POST"])
@customer
def account():
    user = rows(
        "SELECT id, name, email, phone, address FROM users WHERE id=%s",
        (session["uid"],),
        True
    )

    if not user:
        session.clear()
        flash("Please log in again.", "warning")
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not name or not email:
            flash("Name and email are required.", "danger")
        else:
            existing = rows(
                "SELECT id FROM users WHERE email=%s AND id!=%s",
                (email, session["uid"]),
                True
            )

            if existing:
                flash("This email is already registered.", "danger")
            else:
                change("""
                    UPDATE users
                    SET name=%s, email=%s, phone=%s, address=%s
                    WHERE id=%s
                """, (name, email, phone, address, session["uid"]))

                session["name"] = name
                flash("Account updated successfully.", "success")
                return redirect(url_for("account"))

        user = {
            "name": name,
            "email": email,
            "phone": phone,
            "address": address
        }

    return render_template("account.html", user=user)

@app.route("/cart")
def cart():
    items=[]; total=Decimal("0")
    for vid,qty in session.get("cart",{}).items():
        v=rows("""SELECT v.*,p.name product_name FROM product_variants v JOIN products p ON p.id=v.product_id
                  WHERE v.id=%s AND v.active=1""",(int(vid),),True)
        if v:
            v["qty"]=int(qty); v["line"]=Decimal(str(v["price"]))*int(qty); total+=v["line"]; items.append(v)
    return render_template("cart.html",items=items,total=total)

@app.route("/cart/add",methods=["POST"])
def add_cart():
    vid=int(request.form["variant_id"]); qty=max(1,int(request.form.get("qty",1)))
    v=rows("""SELECT v.id,COALESCE(SUM(CASE WHEN b.expiry_date>=CURDATE() THEN b.quantity ELSE 0 END),0) stock
              FROM product_variants v LEFT JOIN inventory_batches b ON b.variant_id=v.id
              WHERE v.id=%s AND v.active=1 GROUP BY v.id""",(vid,),True)
    if not v or v["stock"] < session.get("cart",{}).get(str(vid),0)+qty: flash("Not enough unexpired stock.","warning")
    else:
        c=session.get("cart",{}); c[str(vid)]=c.get(str(vid),0)+qty; session["cart"]=c; flash("Added to cart.","success")
    return redirect(request.referrer or url_for("home"))

@app.route("/cart/update",methods=["POST"])
def cart_update():
    c=session.get("cart",{})
    for k in list(c):
        q=max(0,int(request.form.get(k,0)))
        if q==0: c.pop(k,None)
        else: c[k]=q
    session["cart"]=c; return redirect(url_for("cart"))

@app.route("/checkout",methods=["GET","POST"])
@customer
def checkout():
    cartdata=[]; total=Decimal("0")
    for vid,qty in session.get("cart",{}).items():
        v=rows("""SELECT v.*,p.name product_name,COALESCE(SUM(CASE WHEN b.expiry_date>=CURDATE() THEN b.quantity ELSE 0 END),0) stock
                  FROM product_variants v JOIN products p ON p.id=v.product_id LEFT JOIN inventory_batches b ON b.variant_id=v.id
                  WHERE v.id=%s GROUP BY v.id""",(int(vid),),True)
        if v:
            v["qty"]=int(qty); total+=Decimal(str(v["price"]))*int(qty); cartdata.append(v)
    if not cartdata: flash("Your cart is empty.","warning"); return redirect(url_for("home"))
    if request.method=="POST":

        address = request.form.get("address", "").strip()
        code = request.form.get("promo", "").strip().upper()
        payment_method = request.form.get("payment_method", "COD")

        if payment_method not in ("COD", "Simulated online"):
            flash("Invalid payment method.", "danger")
            return redirect(url_for("checkout"))

        if len(address) < 8:
            flash("Enter a delivery address.", "danger")
        else:
            conn = connect()

            try:
                with conn.cursor() as cur:
                    conn.begin()
                    discount=Decimal("0"); promo_id=None
                    if code:
                        cur.execute("""SELECT * FROM promo_codes WHERE code=%s AND active=1 AND start_date<=CURDATE()
                                       AND end_date>=CURDATE() FOR UPDATE""",(code,))
                        promo=cur.fetchone()
                        if not promo or (promo["usage_limit"] is not None and promo["used_count"]>=promo["usage_limit"]):
                            raise ValueError("Promo code is invalid or expired.")
                        discount=(total*Decimal(str(promo["discount_percent"]))/100).quantize(Decimal("0.01"))
                        promo_id=promo["id"]
                    for item in cartdata:
                        cur.execute("""SELECT id,quantity FROM inventory_batches WHERE variant_id=%s AND expiry_date>=CURDATE()
                                       AND quantity>0 ORDER BY expiry_date,id FOR UPDATE""",(item["id"],))
                        batches=cur.fetchall(); remaining=item["qty"]
                        if sum(b["quantity"] for b in batches)<remaining: raise ValueError("Insufficient unexpired stock for "+item["product_name"])
                    grand=max(Decimal("0"),total-discount)
                    cur.execute("""INSERT INTO orders(user_id,total,discount,address,status,payment_method)
                                   VALUES(%s,%s,%s,%s,'Demo order placed',%s)""",
                                (session["uid"],grand,discount,address,payment_method))
                    oid=cur.lastrowid
                    for item in cartdata:
                        cur.execute("INSERT INTO order_items(order_id,variant_id,quantity,unit_price) VALUES(%s,%s,%s,%s)",
                                    (oid,item["id"],item["qty"],item["price"]))
                        cur.execute("""SELECT id,quantity FROM inventory_batches WHERE variant_id=%s AND expiry_date>=CURDATE()
                                       AND quantity>0 ORDER BY expiry_date,id FOR UPDATE""",(item["id"],))
                        remaining=item["qty"]
                        for b in cur.fetchall():
                            take=min(remaining,b["quantity"])
                            if take:
                                cur.execute("UPDATE inventory_batches SET quantity=quantity-%s WHERE id=%s",(take,b["id"]))
                                cur.execute("""INSERT INTO stock_movements(batch_id,movement_type,quantity,reference)
                                               VALUES(%s,'SALE',%s,%s)""",(b["id"],-take,f"Order #{oid}"))
                                remaining-=take
                            if remaining==0: break
                    if promo_id: cur.execute("UPDATE promo_codes SET used_count=used_count+1 WHERE id=%s",(promo_id,))
                    conn.commit(); session["cart"]={}; flash(f"Demo order #{oid} created. No real payment was taken.","success")
                    return redirect(url_for("my_orders"))
            except Exception as e:
                conn.rollback(); flash(str(e),"danger")
            finally: conn.close()
    return render_template("checkout.html",items=cartdata,total=total)

@app.route("/orders")
@customer
def my_orders():
    data=rows("SELECT * FROM orders WHERE user_id=%s ORDER BY created_at DESC",(session["uid"],))
    return render_template("orders.html",orders=data)


@app.route("/admin")
@admin
def dashboard():
    stats = {
        "products": rows(
            "SELECT COUNT(*) n FROM products WHERE active=1",
            one=True
        )["n"],

        "orders": rows(
            "SELECT COUNT(*) n FROM orders",
            one=True
        )["n"],

        "sales": rows(
            "SELECT COALESCE(SUM(total),0) n FROM orders WHERE status<>'Cancelled'",
            one=True
        )["n"],

        "low": rows("""
            SELECT COUNT(*) n
            FROM product_variants v
            LEFT JOIN inventory_batches b ON b.variant_id=v.id
            WHERE v.active=1
            GROUP BY v.id
            HAVING COALESCE(
                SUM(CASE WHEN b.expiry_date>=CURDATE()
                THEN b.quantity ELSE 0 END),0
            )<=5
        """)
    }

    products = rows("""
    SELECT
        p.id,
        p.name,
        p.category_id,
        p.description,
        p.image_url,
        p.active,
        c.name AS category
    FROM products p
    JOIN categories c ON c.id=p.category_id
    ORDER BY p.id DESC
""")

    variants = rows("""
        SELECT v.*,p.name product_name,
        COALESCE(SUM(
            CASE WHEN b.expiry_date>=CURDATE()
            THEN b.quantity ELSE 0 END
        ),0) stock
        FROM product_variants v
        JOIN products p ON p.id=v.product_id
        LEFT JOIN inventory_batches b ON b.variant_id=v.id
        GROUP BY v.id
        ORDER BY p.name
    """)
    low_stock = rows("""
    SELECT
        p.name AS product_name,
        v.variant_name,
        v.sku,
        COALESCE(
            SUM(
                CASE
                    WHEN b.expiry_date >= CURDATE()
                    THEN b.quantity
                    ELSE 0
                END
            ), 0
        ) AS stock
    FROM product_variants v
    JOIN products p ON p.id = v.product_id
    LEFT JOIN inventory_batches b ON b.variant_id = v.id
    WHERE v.active = 1 AND p.active = 1
    GROUP BY v.id, p.name, v.variant_name, v.sku
    HAVING stock <= 5
    ORDER BY stock ASC
""")

    # Customer orders
    orders = rows("""
        SELECT o.*,u.name customer
        FROM orders o
        JOIN users u ON u.id=o.user_id
        ORDER BY o.created_at DESC
        LIMIT 30
    """)

    # Supplier orders
    supplier_orders = rows("""
        SELECT
            so.id,
            so.status,
            so.created_at,
            so.received_at,
            s.name AS supplier_name,
            COALESCE(SUM(soi.quantity * soi.unit_cost), 0) AS total,
            GROUP_CONCAT(
                CONCAT(
                    p.name, ' - ', v.variant_name,
                    ' (Qty: ', soi.quantity, ')'
                )
                SEPARATOR ', '
            ) AS items
        FROM supplier_orders so
        JOIN suppliers s ON s.id = so.supplier_id
        LEFT JOIN supplier_order_items soi
            ON soi.supplier_order_id = so.id
        LEFT JOIN product_variants v
            ON v.id = soi.variant_id
        LEFT JOIN products p
            ON p.id = v.product_id
        GROUP BY so.id, so.status, so.created_at,
                 so.received_at, s.name
        ORDER BY so.id DESC
    """)

    suppliers = rows("SELECT * FROM suppliers ORDER BY name")
    promos = rows("SELECT * FROM promo_codes ORDER BY id DESC")

    return render_template(
    "admin.html",
    stats=stats,
    products=products,
    variants=variants,
    low_stock=low_stock,
    orders=orders,
    suppliers=suppliers,
    supplier_orders=supplier_orders,
    promos=promos,
    today=__import__('datetime').date.today().isoformat()
)


@app.route("/admin/product",methods=["POST"])
@admin
def create_product():
    name=request.form["name"].strip(); cat=int(request.form["category_id"])
    pid=change("INSERT INTO products(name,category_id,description,image_url) VALUES(%s,%s,%s,%s)",
               (name,cat,request.form.get("description",""),request.form.get("image_url","")))
    flash("Product created. Add its variants and stock batches below.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/product/<int:product_id>/edit", methods=["POST"])
@admin
def edit_product(product_id):
    try:
        name = request.form["name"].strip()
        category_id = int(request.form["category_id"])
        description = request.form.get("description", "").strip()
        image_url = request.form.get("image_url", "").strip()
        active = 1 if request.form.get("active") == "1" else 0

        change("""
            UPDATE products
            SET name=%s,
                category_id=%s,
                description=%s,
                image_url=%s,
                active=%s
            WHERE id=%s
        """, (
            name,
            category_id,
            description,
            image_url,
            active,
            product_id
        ))

        flash("Product updated successfully.", "success")

    except Exception as e:
        flash(str(e), "danger")

    return redirect(url_for("dashboard"))

@app.route("/admin/variant",methods=["POST"])
@admin
def create_variant():
    vid=change("""INSERT INTO product_variants(product_id,variant_name,sku,price) VALUES(%s,%s,%s,%s)""",
                (request.form["product_id"],request.form["variant_name"],request.form["sku"],request.form["price"]))
    flash(f"Variant created (ID {vid}). Add a batch to stock it.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/batch", methods=["POST"])
@admin
def create_batch():
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO inventory_batches
                (variant_id, batch_number, quantity, expiry_date)
                VALUES (%s, %s, %s, %s)
            """, (
                request.form["variant_id"],
                request.form["batch_number"],
                int(request.form["quantity"]),
                request.form["expiry_date"]
            ))

            bid = cur.lastrowid

            cur.execute("""
                INSERT INTO stock_movements
                (batch_id, movement_type, quantity, reference)
                VALUES (%s, 'RECEIPT', %s, 'Manual admin receipt')
            """, (
                bid,
                int(request.form["quantity"])
            ))

        conn.commit()
        flash("Inventory batch added.", "success")

    except Exception as e:
        conn.rollback()
        flash(str(e), "danger")

    finally:
        conn.close()

    return redirect(url_for("dashboard"))

@app.route("/admin/supplier",methods=["POST"])
@admin
def supplier_add():
    change("INSERT INTO suppliers(name,email,phone) VALUES(%s,%s,%s)",
           (request.form["name"],request.form.get("email",""),request.form.get("phone","")))
    flash("Supplier added.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/supplier-order",methods=["POST"])
@admin
def supplier_order_add():
    conn=connect()
    try:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO supplier_orders(supplier_id,status) VALUES(%s,'PENDING')",(request.form["supplier_id"],))
            soid=cur.lastrowid
            cur.execute("INSERT INTO supplier_order_items(supplier_order_id,variant_id,quantity,unit_cost) VALUES(%s,%s,%s,%s)",
                        (soid,request.form["variant_id"],int(request.form["quantity"]),request.form["unit_cost"]))
        conn.commit(); flash(f"Supplier order #{soid} created.","success")
    except Exception as e: conn.rollback(); flash(str(e),"danger")
    finally: conn.close()
    return redirect(url_for("dashboard"))

@app.route("/admin/supplier-order/<int:soid>/receive",methods=["POST"])
@admin
def receive_supplier_order(soid):
    conn=connect()
    try:
        with conn.cursor() as cur:
            conn.begin()
            cur.execute("SELECT * FROM supplier_orders WHERE id=%s FOR UPDATE",(soid,)); so=cur.fetchone()
            if not so or so["status"] != "PENDING":
             raise ValueError("Order not found or not pending.")
            cur.execute("SELECT * FROM supplier_order_items WHERE supplier_order_id=%s",(soid,))
            items=cur.fetchall()
            for it in items:
                cur.execute("""INSERT INTO inventory_batches(variant_id,batch_number,quantity,expiry_date)
                               VALUES(%s,%s,%s,%s)""",(it["variant_id"],f"SO{soid}-{it['id']}",it["quantity"],request.form["expiry_date"]))
                bid=cur.lastrowid
                cur.execute("""INSERT INTO stock_movements(batch_id,movement_type,quantity,reference)
                               VALUES(%s,'RECEIPT',%s,%s)""",(bid,it["quantity"],f"Supplier order #{soid}"))
            cur.execute("UPDATE supplier_orders SET status='RECEIVED',received_at=NOW() WHERE id=%s",(soid,))
        conn.commit(); flash("Supplier order received; stock updated.","success")
    except Exception as e: conn.rollback(); flash(str(e),"danger")
    finally: conn.close()
    return redirect(url_for("dashboard"))

@app.route("/admin/promo",methods=["POST"])
@admin
def promo_add():
    change("""INSERT INTO promo_codes(code,discount_percent,start_date,end_date,usage_limit)
              VALUES(%s,%s,%s,%s,%s)""",(request.form["code"].upper(),request.form["discount"],request.form["start"],request.form["end"],request.form.get("limit") or None))
    flash("Promo code created.","success"); return redirect(url_for("dashboard"))

@app.route("/admin/promo/<int:pid>/toggle",methods=["POST"])
@admin
def promo_toggle(pid):
    change("UPDATE promo_codes SET active=1-active WHERE id=%s",(pid,)); return redirect(url_for("dashboard"))

@app.route("/admin/order/<int:oid>", methods=["POST"])
@admin
def update_order(oid):
    allowed = {"Preparing", "Out for delivery", "Delivered", "Cancelled"}
    status = request.form.get("status")

    if status not in allowed:
        flash("Invalid order status.", "danger")
        return redirect(url_for("dashboard"))

    conn = connect()

    try:
        with conn.cursor() as cur:
            conn.begin()

            cur.execute(
                "SELECT status FROM orders WHERE id=%s FOR UPDATE",
                (oid,)
            )
            order = cur.fetchone()

            if not order:
                raise ValueError("Order not found.")

            if status == "Cancelled":
                if order["status"] == "Cancelled":
                    raise ValueError("Order is already cancelled.")

                if order["status"] == "Delivered":
                    raise ValueError("A delivered order cannot be cancelled.")

                cur.execute("""
                    SELECT id, batch_id, quantity
                    FROM stock_movements
                    WHERE reference=%s AND movement_type='SALE'
                    FOR UPDATE
                """, (f"Order #{oid}",))

                movements = cur.fetchall()

                if not movements:
                    raise ValueError("No sale movements found for this order.")

                for movement in movements:
                    returned_qty = abs(movement["quantity"])

                    cur.execute("""
                        UPDATE inventory_batches
                        SET quantity = quantity + %s
                        WHERE id = %s
                    """, (returned_qty, movement["batch_id"]))

                    cur.execute("""
                        INSERT INTO stock_movements
                        (batch_id, movement_type, quantity, reference)
                        VALUES (%s, 'RETURN', %s, %s)
                    """, (
                        movement["batch_id"],
                        returned_qty,
                        f"Cancellation of Order #{oid}"
                    ))

            cur.execute(
                "UPDATE orders SET status=%s WHERE id=%s",
                (status, oid)
            )

        conn.commit()
        flash("Order status updated successfully.", "success")

    except Exception as e:
        conn.rollback()
        flash(str(e), "danger")

    finally:
        conn.close()

    return redirect(url_for("dashboard"))

@app.route("/admin/reports")
@admin
def reports():
    sales=rows("""SELECT DATE(created_at) day,SUM(total) total,COUNT(*) orders FROM orders
                  WHERE status<>'Cancelled' GROUP BY DATE(created_at) ORDER BY day DESC LIMIT 30""")
    best=rows("""SELECT p.name,SUM(oi.quantity) units FROM order_items oi JOIN product_variants v ON v.id=oi.variant_id
                 JOIN products p ON p.id=v.product_id JOIN orders o ON o.id=oi.order_id
                 WHERE o.status<>'Cancelled' GROUP BY p.id ORDER BY units DESC LIMIT 10""")
    top=rows("""SELECT u.name,COUNT(o.id) orders,SUM(o.total) spent FROM users u JOIN orders o ON o.user_id=u.id
                 WHERE o.status<>'Cancelled' GROUP BY u.id ORDER BY spent DESC LIMIT 10""")
    pending=rows("""SELECT so.id,s.name supplier,so.created_at FROM supplier_orders so JOIN suppliers s ON s.id=so.supplier_id
                    WHERE so.status='PENDING' ORDER BY so.created_at""")
    promo=rows("SELECT code,discount_percent,used_count FROM promo_codes ORDER BY used_count DESC")
    return render_template("reports.html",sales=sales,best=best,top=top,pending=pending,promo=promo)

if __name__=="__main__": app.run(debug=True)
