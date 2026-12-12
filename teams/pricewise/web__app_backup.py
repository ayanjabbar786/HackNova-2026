
from flask import Flask, render_template
import pandas as pd
import os

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

MIN_MARGIN = 20

# Manually approved title matches for this sample dataset.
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


def find_column(df, possible_names):
    for name in possible_names:
        if name in df.columns:
            return name
    return None


def load_data():
    catalogue = pd.read_csv(
        os.path.join(DATA_DIR, "catalogue.csv")
    )
    sales = pd.read_csv(
        os.path.join(DATA_DIR, "sales_history.csv")
    )
    competitors = pd.read_csv(
        os.path.join(DATA_DIR, "competitor_listings.csv")
    )
    return catalogue, sales, competitors


def calculate_competitor_data(product, competitors):
    title_col = find_column(
        competitors,
        ["product_name", "competitor_product_name",
         "listing_title", "title", "product_title", "name"]
    )
    price_col = find_column(
        competitors,
        ["price_inr", "price", "selling_price",
         "current_price_inr"]
    )
    pack_col = find_column(
        competitors,
        ["pack_size", "quantity", "size"]
    )
    unit_col = find_column(
        competitors,
        ["unit", "pack_unit"]
    )
    seller_col = find_column(
        competitors,
        ["competitor_name", "competitor", "seller", "brand"]
    )

    if not title_col or not price_col:
        return [], None

    sku = str(product["sku"])
    allowed_titles = MATCH_RULES.get(sku, [])

    matched = []

    own_unit = str(product["unit"]).lower().strip()
    own_pack = float(product["pack_size"])

    for _, row in competitors.iterrows():
        title = str(row[title_col]).strip()

        if title not in allowed_titles:
            continue

        try:
            price = float(row[price_col])
        except (ValueError, TypeError):
            continue

        competitor_unit = (
            str(row[unit_col]).lower().strip()
            if unit_col else own_unit
        )

        if competitor_unit != own_unit:
            continue

        if pack_col:
            pack_text = str(row[pack_col]).lower().strip()
            digits = "".join(
                ch for ch in pack_text
                if ch.isdigit() or ch == "."
            )
            if not digits:
                continue
            competitor_pack = float(digits)
        else:
            competitor_pack = own_pack

        if competitor_pack <= 0:
            continue

        # Normalize competitor price to our product pack size.
        normalized_price = price * own_pack / competitor_pack

        seller = (
            str(row[seller_col])
            if seller_col else "Competitor"
        )

        matched.append({
            "seller": seller,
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


@app.route("/")
def dashboard():
    catalogue, sales, competitors = load_data()

    products = []

    for _, row in catalogue.iterrows():
        cost = float(row["cost_inr"])
        price = float(row["current_price_inr"])
        stock = int(row["stock_units"])

        profit = price - cost
        margin = profit / price * 100 if price > 0 else 0

        sku = str(row["sku"])
        product_sales = sales[sales["sku"].astype(str) == sku]

        total_units = int(product_sales["units_sold"].sum())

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

        matched, market_price = calculate_competitor_data(
            row, competitors
        )

        safe_price = (
            cost / (1 - MIN_MARGIN / 100)
        )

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

        elif market_price is not None and price < safe_price:
            suggested_price = safe_price
            action = "INCREASE"
            reason = (
                "Current price is below the minimum price "
                "needed to meet the margin floor."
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
    total_stock_value = sum(p["stock_value"] for p in products)

    total_profit = sum(
        p["profit"] * p["units_sold"] for p in products
    )

    monthly_totals = (
        sales.groupby("month")["units_sold"]
        .sum()
        .sort_index()
    )

    monthly_labels = monthly_totals.index.tolist()
    monthly_values = monthly_totals.tolist()

    return render_template(
        "index.html",
        products=products,
        total_products=len(products),
        total_revenue=round(total_revenue, 2),
        total_units=total_units,
        total_stock_value=round(total_stock_value, 2),
        total_profit=round(total_profit, 2),
        competitor_count=len(competitors),
        rising_count=sum(p["demand"] == "Rising" for p in products),
        falling_count=sum(p["demand"] == "Falling" for p in products),
        reduce_count=sum(p["action"] == "REDUCE" for p in products),
        increase_count=sum(p["action"] == "INCREASE" for p in products),
        maintain_count=sum(p["action"] == "MAINTAIN" for p in products),
        monthly_labels=monthly_labels,
        monthly_values=monthly_values
    )

if __name__ == "__main__":
    app.run(debug=True, port=5001)
