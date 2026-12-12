449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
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


# STEP 12: SALES & DEMAND DASHBOARD

print("\n\n========== SALES & DEMAND ANALYSIS ==========")

total_units_sold = sum(item["total_units"] for item in sales_analysis)
total_sales_revenue = sum(item["total_revenue"] for item in sales_analysis)

print("Total Units Sold:", total_units_sold)
print("Recorded Sales Revenue: Rs.", round(total_sales_revenue, 2))
print("Trend comparison: first recorded month vs latest recorded month")
print("Demand classification threshold:", TREND_THRESHOLD, "%")

for item in sales_analysis:
    print("\n----------------------------------------")
    print("PRODUCT:", item["product_name"])
    print("SKU:", item["sku"])

    print("MONTHLY SALES:")
    for month in item["months"]:
        month_data = item["monthly_data"][month]
        print(
            month,
            "| Units:", month_data["units"],
            "| Revenue: Rs.", round(month_data["revenue"], 2)
        )

    print("Total Units Sold:", item["total_units"])
    print("Total Recorded Revenue: Rs.", round(item["total_revenue"], 2))
    print("First Month Units:", item["first_units"])
    print("Latest Month Units:", item["latest_units"])
    print("Change:", round(item["change_percent"], 2), "%")
    print("DEMAND STATUS:", item["demand_status"])


# STEP 13: DEMAND OVERVIEW

rising_products = [
    item for item in sales_analysis
    if item["demand_status"] == "RISING"
]
stable_products = [
    item for item in sales_analysis
    if item["demand_status"] == "STABLE"
]
falling_products = [
    item for item in sales_analysis
    if item["demand_status"] == "FALLING"
]

print("\n\n========== DEMAND OVERVIEW ==========")
print("Rising Demand Products:", len(rising_products))
for item in rising_products:
    print("-", item["product_name"])

print("Stable Demand Products:", len(stable_products))
for item in stable_products:
    print("-", item["product_name"])

print("Falling Demand Products:", len(falling_products))
for item in falling_products:
    print("-", item["product_name"])


# STEP 14: COMPLETION

print("\n========================================")
print("       PRICE PULSE ANALYSIS COMPLETE")
print("========================================")
