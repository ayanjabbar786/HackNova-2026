
import csv
from pathlib import Path
from collections import defaultdict
from datetime import datetime

# =====================================================
# PRICE PULSE AI - PRICING INTELLIGENCE SYSTEM
# =====================================================

DATA_FOLDER = Path(__file__).parent / "data"
MINIMUM_GROSS_MARGIN = 20

# =====================================================
# STEP 1: CSV READER
# =====================================================

def read_csv(filename):
    file_path = DATA_FOLDER / filename

    if not file_path.exists():
        raise FileNotFoundError(
            "File not found: " + str(file_path)
        )

    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


# =====================================================
# STEP 2: LOAD DATA
# =====================================================

products = read_csv("catalogue.csv")
competitors = read_csv("competitor_listings.csv")
sales = read_csv("sales_history.csv")

print("\n========================================")
print("           PRICE PULSE AI")
print("      PRICING INTELLIGENCE SYSTEM")
print("========================================")

print("\nDATASET SUMMARY")
print("----------------------------------------")
print("Total Products:", len(products))
print("Competitor Listings:", len(competitors))
print("Sales Records:", len(sales))


# =====================================================
# STEP 3: PRODUCT MATCHING RULES
# Manually approved competitor listing titles
# =====================================================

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


# =====================================================
# STEP 4: FLEXIBLE CSV COLUMN READER
# =====================================================

def get_value(row, possible_names, default=None):
    for name in possible_names:
        if name in row and row[name] not in (None, ""):
            return row[name]

    return default


def get_competitor_title(row):
    return get_value(
        row,
        [
            "product_name",
            "competitor_product_name",
            "listing_title",
            "title",
            "product_title",
            "name"
        ],
        ""
    )


def get_competitor_price(row):
    value = get_value(
        row,
        ["price_inr", "price", "selling_price", "current_price_inr"]
    )
    return float(value)


def get_competitor_pack_size(row):
    return float(get_value(
        row,
        ["pack_size", "quantity", "size"],
        0
    ))


def get_competitor_unit(row):
    return str(get_value(
        row,
        ["unit", "pack_unit"],
        ""
    )).lower().strip()


# =====================================================
# STEP 5: PROFIT CALCULATOR
# =====================================================

def calculate_profit(cost, selling_price):
    profit = selling_price - cost

    if selling_price <= 0:
        margin = 0
    else:
        margin = (profit / selling_price) * 100

    return profit, margin


# =====================================================
# STEP 6: SAFE MINIMUM PRICE
# =====================================================

def minimum_safe_price(cost):
    margin_fraction = MINIMUM_GROSS_MARGIN / 100

    return cost / (1 - margin_fraction)


# =====================================================
# STEP 7: COMPETITOR MATCHING
# =====================================================

def find_competitors(product):
    sku = product["sku"]
    approved_titles = MATCH_RULES.get(sku, [])

    matched = []

    for competitor in competitors:
        title = get_competitor_title(competitor)

        if title in approved_titles:
            matched.append(competitor)

    return matched


# =====================================================
# STEP 8: MARKET PRICE CALCULATOR
# Compare only same units (g with g, ml with ml)
# =====================================================

def get_market_price(product):
    matched = find_competitors(product)

    own_pack = float(product["pack_size"])
    own_unit = product["unit"].lower().strip()

    comparable_prices = []

    for competitor in matched:
        competitor_pack = get_competitor_pack_size(competitor)
        competitor_unit = get_competitor_unit(competitor)

        if competitor_pack <= 0:
            continue

        if own_unit != competitor_unit:
            continue

        price = get_competitor_price(competitor)

        unit_price = price / competitor_pack
        equivalent_price = unit_price * own_pack

        comparable_prices.append(equivalent_price)

    if not comparable_prices:
        return None

    return sum(comparable_prices) / len(comparable_prices)


# =====================================================
# STEP 9: PRICE RECOMMENDATION ENGINE
# =====================================================

def recommend_price(product):
    cost = float(product["cost_inr"])
    current_price = float(product["current_price_inr"])

    profit, margin = calculate_profit(cost, current_price)

    safe_price = minimum_safe_price(cost)
    market_price = get_market_price(product)

    suggested_price = current_price

    if market_price is not None and current_price > market_price:
        suggested_price = market_price

    # Never recommend below the minimum safe price
    suggested_price = max(suggested_price, safe_price)

    expected_profit, expected_margin = calculate_profit(
        cost,
        suggested_price
    )

    if current_price < safe_price:
        reason = "Current price is below the minimum margin safety floor."

    elif market_price is None:
        reason = "No approved comparable competitor data available."

    elif current_price > market_price:
        reason = "Current price is above the comparable competitor average."

    else:
        reason = "Current price is competitive and meets the margin floor."

    return {
        "current_price": current_price,
        "minimum_price": safe_price,
        "market_price": market_price,
        "suggested_price": round(suggested_price, 2),
        "expected_profit": expected_profit,
        "expected_margin": expected_margin,
        "reason": reason
    }


# =====================================================
# STEP 10: PROFIT ANALYSIS
# =====================================================

print("\n\n========== PROFIT ANALYSIS ==========")

