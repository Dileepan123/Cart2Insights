from getpass import getpass
import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

load_dotenv()

url = URL.create(
    "mysql+pymysql",
    username="root",
    password=os.getenv("DB_PASSWORD") or getpass("Enter MySQL password: "),
    host="localhost",
    database="cart2insights",
    query={"charset": "utf8mb4"}
)
engine = create_engine(url)

# read the tables we need from MySQL
orders = pd.read_sql("SELECT * FROM orders", engine)
items = pd.read_sql("SELECT * FROM order_items", engine)
customers = pd.read_sql("SELECT customer_id, customer_unique_id FROM customers", engine)

# ---------- order features ----------
# one order can have many items, so add them up first
items["item_total"] = items["price"] + items["freight_value"]
order_value = items.groupby("order_id", as_index=False)["item_total"].sum()
order_value = order_value.rename(columns={"item_total": "order_value"})

order_features = orders.merge(customers, on="customer_id", how="left")
order_features = order_features.merge(order_value, on="order_id", how="left")

purchased = order_features["order_purchase_timestamp"]
delivered = order_features["order_delivered_customer_date"]
estimated = order_features["order_estimated_delivery_date"]

# days taken to deliver
order_features["delivery_days"] = (delivered - purchased).dt.days

# positive means late, negative means early (compare dates, not time)
order_features["delay_days"] = (delivered.dt.normalize() - estimated.dt.normalize()).dt.days

# 1 = delayed, 0 = on time, empty = no delivery date
order_features["is_delayed"] = (order_features["delay_days"] > 0).astype(int)
order_features["is_delayed"] = order_features["is_delayed"].where(delivered.notna())

order_features = order_features[[
    "order_id", "customer_unique_id", "order_status", "order_purchase_timestamp",
    "order_value", "delivery_days", "delay_days", "is_delayed"
]]

# cancelled and unavailable orders are not counted as sales
valid = order_features[~order_features["order_status"].isin(["canceled", "unavailable"])]

# ---------- customer features ----------
# customer_unique_id identifies the person, customer_id changes for every order
customer_features = valid.groupby("customer_unique_id", as_index=False).agg(
    order_count=("order_id", "count"),
    total_spending=("order_value", "sum"),
    avg_order_value=("order_value", "mean")
)
customer_features["is_repeat"] = (customer_features["order_count"] > 1).astype(int)

# ---------- seller features ----------
valid_items = items[items["order_id"].isin(valid["order_id"])]
seller_features = valid_items.groupby("seller_id", as_index=False).agg(
    seller_revenue=("price", "sum"),
    seller_order_count=("order_id", "nunique")
)

# ---------- save to MySQL ----------
order_features.to_sql("order_features", engine, if_exists="replace", index=False, chunksize=5000)
customer_features.to_sql("customer_features", engine, if_exists="replace", index=False, chunksize=5000)
seller_features.to_sql("seller_features", engine, if_exists="replace", index=False, chunksize=5000)

# ---------- quick summary ----------
print("Orders:", len(order_features))
print("Average delivery days:", round(order_features["delivery_days"].mean(), 2))
print("Delayed orders (%):", round(order_features["is_delayed"].mean() * 100, 2))
print("Customers:", len(customer_features))
print("Repeat customers:", customer_features["is_repeat"].sum())
print("Average order value:", round(valid["order_value"].mean(), 2))
print("Sellers with sales:", len(seller_features))
print("Feature engineering finished.")
