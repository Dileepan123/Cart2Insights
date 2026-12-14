import os
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

st.set_page_config(page_title="Cart2Insights", layout="wide")
load_dotenv()

# password comes from .env, or is typed in the sidebar
password = os.getenv("DB_PASSWORD") or st.sidebar.text_input("MySQL password", type="password")
if not password:
    st.info("Enter your MySQL password in the sidebar to load the dashboard.")
    st.stop()


@st.cache_resource
def get_engine(db_password):
    url = URL.create(
        "mysql+pymysql", username="root", password=db_password,
        host="localhost", database="cart2insights", query={"charset": "utf8mb4"}
    )
    return create_engine(url)


@st.cache_data
def run_query(sql, year=0):
    with get_engine(password).connect() as conn:
        return pd.read_sql(text(sql), conn, params={"year": year})


# year = 0 means all years
VALID = """o.order_status NOT IN ('canceled', 'unavailable')
           AND (:year = 0 OR YEAR(o.order_purchase_timestamp) = :year)"""
ANY_STATUS = "(:year = 0 OR YEAR(o.order_purchase_timestamp) = :year)"

st.title("Cart2Insights: E-Commerce Performance")
section = st.sidebar.radio("Section", [
    "Business Overview", "Sales Analysis", "Customer Analysis",
    "Seller and Product Analysis", "Delivery Analysis", "Customer Experience"
])
choice = st.sidebar.selectbox("Year", ["All", 2016, 2017, 2018])
year = 0 if choice == "All" else choice
top_n = st.sidebar.slider("Top N", 5, 20, 10)

st.header(section)

# main finding for each section (based on all years, so filters do not change it)
insights = {
    "Business Overview": "About 3% of customers ordered more than once, so keeping customers is a key opportunity.",
    "Sales Analysis": "Revenue grew strongly from 2017 to 2018 but stayed flat during 2018. Plan ahead for November peaks.",
    "Customer Analysis": "Only 2,888 of 94,990 customers are repeat buyers. Follow-up offers could be tested on first-time buyers.",
    "Seller and Product Analysis": "Health and beauty, watches and gifts, and bed, bath and table lead revenue. Keep stock and seller quality high.",
    "Delivery Analysis": "6.77% of delivered orders were late. Delayed routes and sellers should be reviewed.",
    "Customer Experience": "On-time orders average 4.29 stars and delayed orders 2.27. Reducing delays is a priority."
}
st.info("Key insight (all years): " + insights[section])

if section == "Business Overview":
    totals = run_query(f"""
        SELECT SUM(f.order_value) AS revenue, COUNT(*) AS orders,
               COUNT(DISTINCT f.customer_unique_id) AS customers,
               AVG(f.order_value) AS aov
        FROM order_features f JOIN orders o ON f.order_id = o.order_id
        WHERE {VALID}
    """, year).iloc[0]
    sellers = run_query(f"""
        SELECT COUNT(DISTINCT oi.seller_id) AS sellers
        FROM order_items oi JOIN orders o ON oi.order_id = o.order_id
        WHERE {VALID}
    """, year).iloc[0]
    score = run_query(f"""
        SELECT AVG(r.review_score) AS score
        FROM order_reviews r JOIN orders o ON r.order_id = o.order_id
        WHERE {ANY_STATUS}
    """, year).iloc[0]

    a, b, c = st.columns(3)
    a.metric("Total revenue (R$)", f"{totals['revenue']:,.0f}")
    b.metric("Total orders", f"{int(totals['orders']):,}")
    c.metric("Total customers", f"{int(totals['customers']):,}")
    d, e, f = st.columns(3)
    d.metric("Sellers with sales", f"{int(sellers['sellers']):,}")
    e.metric("Average order value (R$)", f"{totals['aov']:,.2f}")
    f.metric("Average review score", f"{score['score']:.2f}")

