from flask import Flask, render_template, request, redirect
import os
import re
import sqlite3
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user

app = Flask(__name__)
app.secret_key = "secret123"

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

cart = []
orders = []
buy_product = None
buy_now_product = None


# ---------------- DATABASE ----------------

def init_db():

    conn = sqlite3.connect("garage.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        phone TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_email TEXT,
        product_name TEXT,
        price INTEGER,
        qty INTEGER,
        image TEXT,
        status TEXT,
        tracking TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()


# ---------------- USER CLASS ----------------

class User(UserMixin):

    def __init__(self,id,email):
        self.id=id
        self.email=email


@login_manager.user_loader
def load_user(user_id):

    conn = sqlite3.connect("garage.db")
    cur = conn.cursor()

    cur.execute("SELECT id,email FROM users WHERE id=?",(user_id,))
    user = cur.fetchone()

    conn.close()

    if user:
        return User(user[0],user[1])
    return None


# ---------------- LOGIN ----------------

@app.route("/login",methods=["GET","POST"])
def login():

    if request.method=="POST":

        email=request.form["email"]
        password=request.form["password"]

        conn=sqlite3.connect("garage.db")
        cur=conn.cursor()

        cur.execute(
        "SELECT id,email FROM users WHERE email=? AND password=?",
        (email,password)
        )

        user=cur.fetchone()
        conn.close()

        if user:

            login_user(User(user[0],user[1]))
            return render_template("welcome.html")
           
        else:
            return redirect("/signup")

    return render_template("login.html")


# ---------------- SIGNUP ----------------

@app.route("/signup", methods=["GET","POST"])
def signup():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        phone = request.form["phone"]

        conn = sqlite3.connect("garage.db")
        cur = conn.cursor()

        # check if email already exists
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        existing_user = cur.fetchone()

        if existing_user:
            conn.close()
            return render_template("signup.html", message="Email already exists. Please login.")

        # insert new user
        cur.execute(
            "INSERT INTO users(name,email,password,phone) VALUES(?,?,?,?)",
            (name,email,password,phone)
        )

        conn.commit()
        conn.close()

        return render_template("welcome.html")

    return render_template("signup.html")

# ---------------- LOGOUT ----------------
@app.route("/logout")
@login_required
def logout():

    conn = sqlite3.connect("garage.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT name,phone FROM users WHERE email=?",
        (current_user.email,)
    )

    user = cur.fetchone()

    conn.close()

    logout_user()

    return render_template("logout.html", user=user)


# ---------------- HOME ----------------

@app.route("/")
def home():
    return render_template("home.html", cart=cart)
#----------------- ABOUT ----------------
@app.route("/about")
@login_required
def about():

    conn = sqlite3.connect("garage.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT name,email,phone FROM users WHERE email=?",
        (current_user.email,)
    )

    user = cur.fetchone()
    conn.close()

    return render_template("about.html", cart=cart, user=user)

# ---------------- ORDERS PAGE ----------------

@app.route("/orders")
def orders_page():
    return render_template("orders.html", cart=cart)


# ---------------- CART PAGE ----------------

@app.route("/cart")
def cart_page():
    return render_template("cart.html", cart=cart)


# ---------------- VIEW CART ----------------

@app.route("/cart_view")
def cart_view():

    total = sum(item["price"] * item["qty"] for item in cart)
    discount = 500 if total > 3000 else 0
    final_price = total - discount

    return render_template(
        "cart_view.html",
        cart=cart,
        total=total,
        discount=discount,
        final_price=final_price
    )


# ---------------- REMOVE ITEM ----------------

@app.route("/remove_item/<int:index>")
def remove_item(index):

    if index < len(cart):
        cart.pop(index)

    return redirect("/cart_view")


# ---------------- QUANTITY ----------------

@app.route("/increase/<int:index>")
def increase(index):

    cart[index]["qty"] += 1
    return redirect("/cart_view")


@app.route("/decrease/<int:index>")
def decrease(index):

    if cart[index]["qty"] > 1:
        cart[index]["qty"] -= 1

    return redirect("/cart_view")


# ---------------- MEN / WOMEN ----------------

@app.route("/men")
def men():
    return render_template("men.html", cart=cart)

@app.route("/women")
def women():
    return render_template("women.html", cart=cart)


# ---------------- PRODUCT LOADER ----------------

def load_products(section, category):

    folder = os.path.join("static","images",section,category)
    sections = {}

    if not os.path.exists(folder):
        return sections

    for file in os.listdir(folder):

        if file.endswith((".jpg",".png")):

            name = file.split(".")[0]
            prefix = re.sub(r'\d+$','',name).rstrip("_")

            if prefix not in sections:
                sections[prefix] = []

            sections[prefix].append(file)

    return sections


# ---------------- CATEGORY ----------------

@app.route("/men/<category>")
def men_category(category):

    sections = load_products("men",category)

    return render_template(
        "product_page.html",
        section="men",
        category=category,
        sections=sections,
        cart=cart
    )


@app.route("/women/<category>")
def women_category(category):

    sections = load_products("women",category)

    return render_template(
        "product_page.html",
        section="women",
        category=category,
        sections=sections,
        cart=cart
    )


# ---------------- PRODUCT PAGE ----------------

@app.route("/product/<section>/<category>/<file>")
def product(section,category,file):

    price = 1999

    return render_template(
        "product.html",
        product=file,
        section=section,
        category=category,
        price=price,
        cart=cart
    )


# ---------------- ADD TO CART ----------------

@app.route("/add_to_cart", methods=["POST"])
def add_to_cart():

    name = request.form["product_name"]
    price = int(request.form["price"])
    image = request.form["image"]
    size = request.form["size"]

    for item in cart:
        if item["name"] == name and item["size"] == size:
            item["qty"] += 1
            return redirect("/cart")

    cart.append({
        "name": name,
        "price": price,
        "qty": 1,
        "image": image,
        "size": size
    })

    return redirect("/cart")


# ---------------- CHECKOUT ----------------

@app.route("/checkout", methods=["GET","POST"])
def checkout():

    global buy_now_product

    buy_product = None

    if request.method == "POST":

        name = request.form["product_name"]
        price = int(request.form["price"])
        image = request.form["image"]
        qty = int(request.form.get("qty",1))

        buy_product = {
            "name": name,
            "price": price,
            "qty": qty,
            "image": image
        }

        buy_now_product = buy_product

        total = price * qty

    else:

        total = sum(item["price"] * item["qty"] for item in cart)

    discount = 500 if total > 3000 else 0
    delivery = 80 if total > 0 else 0

    final_price = total - discount + delivery

    return render_template(
        "checkout.html",
        cart=cart,
        buy_product=buy_product,
        total=total,
        discount=discount,
        delivery=delivery,
        final_price=final_price
    )


# ---------------- ORDER SUCCESS ----------------

@app.route("/order_success", methods=["POST","GET"])
def order_success():

    global buy_now_product

    conn = sqlite3.connect("garage.db")
    cur = conn.cursor()

    if cart:

        for item in cart:

            tracking = "GV"+str(len(orders)+10023)

            orders.append({
                "name": item["name"],
                "price": item["price"],
                "qty": item["qty"],
                "image": item["image"],
                "status": "Order Confirmed",
                "tracking": tracking
            })

            if current_user.is_authenticated:

                cur.execute(
                "INSERT INTO orders(user_email,product_name,price,qty,image,status,tracking) VALUES(?,?,?,?,?,?,?)",
                (
                    current_user.email,
                    item["name"],
                    item["price"],
                    item["qty"],
                    item["image"],
                    "Order Confirmed",
                    tracking
                )
                )

        cart.clear()

    elif buy_now_product:

        tracking = "GV"+str(len(orders)+10023)

        orders.append({
            "name": buy_now_product["name"],
            "price": buy_now_product["price"],
            "qty": buy_now_product["qty"],
            "image": buy_now_product["image"],
            "status": "Order Confirmed",
            "tracking": tracking
        })

        if current_user.is_authenticated:

            cur.execute(
            "INSERT INTO orders(user_email,product_name,price,qty,image,status,tracking) VALUES(?,?,?,?,?,?,?)",
            (
                current_user.email,
                buy_now_product["name"],
                buy_now_product["price"],
                buy_now_product["qty"],
                buy_now_product["image"],
                "Order Confirmed",
                tracking
            )
            )

        buy_now_product = None

    conn.commit()
    conn.close()

    return render_template("order_success.html")


# ---------------- VIEW ORDERS ----------------

@app.route("/orders_view")
def orders_view():
    return render_template("orders_view.html", orders=orders)


#-------------------PROFILE----------------
@app.route("/profile")
@login_required
def profile():

    conn = sqlite3.connect("garage.db")
    cur = conn.cursor()

    cur.execute(
        "SELECT name,email,phone FROM users WHERE email=?",
        (current_user.email,)
    )

    user = cur.fetchone()

    conn.close()

    return render_template("profile.html", user=user)




#-------------ADMIN PANEL----------------

@app.route("/admin")
def admin():

    conn = sqlite3.connect("garage.db")
    cur = conn.cursor()

    cur.execute("SELECT name,email,phone FROM users")
    customers = cur.fetchall()

    cur.execute("SELECT * FROM orders")
    orders = cur.fetchall()

    conn.close()

    return render_template("admin.html", customers=customers, orders=orders)


# ---------------- RUN ----------------

if __name__ == "__main__":
    app.run(debug=True)    
