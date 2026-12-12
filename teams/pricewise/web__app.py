
from flask import (
    Flask, render_template, request,
    redirect, url_for, session
)
from functools import wraps
import pandas as pd
import os

from database import get_db_connection, initialize_database
from auth import register_business, login_business


app = Flask(__name__)

# Development secret. Set FLASK_SECRET_KEY in the environment
# before deploying this application publicly.
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "price-pulse-local-development-key-change-before-deployment"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MIN_MARGIN = 20


MATCH_RULES = {
    "GL001": [
        "Organic Haldi (Turmeric) Powder 200g",
        "Turmeric Powder Organic",
        "Organic Turmeric Powder Pouch"
    ],
    "GL002": [
        "Organic Jaggery Powder 500 g",
        "Desi Gud Powder (Organic)"
    ],
    "GL003": [
        "Cold Pressed Peanut Oil"
    ],
    "GL004": [
        "Moong Dal Organic",
        "Organic Moong Dal"
    ],
    "GL005": [
        "Wild Forest Honey Raw 250g"
    ],
    "GL006": [
        "Organic Brown Rice 1kg"
    ],
    "GL007": [
        "A2 Desi Cow Ghee 500ml",
        "A2 Gir Cow Ghee"
    ],
    "GL008": [
        "Rolled Oats Organic 500g",
        "Organic Oats Rolled"
    ]
}


# -------------------------------
# LOGIN PROTECTION
# -------------------------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "business_id" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# -------------------------------
# DATABASE DATA
# -------------------------------

def load_business_data(business_id):

    conn = get_db_connection()

    try:
        catalogue = pd.read_sql_query("""
            SELECT
                id,
                sku,
                product_name,
                category,
                pack_size,
                unit,
                cost_price AS cost_inr,
                selling_price AS current_price_inr,
                stock_units
            FROM products
            WHERE business_id = ?
        """, conn, params=(business_id,))

        sales = pd.read_sql_query("""
            SELECT
                p.sku,
                s.month,
                s.units_sold,
                s.selling_price AS price_inr
            FROM sales s
            JOIN products p ON p.id = s.product_id
            WHERE s.business_id = ?
              AND p.business_id = ?
        """, conn, params=(business_id, business_id))

        competitors = pd.read_sql_query("""
            SELECT
                id,
                product_id,
                competitor_name,
                product_name,
                pack_size,
                unit,
                price,
                observed_date
            FROM competitors
            WHERE business_id = ?
        """, conn, params=(business_id,))

        settings = conn.execute("""
            SELECT minimum_margin
            FROM business_settings
            WHERE business_id = ?
        """, (business_id,)).fetchone()

        margin = (
            float(settings["minimum_margin"])
            if settings else 20
        )

        return catalogue, sales, competitors, margin

    finally:
        conn.close()


# -------------------------------
# COMPETITOR ANALYSIS
# -------------------------------

def calculate_competitor_data(product, competitors):

    matched = []

    sku = str(product["sku"])
    allowed_titles = MATCH_RULES.get(sku, [])

    if not allowed_titles:
        return [], None

    own_unit = str(product["unit"]).lower().strip()
    own_pack = float(product["pack_size"])

    if own_pack <= 0:
        return [], None

    for _, row in competitors.iterrows():

        title = str(row["product_name"]).strip()

        if title not in allowed_titles:
            continue

        try:
            price = float(row["price"])
            competitor_pack = float(row["pack_size"])
        except (ValueError, TypeError):
            continue

        competitor_unit = str(row["unit"]).lower().strip()

        if competitor_unit != own_unit:
            continue

        if price <= 0 or competitor_pack <= 0:
            continue

        normalized_price = (
            price * own_pack / competitor_pack
        )

        matched.append({
            "seller": row["competitor_name"] or "Competitor",
            "title": title,
            "price": round(price, 2),
            "normalized_price": round(normalized_price, 2)
        })

    market_price = (
        sum(item["normalized_price"] for item in matched)
        / len(matched)
        if matched else None
    )

    return matched, market_price


# -------------------------------
# HOME
# -------------------------------

@app.route("/")
def home():

    if "business_id" in session:
        return redirect(url_for("admin"))

    return redirect(url_for("login"))