elif section == "Sales Analysis":
    monthly = run_query(f"""
        SELECT DATE_FORMAT(o.order_purchase_timestamp, '%Y-%m') AS month,
               SUM(f.order_value) AS revenue
        FROM order_features f JOIN orders o ON f.order_id = o.order_id
        WHERE {VALID}
        GROUP BY month ORDER BY month
    """, year)
    st.plotly_chart(px.line(monthly, x="month", y="revenue", markers=True,
                            title="Monthly revenue (first and last months are incomplete)"))

    category = run_query(f"""
        SELECT p.product_category_name_english AS category, SUM(oi.price) AS revenue
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.order_id
        JOIN products p ON oi.product_id = p.product_id
        WHERE {VALID}
        GROUP BY category ORDER BY revenue DESC
    """, year).head(top_n)
    st.plotly_chart(px.bar(category, x="category", y="revenue", title="Revenue by category"))

    products = run_query(f"""
        SELECT oi.product_id, p.product_category_name_english AS category,
               COUNT(*) AS units_sold
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.order_id
        JOIN products p ON oi.product_id = p.product_id
        WHERE {VALID}
        GROUP BY oi.product_id, category ORDER BY units_sold DESC
    """, year).head(top_n)
    st.subheader("Top-selling products")
    st.dataframe(products, hide_index=True)

    location = run_query(f"""
        SELECT c.customer_state AS state, SUM(f.order_value) AS revenue
        FROM order_features f
        JOIN orders o ON f.order_id = o.order_id
        JOIN customers c ON o.customer_id = c.customer_id
        WHERE {VALID}
        GROUP BY state ORDER BY revenue DESC
    """, year).head(top_n)
    st.plotly_chart(px.bar(location, x="state", y="revenue", title="Sales by state"))

elif section == "Customer Analysis":
    customers = run_query(f"""
        SELECT f.customer_unique_id, COUNT(*) AS orders, SUM(f.order_value) AS spending
        FROM order_features f JOIN orders o ON f.order_id = o.order_id
        WHERE {VALID}
        GROUP BY f.customer_unique_id
    """, year)
    states = run_query(f"""
        SELECT c.customer_state AS state, COUNT(DISTINCT c.customer_unique_id) AS customers
        FROM customers c JOIN orders o ON c.customer_id = o.customer_id
        WHERE {VALID}
        GROUP BY state ORDER BY customers DESC
    """, year).head(top_n)
    st.plotly_chart(px.bar(states, x="state", y="customers", title="Customer distribution"))

    customers["type"] = (customers["orders"] > 1).map({True: "Repeat", False: "New / one-time"})
    types = customers["type"].value_counts().reset_index()
    st.plotly_chart(px.pie(types, names="type", values="count", title="Repeat vs new customers"))

    limit = customers["spending"].quantile(0.99)
    st.plotly_chart(px.histogram(customers[customers["spending"] <= limit], x="spending",
                                 nbins=50, title="Customer spending (up to 99th percentile)"))
    st.subheader("Top customers")
    st.dataframe(customers.sort_values("spending", ascending=False).head(top_n), hide_index=True)

elif section == "Seller and Product Analysis":
    sellers = run_query(f"""
        SELECT oi.seller_id, SUM(oi.price) AS revenue,
               COUNT(DISTINCT oi.order_id) AS orders
        FROM order_items oi JOIN orders o ON oi.order_id = o.order_id
        WHERE {VALID}
        GROUP BY oi.seller_id ORDER BY revenue DESC
    """, year)
    ratings = run_query(f"""
        SELECT s.seller_id, AVG(r.review_score) AS avg_score
        FROM (SELECT DISTINCT seller_id, order_id FROM order_items) s
        JOIN orders o ON s.order_id = o.order_id
        JOIN order_reviews r ON o.order_id = r.order_id
        WHERE {ANY_STATUS}
        GROUP BY s.seller_id
    """, year)
    top = sellers.head(top_n).merge(ratings, on="seller_id", how="left")
    st.plotly_chart(px.bar(top, x="seller_id", y="revenue", color="avg_score",
                           title="Top sellers by revenue, coloured by rating"))
    st.dataframe(top, hide_index=True)

    performance = run_query(f"""
        SELECT p.product_category_name_english AS category,
               COUNT(*) AS units_sold, SUM(oi.price) AS revenue,
               AVG(oi.price) AS avg_price
        FROM order_items oi
        JOIN orders o ON oi.order_id = o.order_id
        JOIN products p ON oi.product_id = p.product_id
        WHERE {VALID}
        GROUP BY category ORDER BY revenue DESC
    """, year)
    st.subheader("Category performance")
    st.dataframe(performance, hide_index=True)