for product in products:
    cost = float(product["cost_inr"])
    price = float(product["current_price_inr"])
    stock = int(product["stock_units"])

    profit, margin = calculate_profit(cost, price)

    stock_value = cost * stock

    print("\nProduct:", product["product_name"])
    print("Profit Per Unit: Rs.", round(profit, 2))
    print("Gross Margin:", round(margin, 2), "%")
    print("Stock Value: Rs.", round(stock_value, 2))


# =====================================================
# STEP 11: COMPETITOR ANALYSIS
# =====================================================

print("\n\n========== COMPETITOR ANALYSIS ==========")

for product in products:
    matched = find_competitors(product)

    print("\nProduct:", product["product_name"])
    print("Matched Competitors:", len(matched))

    for competitor in matched:
        print(
            " -",
            get_value(competitor, ["competitor_name", "competitor", "seller", "brand"], "Competitor"),
            "|",
            get_competitor_title(competitor),
            "| Rs.",
            get_competitor_price(competitor)
        )


# =====================================================
# STEP 12: PRICE RECOMMENDATIONS
# =====================================================

print("\n\n========== PRICE RECOMMENDATIONS ==========")
print("Minimum Gross Margin:", MINIMUM_GROSS_MARGIN, "%")

for product in products:
    result = recommend_price(product)

    print("\n----------------------------------------")
    print("PRODUCT:", product["product_name"])
    print("Current Price: Rs.", round(result["current_price"], 2))
    print("Minimum Safe Price: Rs.", round(result["minimum_price"], 2))

    if result["market_price"] is not None:
        print(
            "Competitor Market Price: Rs.",
            round(result["market_price"], 2)
        )
    else:
        print("Competitor Market Price: Not available")

    print("Suggested Price: Rs.", result["suggested_price"])
    print("Expected Profit Per Unit: Rs.", round(result["expected_profit"], 2))
    print(
        "Expected Gross Margin:",
        round(result["expected_margin"], 2), "%"
    )
    print("REASON:", result["reason"])

    if result["suggested_price"] > result["current_price"]:
        print("ACTION: INCREASE PRICE")
    elif result["suggested_price"] < result["current_price"]:
        print("ACTION: REDUCE PRICE")
    else:
        print("ACTION: MAINTAIN PRICE")


# =====================================================
# STEP 13: SALES DATA ANALYSIS
# =====================================================

product_map = {
    product["sku"]: product["product_name"]
    for product in products
}

sales_summary = defaultdict(lambda: {
    "total_units": 0,
    "total_revenue": 0,
    "monthly_sales": defaultdict(int)
})

for record in sales:
    sku = record["sku"]
    month = record["month"]

    units = int(record["units_sold"])
    price = float(record["price_inr"])

    sales_summary[sku]["total_units"] += units
    sales_summary[sku]["total_revenue"] += units * price
    sales_summary[sku]["monthly_sales"][month] += units


# =====================================================
# STEP 14: DEMAND TREND ANALYSIS
# =====================================================

sales_analysis = []

for sku, data in sales_summary.items():

    monthly = sorted(
        data["monthly_sales"].items(),
        key=lambda item: datetime.strptime(item[0], "%Y-%m")
    )

    first_month_sales = monthly[0][1]
    latest_month_sales = monthly[-1][1]

    if first_month_sales == 0:
        change = 0
    else:
        change = (
            (latest_month_sales - first_month_sales)
            / first_month_sales
        ) * 100

    if change > 5:
        demand_status = "RISING"
    elif change < -5:
        demand_status = "FALLING"
    else:
        demand_status = "STABLE"

    sales_analysis.append({
        "sku": sku,
        "product_name": product_map.get(sku, "Unknown Product"),
        "total_units": data["total_units"],
        "total_revenue": data["total_revenue"],
        "monthly_sales": monthly,
        "first_month_sales": first_month_sales,
        "latest_month_sales": latest_month_sales,
        "change": change,
        "demand_status": demand_status
    })


# =====================================================
# STEP 15: SALES & DEMAND DASHBOARD
# =====================================================

print("\n\n========== SALES & DEMAND ANALYSIS ==========")

total_units_sold = sum(
    item["total_units"] for item in sales_analysis
)

total_sales_revenue = sum(
    item["total_revenue"] for item in sales_analysis
)

print("\nTOTAL UNITS SOLD:", total_units_sold)
print("TOTAL SALES REVENUE: Rs.", round(total_sales_revenue, 2))

for item in sales_analysis:

    print("\n----------------------------------------")
    print("PRODUCT:", item["product_name"])
    print("SKU:", item["sku"])
    print("Total Units Sold:", item["total_units"])
    print("Total Revenue: Rs.", round(item["total_revenue"], 2))

    print("\nMONTHLY SALES:")

    for month, units in item["monthly_sales"]:
        print(month, ":", units, "units")

    print(
        "\nSales Change:",
        round(item["change"], 2),
        "%"
    )

    print("DEMAND STATUS:", item["demand_status"])


# =====================================================
# STEP 16: HIGH AND LOW DEMAND PRODUCTS
# =====================================================

print("\n\n========== DEMAND INSIGHTS ==========")

for item in sales_analysis:

    if item["demand_status"] == "RISING":
        print(
            "HIGH / RISING DEMAND:",
            item["product_name"]
        )

    elif item["demand_status"] == "FALLING":
        print(
            "LOW / FALLING DEMAND:",
            item["product_name"]
        )


print("\n========================================")
print("       PRICE PULSE AI COMPLETED")
print("========================================")
