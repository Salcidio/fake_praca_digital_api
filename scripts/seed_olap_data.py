import os
import random
import uuid
from datetime import datetime, timedelta, timezone
from pymongo import MongoClient

# Database URL from env or fallback
DATABASE_URL = "mongodb+srv://ganilsong87:Ganilson123@cluster0.efzb4.mongodb.net/pracadigital?retryWrites=true&w=majority&appName=Cluster0"

def get_random_date_in_past_days(days=60):
    """Generates a random datetime in the past N days."""
    random_days = random.uniform(0, days)
    past_date = datetime.now(timezone.utc) - timedelta(days=random_days)
    return past_date

def seed_data():
    print("Connecting to MongoDB...")
    client = MongoClient(DATABASE_URL)
    db = client.get_default_database()
    print(f"Connected to database: {db.name}")

    # Configuration params
    USER_ID = "698c95780366028a14f88bf0"
    BENCH_ID = "698c9c560366028a14f88bf9"
    GENDER = "masculinee"
    AGE = 28

    # Fetch product IDs from database
    print("Fetching products from 'products' collection...")
    products = list(db["products"].find({}, {"id": 1, "_id": 1}))
    product_ids = []
    for p in products:
        if "id" in p and p["id"]:
            product_ids.append(str(p["id"]))
        else:
            product_ids.append(str(p["_id"]))

    if not product_ids:
        print("No products found in 'products' collection. Using dummy product IDs.")
        product_ids = ["prod_dummy_apple_watch", "prod_dummy_macbook", "prod_dummy_iphone_15", "prod_dummy_airpods"]
    else:
        print(f"Found {len(product_ids)} products to use for seeding.")

    # 1. bench_statistics
    print("Seeding bench_statistics...")
    bench_stats = []
    for _ in range(80):
        bench_stats.append({
            "user_id": USER_ID,
            "bench_id": BENCH_ID,
            "timestamp": get_random_date_in_past_days()
        })
    db["bench_statistics"].insert_many(bench_stats)
    print(f"Seeded {len(bench_stats)} records in bench_statistics.")

    # 2. bench_statistics_purchases
    print("Seeding bench_statistics_purchases...")
    bench_purchases = []
    order_ids = []
    for _ in range(35):
        order_id = f"ord_{uuid.uuid4().hex[:12]}"
        order_ids.append(order_id)
        bench_purchases.append({
            "user_id": USER_ID,
            "order_id": order_id,
            "bench_id": BENCH_ID,
            "time": get_random_date_in_past_days()
        })
    db["bench_statistics_purchases"].insert_many(bench_purchases)
    print(f"Seeded {len(bench_purchases)} records in bench_statistics_purchases.")

    # 3. bench_statistics_interactions_ratings
    print("Seeding bench_statistics_interactions_ratings...")
    bench_ratings = []
    for _ in range(25):
        bench_ratings.append({
            "rating_id": f"rat_{uuid.uuid4().hex[:12]}",
            "bench_id": BENCH_ID,
            "user_id": USER_ID,
            "rating": random.choice([3, 4, 5]),
            "time": get_random_date_in_past_days()
        })
    db["bench_statistics_interactions_ratings"].insert_many(bench_ratings)
    print(f"Seeded {len(bench_ratings)} records in bench_statistics_interactions_ratings.")

    # 4. bench_statistics_interactions_comments
    print("Seeding bench_statistics_interactions_comments...")
    bench_comments = []
    for _ in range(20):
        bench_comments.append({
            "comment_id": f"cmt_{uuid.uuid4().hex[:12]}",
            "user_id": USER_ID,
            "product_id": random.choice(product_ids),
            "time": get_random_date_in_past_days()
        })
    db["bench_statistics_interactions_comments"].insert_many(bench_comments)
    print(f"Seeded {len(bench_comments)} records in bench_statistics_interactions_comments.")

    # 5. bench_statistics_affiliates
    print("Seeding bench_statistics_affiliates...")
    bench_affiliates = []
    for _ in range(15):
        bench_affiliates.append({
            "user_id": USER_ID,
            "bench_id": BENCH_ID,
            "time": get_random_date_in_past_days()
        })
    db["bench_statistics_affiliates"].insert_many(bench_affiliates)
    print(f"Seeded {len(bench_affiliates)} records in bench_statistics_affiliates.")

    # 6. bench_global_orders
    print("Seeding bench_global_orders...")
    global_orders = []
    for order_id in order_ids:
        global_orders.append({
            "address_id": f"addr_{uuid.uuid4().hex[:8]}",
            "order_id": order_id,
            "user_id": USER_ID,
            "time": get_random_date_in_past_days()
        })
    db["bench_global_orders"].insert_many(global_orders)
    print(f"Seeded {len(global_orders)} records in bench_global_orders.")

    # 7. bench_statistics_order_pattern
    print("Seeding bench_statistics_order_pattern...")
    order_patterns = []
    for order_id in order_ids:
        order_patterns.append({
            "order_id": order_id,
            "gender": GENDER,
            "age": AGE,
            "user_id": USER_ID,
            "time": get_random_date_in_past_days()
        })
    db["bench_statistics_order_pattern"].insert_many(order_patterns)
    print(f"Seeded {len(order_patterns)} records in bench_statistics_order_pattern.")

    # 8. bench_statistics_product_views
    print("Seeding bench_statistics_product_views...")
    product_views = []
    for _ in range(120):
        product_views.append({
            "product_id": random.choice(product_ids),
            "bench_id": BENCH_ID,
            "user_id": USER_ID,
            "time": get_random_date_in_past_days()
        })
    db["bench_statistics_product_views"].insert_many(product_views)
    print(f"Seeded {len(product_views)} records in bench_statistics_product_views.")

    # 9. product_statistics_stars
    print("Seeding product_statistics_stars...")
    prod_stars = []
    for _ in range(30):
        prod_stars.append({
            "user_id": USER_ID,
            "product_id": random.choice(product_ids),
            "bench_id": BENCH_ID,
            "time": get_random_date_in_past_days()
        })
    db["product_statistics_stars"].insert_many(prod_stars)
    print(f"Seeded {len(prod_stars)} records in product_statistics_stars.")

    # 10. product_statistics_purchases
    print("Seeding product_statistics_purchases...")
    prod_purchases = []
    for order_id in order_ids[:25]: # Use a subset of orders
        prod_purchases.append({
            "user_id": USER_ID,
            "order_id": order_id,
            "product_id": random.choice(product_ids),
            "quantity": random.choice([1, 2, 3]),
            "time": get_random_date_in_past_days()
        })
    db["product_statistics_purchases"].insert_many(prod_purchases)
    print(f"Seeded {len(prod_purchases)} records in product_statistics_purchases.")

    # 11. product_statistics_ratings
    print("Seeding product_statistics_ratings...")
    prod_ratings = []
    for _ in range(20):
        prod_ratings.append({
            "productEvaluation_id": f"eval_{uuid.uuid4().hex[:12]}",
            "product_id": random.choice(product_ids),
            "user_id": USER_ID,
            "time": get_random_date_in_past_days()
        })
    db["product_statistics_ratings"].insert_many(prod_ratings)
    print(f"Seeded {len(prod_ratings)} records in product_statistics_ratings.")

    # 12. product_statistics_purchases_summary
    print("Seeding product_statistics_purchases_summary...")
    prod_summaries = []
    for order_id in order_ids:
        prod_summaries.append({
            "order_id": order_id,
            "user_id": USER_ID,
            "first_purchase_time": get_random_date_in_past_days()
        })
    db["product_statistics_purchases_summary"].insert_many(prod_summaries)
    print(f"Seeded {len(prod_summaries)} records in product_statistics_purchases_summary.")

    # 13. product_statistics_users_reached
    print("Seeding product_statistics_users_reached...")
    users_reached = []
    for _ in range(95):
        users_reached.append({
            "product_id": random.choice(product_ids),
            "user_id": USER_ID,
            "bench_id": BENCH_ID,
            "time": get_random_date_in_past_days()
        })
    db["product_statistics_users_reached"].insert_many(users_reached)
    print(f"Seeded {len(users_reached)} records in product_statistics_users_reached.")

    print("\nDatabase seeding completed successfully!")

if __name__ == "__main__":
    seed_data()