elif section == "Delivery Analysis":
    delivery = run_query(f"""
        SELECT c.customer_state AS state, f.delivery_days, f.is_delayed
        FROM order_features f
        JOIN orders o ON f.order_id = o.order_id
        JOIN customers c ON o.customer_id = c.customer_id
        WHERE f.is_delayed IS NOT NULL AND {ANY_STATUS}
    """, year)
    a, b = st.columns(2)
    a.metric("Average delivery time (days)", f"{delivery['delivery_days'].mean():.1f}")
    b.metric("Delayed orders", f"{delivery['is_delayed'].mean() * 100:.2f}%")

    status = delivery["is_delayed"].map({0: "On time", 1: "Delayed"}).value_counts().reset_index()
    st.plotly_chart(px.pie(status, names="is_delayed", values="count", title="On-time vs delayed"))

    by_state = delivery.groupby("state", as_index=False)[["delivery_days", "is_delayed"]].mean()
    by_state["delayed_percent"] = by_state["is_delayed"] * 100
    st.plotly_chart(px.bar(by_state.sort_values("delivery_days", ascending=False),
                           x="state", y="delivery_days", color="delayed_percent",
                           title="Delivery performance by state"))

    scores = run_query(f"""
        SELECT f.delay_days, r.review_score
        FROM order_features f
        JOIN orders o ON f.order_id = o.order_id
        JOIN order_reviews r ON f.order_id = r.order_id
        WHERE f.delay_days IS NOT NULL AND {ANY_STATUS}
    """, year)
    scores["delay_group"] = pd.cut(scores["delay_days"], [-1000, 0, 3, 7, 14, 1000],
                                   labels=["On time", "1-3 days", "4-7 days",
                                           "8-14 days", "15+ days"])
    grouped = scores.groupby("delay_group", observed=True)["review_score"].mean().reset_index()
    st.plotly_chart(px.bar(grouped, x="delay_group", y="review_score",
                           title="Delivery delay vs review score"))

else:
    reviews = run_query(f"""
        SELECT r.review_score, COUNT(*) AS reviews
        FROM order_reviews r JOIN orders o ON r.order_id = o.order_id
        WHERE {ANY_STATUS}
        GROUP BY r.review_score ORDER BY r.review_score
    """, year)
    st.plotly_chart(px.bar(reviews, x="review_score", y="reviews",
                           title="Review score distribution"))

    by_category = run_query(f"""
        SELECT x.category, AVG(r.review_score) AS avg_score, COUNT(*) AS reviews
        FROM (SELECT DISTINCT oi.order_id, p.product_category_name_english AS category
              FROM order_items oi JOIN products p ON oi.product_id = p.product_id) x
        JOIN orders o ON x.order_id = o.order_id
        JOIN order_reviews r ON x.order_id = r.order_id
        WHERE {ANY_STATUS}
        GROUP BY x.category HAVING COUNT(*) >= 100
        ORDER BY avg_score
    """, year).head(top_n)
    st.plotly_chart(px.bar(by_category, x="category", y="avg_score",
                           title="Lowest-rated categories (100+ reviews)"))

    performance = run_query(f"""
        SELECT CASE WHEN f.is_delayed = 1 THEN 'Delayed' ELSE 'On time' END AS delivery,
               AVG(r.review_score) AS avg_score
        FROM order_features f
        JOIN orders o ON f.order_id = o.order_id
        JOIN order_reviews r ON f.order_id = r.order_id
        WHERE f.is_delayed IS NOT NULL AND {ANY_STATUS}
        GROUP BY delivery
    """, year)
    st.plotly_chart(px.bar(performance, x="delivery", y="avg_score",
                           title="Rating vs delivery performance"))
