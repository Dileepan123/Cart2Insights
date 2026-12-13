from getpass import getpass
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # save charts as images without opening windows
import matplotlib.pyplot as plt
import seaborn as sns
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
os.makedirs("charts", exist_ok=True)


def save_chart(name):
    plt.tight_layout()
    plt.savefig(f"charts/{name}.png", dpi=150)
    plt.close()


# bring the data from SQL into Python
orders = pd.read_sql("SELECT * FROM order_features", engine)
reviews = pd.read_sql("""
    SELECT order_id, AVG(review_score) AS review_score
    FROM order_reviews
    GROUP BY order_id
""", engine)
categories = pd.read_sql("""
    SELECT p.product_category_name_english AS category, SUM(oi.price) AS revenue
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY p.product_category_name_english
    ORDER BY revenue DESC
    LIMIT 10
""", engine)

data = orders.merge(reviews, on="order_id", how="left")
valid = data[~data["order_status"].isin(["canceled", "unavailable"])]

# 1. univariate: review scores
reviews_count = pd.read_sql("SELECT review_score FROM order_reviews", engine)
sns.countplot(data=reviews_count, x="review_score")
plt.title("Review score distribution")
save_chart("1_review_scores")

# 2. distribution: order value (top 1% hidden so the chart is readable)
limit = valid["order_value"].quantile(0.99)
sns.histplot(valid[valid["order_value"] <= limit]["order_value"], bins=50)
plt.title("Order value distribution (up to 99th percentile)")
save_chart("2_order_value")

# 3. trend: monthly revenue (months with very few orders are incomplete)
month = valid["order_purchase_timestamp"].dt.to_period("M").astype(str)
monthly = valid.groupby(month).agg(revenue=("order_value", "sum"), orders=("order_id", "count"))
monthly = monthly[monthly["orders"] >= 500]
plt.figure(figsize=(10, 5))
plt.plot(monthly.index, monthly["revenue"], marker="o")
plt.xticks(rotation=60)
plt.ylabel("Revenue")
plt.title("Monthly revenue")
save_chart("3_monthly_revenue")

# 4. bivariate: top categories by revenue
plt.figure(figsize=(9, 5))
sns.barplot(data=categories, x="revenue", y="category")
plt.title("Top 10 categories by revenue")
save_chart("4_top_categories")

# 5. bivariate: delay and review score
delay_review = data.dropna(subset=["is_delayed", "review_score"])
average = delay_review.groupby("is_delayed")["review_score"].mean()
plt.bar(["On time", "Delayed"], [average[0], average[1]])
plt.ylabel("Average review score")
plt.title("Review score: on time vs delayed")
save_chart("5_delay_vs_review")

# 6. multivariate and correlation
numbers = data[["order_value", "delivery_days", "delay_days", "review_score"]]
correlation = numbers.corr()
sns.heatmap(correlation, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1)
plt.title("Correlation between order features")
save_chart("6_correlation")

# print the numbers so we can write insights
print("\nMonthly revenue:")
print(monthly.round(0))
print("\nTop categories:")
print(categories.to_string(index=False))
print("\nAverage review score (0 = on time, 1 = delayed):")
print(average.round(2))
print("\nCorrelation:")
print(correlation.round(2))
print("\nEDA finished. Charts are saved in the charts folder.")
