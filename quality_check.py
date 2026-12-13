from pathlib import Path
import pandas as pd

CLEANED = Path("Data/cleaned")


def load(name):
    return pd.read_csv(CLEANED / f"{name}.csv")


# 1. Primary key uniqueness
keys = {
    "customers": ["customer_id"],
    "orders": ["order_id"],
    "order_items": ["order_id", "order_item_id"],
    "order_payments": ["order_id", "payment_sequential"],
    "order_reviews": ["review_id", "order_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "category_translation": ["product_category_name"],
    "geolocation": ["geolocation_zip_code_prefix"],
}
tables = {name: load(name) for name in keys}

print("--- Duplicate primary keys ---")
for name, key in keys.items():
    print(name, key, tables[name].duplicated(subset=key).sum())

# 2. Foreign keys: child values that have no matching parent
links = [
    ("orders", "customer_id", "customers", "customer_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("order_items", "seller_id", "sellers", "seller_id"),
    ("order_payments", "order_id", "orders", "order_id"),
    ("order_reviews", "order_id", "orders", "order_id"),
    ("products", "product_category_name",
     "category_translation", "product_category_name"),
    ("customers", "customer_zip_code_prefix",
     "geolocation", "geolocation_zip_code_prefix"),
    ("sellers", "seller_zip_code_prefix",
     "geolocation", "geolocation_zip_code_prefix"),
]

print("\n--- Rows with no matching parent ---")
for child, child_col, parent, parent_col in links:
    orphans = ~tables[child][child_col].isin(tables[parent][parent_col])
    print(f"{child}.{child_col} -> {parent}: {orphans.sum()}")

# 3. Invalid values
orders = tables["orders"]
items = tables["order_items"]
payments = tables["order_payments"]
reviews = tables["order_reviews"]

delivered = pd.to_datetime(orders["order_delivered_customer_date"])
purchased = pd.to_datetime(orders["order_purchase_timestamp"])

print("\n--- Invalid values ---")
print("Price <= 0:", (items["price"] <= 0).sum())
print("Negative freight:", (items["freight_value"] < 0).sum())
print("Payment value <= 0:", (payments["payment_value"] <= 0).sum())
print("Review score outside 1-5:", (~reviews["review_score"].between(1, 5)).sum())
print("Delivered before purchase:", (delivered < purchased).sum())
print("Status delivered but no delivery date:",
      ((orders["order_status"] == "delivered") & delivered.isna()).sum())

# 4. Outliers using the IQR rule (reported, not removed)
print("\n--- Possible outliers ---")
for label, values in [("price", items["price"]),
                      ("freight_value", items["freight_value"]),
                      ("payment_value", payments["payment_value"])]:
    q1, q3 = values.quantile([0.25, 0.75])
    iqr = q3 - q1
    outliers = (values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)
    print(label, outliers.sum())