# -------------------------------
# REGISTER
# -------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        business_name = request.form.get(
            "business_name", ""
        ).strip()

        category = request.form.get(
            "category", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip()

        password = request.form.get(
            "password", ""
        )

        success, message = register_business(
            business_name,
            category,
            email,
            password
        )

        if success:
            return redirect(url_for("login"))

        return render_template(
            "register.html",
            error=message
        )

    return render_template("register.html")


# -------------------------------
# LOGIN
# -------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        success, result = login_business(email, password)

        if success:

            session.clear()

            session["business_id"] = result["id"]
            session["business_name"] = result["business_name"]
            session["business_email"] = result["email"]

            return redirect(url_for("admin"))

        return render_template(
            "login.html",
            error=result
        )

    return render_template("login.html")


# -------------------------------
# LOGOUT
# -------------------------------

@app.route("/logout")
@login_required
def logout():

    session.clear()

    return redirect(url_for("login"))


# -------------------------------
# ADMIN PANEL
# -------------------------------

@app.route("/admin")
@login_required
def admin():

    business_id = session["business_id"]

    conn = get_db_connection()

    try:
        business = conn.execute("""
            SELECT id, business_name, category, email
            FROM businesses
            WHERE id = ?
        """, (business_id,)).fetchone()

        if business is None:
            session.clear()
            return redirect(url_for("login"))

        return render_template(
            "admin.html",
            business=business
        )

    finally:
        conn.close()


# -------------------------------
# BUSINESS DASHBOARD
# -------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    business_id = session["business_id"]

    catalogue, sales, competitors, min_margin = (
        load_business_data(business_id)
    )

    if min_margin < 0 or min_margin >= 100:
        min_margin = 20

    products = []

    for _, row in catalogue.iterrows():

        cost = float(row["cost_inr"])
        price = float(row["current_price_inr"])
        stock = int(row["stock_units"])

        profit = price - cost

        margin = (
            profit / price * 100
            if price > 0 else 0
        )

        sku = str(row["sku"])

        product_sales = sales[
            sales["sku"].astype(str) == sku
        ]

        total_units = int(
            product_sales["units_sold"].sum()
        )

        revenue = float(
            (
                product_sales["units_sold"]
                * product_sales["price_inr"]
            ).sum()
        )

        monthly = (
            product_sales.groupby("month")["units_sold"]
            .sum()
            .sort_index()
        )

        if len(monthly) >= 2 and monthly.iloc[0] > 0:

            change = (
                (monthly.iloc[-1] - monthly.iloc[0])
                / monthly.iloc[0]
            ) * 100

        else:
            change = 0

        if change > 5:
            demand = "Rising"
        elif change < -5:
            demand = "Falling"
        else:
            demand = "Stable"

        product_competitors = competitors[
            competitors["product_id"] == row["id"]
        ]

        matched, market_price = calculate_competitor_data(
            row,
            product_competitors
        )

        safe_price = cost / (1 - min_margin / 100)

        suggested_price = price
        action = "MAINTAIN"
        reason = "Current price meets the margin floor."

        if market_price is not None and price > market_price:

            candidate = max(market_price, safe_price)

            if candidate < price:
                suggested_price = candidate
                action = "REDUCE"
                reason = (
                    "Current price is above the comparable "
                    "competitor average."
                )

        elif price < safe_price:

            suggested_price = safe_price
            action = "INCREASE"
            reason = (
                "Current price is below the minimum safe price."
            )

        expected_profit = suggested_price - cost

        expected_margin = (
            expected_profit / suggested_price * 100
            if suggested_price > 0 else 0
        )

        products.append({
            "name": row["product_name"],
            "sku": sku,
            "cost": cost,
            "price": price,
            "profit": round(profit, 2),
            "margin": round(margin, 2),
            "stock": stock,
            "stock_value": round(cost * stock, 2),
            "units_sold": total_units,
            "revenue": round(revenue, 2),
            "change": round(change, 2),
            "demand": demand,
            "market_price": (
                round(market_price, 2)
                if market_price is not None else None
            ),
            "competitors": matched,
            "competitor_count": len(matched),
            "safe_price": round(safe_price, 2),
            "suggested_price": round(suggested_price, 2),
            "expected_profit": round(expected_profit, 2),
            "expected_margin": round(expected_margin, 2),
            "action": action,
            "reason": reason
        })

    total_revenue = sum(p["revenue"] for p in products)
    total_units = sum(p["units_sold"] for p in products)

    total_stock_value = sum(
        p["stock_value"] for p in products
    )

    total_profit = sum(
        p["profit"] * p["units_sold"]
        for p in products
    )

    if not sales.empty:

        monthly_totals = (
            sales.groupby("month")["units_sold"]
            .sum()
            .sort_index()
        )

        monthly_labels = monthly_totals.index.tolist()
        monthly_values = monthly_totals.tolist()

    else:
        monthly_labels = []
        monthly_values = []

    return render_template(
        "index.html",
        products=products,
        total_products=len(products),
        total_revenue=round(total_revenue, 2),
        total_units=total_units,
        total_stock_value=round(total_stock_value, 2),
        total_profit=round(total_profit, 2),
        competitor_count=len(competitors),
        rising_count=sum(
            p["demand"] == "Rising" for p in products
        ),
        falling_count=sum(
            p["demand"] == "Falling" for p in products
        ),
        reduce_count=sum(
            p["action"] == "REDUCE" for p in products
        ),
        increase_count=sum(
            p["action"] == "INCREASE" for p in products
        ),
        maintain_count=sum(
            p["action"] == "MAINTAIN" for p in products
        ),
        monthly_labels=monthly_labels,
        monthly_values=monthly_values
    )


# -------------------------------
# INITIALIZE DATABASE
# -------------------------------

initialize_database()


if __name__ == "__main__":
    app.run(debug=True, port=5001)
