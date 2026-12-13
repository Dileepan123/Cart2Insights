from getpass import getpass
import os
import numpy as np
import pandas as pd
from scipy import stats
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
alpha = 0.05


def decision(p):
    if p < alpha:
        print(f"p-value = {p:.3g} < {alpha}: reject H0")
    else:
        print(f"p-value = {p:.3g} >= {alpha}: fail to reject H0")


# ---------- 1. T-TEST: delivery delay and review score ----------
print("\n===== T-TEST =====")
print("H0: delayed orders do not have lower review scores than on-time orders")
print("H1: delayed orders have lower review scores")

data = pd.read_sql("""
    SELECT f.order_id, f.is_delayed, AVG(r.review_score) AS review_score
    FROM order_features f
    JOIN order_reviews r ON f.order_id = r.order_id
    WHERE f.is_delayed IS NOT NULL
    GROUP BY f.order_id, f.is_delayed
""", engine)

delayed = data[data["is_delayed"] == 1]["review_score"].astype(float)
on_time = data[data["is_delayed"] == 0]["review_score"].astype(float)

print("Orders (delayed, on time):", len(delayed), len(on_time))
print("Mean score (delayed, on time):", round(delayed.mean(), 2), round(on_time.mean(), 2))

# assumption checks
print("Skewness (delayed, on time):", round(delayed.skew(), 2), round(on_time.skew(), 2))
print("Levene p-value (equal variance):", f"{stats.levene(delayed, on_time).pvalue:.3g}")

# Welch's t-test does not need equal variances
t = stats.ttest_ind(delayed, on_time, equal_var=False, alternative="less")
print("t statistic:", round(t.statistic, 2))
decision(t.pvalue)

pooled_std = np.sqrt((delayed.var() + on_time.var()) / 2)
print("Effect size (Cohen's d):", round((delayed.mean() - on_time.mean()) / pooled_std, 2))

# review scores are not normal, so confirm with a non-parametric test
u = stats.mannwhitneyu(delayed, on_time, alternative="less")
print("Mann-Whitney p-value:", f"{u.pvalue:.3g}")


# ---------- 2. ANOVA: product category and order value ----------
print("\n===== ANOVA =====")
print("H0: mean order value is the same in all top 10 categories")
print("H1: at least one category has a different mean order value")

# only orders with one category, so each order is counted in one group
data = pd.read_sql("""
    SELECT oi.order_id,
           MIN(p.product_category_name_english) AS category,
           SUM(oi.price) AS order_value
    FROM order_items oi
    JOIN products p ON oi.product_id = p.product_id
    JOIN orders o ON oi.order_id = o.order_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY oi.order_id
    HAVING COUNT(DISTINCT p.product_category_name_english) = 1
""", engine)

top = data["category"].value_counts().head(10).index
data = data[data["category"].isin(top)]
data["order_value"] = data["order_value"].astype(float)
groups = [g["order_value"] for _, g in data.groupby("category")]

print(data.groupby("category")["order_value"].agg(["count", "mean", "median"]).round(2))

# assumption checks
print("Skewness of order value:", round(data["order_value"].skew(), 2))
print("Levene p-value (equal variance):", f"{stats.levene(*groups).pvalue:.3g}")

f = stats.f_oneway(*groups)
print("F statistic:", round(f.statistic, 2))
decision(f.pvalue)

overall = data["order_value"].mean()
between = sum(len(g) * (g.mean() - overall) ** 2 for g in groups)
total = ((data["order_value"] - overall) ** 2).sum()
print("Effect size (eta squared):", round(between / total, 3))

# order values are skewed, so confirm with a non-parametric test
print("Kruskal-Wallis p-value:", f"{stats.kruskal(*groups).pvalue:.3g}")


# ---------- 3. CHI-SQUARE: payment method and order status ----------
print("\n===== CHI-SQUARE =====")
print("H0: payment method and order status are independent")
print("H1: payment method and order status are associated")

data = pd.read_sql("""
    SELECT o.order_id, o.order_status, p.payment_type, p.payment_value
    FROM orders o
    JOIN order_payments p ON o.order_id = p.order_id
    WHERE p.payment_type <> 'not_defined'
""", engine)

# some orders use several methods, so keep the one that paid the most
data = data.sort_values("payment_value", ascending=False).drop_duplicates("order_id")

# group rare statuses so the expected counts are not too small
data["status_group"] = "in progress"
data.loc[data["order_status"] == "delivered", "status_group"] = "delivered"
data.loc[data["order_status"].isin(["canceled", "unavailable"]), "status_group"] = "failed"

table = pd.crosstab(data["payment_type"], data["status_group"])
print(table)

chi2, p, dof, expected = stats.chi2_contingency(table)
print("Smallest expected count (should be 5 or more):", round(expected.min(), 2))
print("Chi-square:", round(chi2, 2), "| degrees of freedom:", dof)
decision(p)

cramers_v = np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1)))
print("Effect size (Cramer's V):", round(cramers_v, 3))

print("\nPercentage of each status by payment method:")
print((pd.crosstab(data["payment_type"], data["status_group"], normalize="index") * 100).round(2))
