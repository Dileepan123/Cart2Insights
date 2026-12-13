from getpass import getpass
import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# read the password from the .env file so it is not written in the code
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

# parent tables come first because child tables depend on them
tables = {
    "category_translation": """
        product_category_name VARCHAR(100) PRIMARY KEY,
        product_category_name_english VARCHAR(100)
    """,
    "geolocation": """
        geolocation_zip_code_prefix INT PRIMARY KEY,
        geolocation_lat DOUBLE,
        geolocation_lng DOUBLE,
        geolocation_city VARCHAR(100),
        geolocation_state VARCHAR(5)
    """,
    "customers": """
        customer_id VARCHAR(50) PRIMARY KEY,
        customer_unique_id VARCHAR(50),
        customer_zip_code_prefix INT,
        customer_city VARCHAR(100),
        customer_state VARCHAR(5),
        FOREIGN KEY (customer_zip_code_prefix)
            REFERENCES geolocation(geolocation_zip_code_prefix)
    """,
    "sellers": """
        seller_id VARCHAR(50) PRIMARY KEY,
        seller_zip_code_prefix INT,
        seller_city VARCHAR(100),
        seller_state VARCHAR(5),
        FOREIGN KEY (seller_zip_code_prefix)
            REFERENCES geolocation(geolocation_zip_code_prefix)
    """,
    "products": """
        product_id VARCHAR(50) PRIMARY KEY,
        product_category_name VARCHAR(100),
        product_name_length INT,
        product_description_length INT,
        product_photos_qty INT,
        product_weight_g DOUBLE,
        product_length_cm DOUBLE,
        product_height_cm DOUBLE,
        product_width_cm DOUBLE,
        product_category_name_english VARCHAR(100),
        FOREIGN KEY (product_category_name)
            REFERENCES category_translation(product_category_name)
    """,
    "orders": """
        order_id VARCHAR(50) PRIMARY KEY,
        customer_id VARCHAR(50),
        order_status VARCHAR(20),
        order_purchase_timestamp DATETIME,
        order_approved_at DATETIME,
        order_delivered_carrier_date DATETIME,
        order_delivered_customer_date DATETIME,
        order_estimated_delivery_date DATETIME,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    """,
    "order_items": """
        order_id VARCHAR(50),
        order_item_id INT,
        product_id VARCHAR(50),
        seller_id VARCHAR(50),
        shipping_limit_date DATETIME,
        price DECIMAL(10,2),
        freight_value DECIMAL(10,2),
        PRIMARY KEY (order_id, order_item_id),
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id),
        FOREIGN KEY (seller_id) REFERENCES sellers(seller_id)
    """,
    "order_payments": """
        order_id VARCHAR(50),
        payment_sequential INT,
        payment_type VARCHAR(30),
        payment_installments INT,
        payment_value DECIMAL(10,2),
        PRIMARY KEY (order_id, payment_sequential),
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
    """,
    "order_reviews": """
        review_id VARCHAR(50),
        order_id VARCHAR(50),
        review_score INT,
        review_comment_title TEXT,
        review_comment_message TEXT,
        review_creation_date DATETIME,
        review_answer_timestamp DATETIME,
        PRIMARY KEY (review_id, order_id),
        FOREIGN KEY (order_id) REFERENCES orders(order_id)
    """
}

# delete old project tables (child tables first) so the script can be run again
with engine.begin() as conn:
    for name in reversed(list(tables)):
        conn.execute(text(f"DROP TABLE IF EXISTS {name}"))

    for name, columns in tables.items():
        conn.execute(text(f"CREATE TABLE {name} ({columns}) DEFAULT CHARSET=utf8mb4"))

# load the cleaned data and check the row counts
for name in tables:
    df = pd.read_csv(f"Data/cleaned/{name}.csv")
    df.to_sql(name, engine, if_exists="append", index=False, chunksize=5000)

    with engine.connect() as conn:
        count = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
    print(name, "| csv rows:", len(df), "| mysql rows:", count)

print("Data loaded successfully.")

