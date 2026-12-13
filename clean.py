import pandas as pd
import os

raw = "Data/raw/"
cleaned = "Data/cleaned/"

# the zip may have created a sub folder, so find where the csv files are
for folder, subfolders, files in os.walk("Data/raw"):
    if "olist_orders_dataset.csv" in files:
        raw = folder + "/"

os.makedirs(cleaned, exist_ok=True)

# load all files
customers = pd.read_csv(raw + "olist_customers_dataset.csv")
sellers = pd.read_csv(raw + "olist_sellers_dataset.csv")
payments = pd.read_csv(raw + "olist_order_payments_dataset.csv")
orders = pd.read_csv(raw + "olist_orders_dataset.csv")
items = pd.read_csv(raw + "olist_order_items_dataset.csv")
reviews = pd.read_csv(raw + "olist_order_reviews_dataset.csv")
products = pd.read_csv(raw + "olist_products_dataset.csv")
translation = pd.read_csv(raw + "product_category_name_translation.csv", encoding="utf-8-sig")
geo = pd.read_csv(raw + "olist_geolocation_dataset.csv")

# convert date columns from text to datetime
# missing delivery dates stay empty because those orders may not be delivered
date_cols = ["order_purchase_timestamp", "order_approved_at",
             "order_delivered_carrier_date", "order_delivered_customer_date",
             "order_estimated_delivery_date"]
for col in date_cols:
    orders[col] = pd.to_datetime(orders[col])

items["shipping_limit_date"] = pd.to_datetime(items["shipping_limit_date"])
reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"])
reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"])

# fix spelling mistakes in column names
products = products.rename(columns={
    "product_name_lenght": "product_name_length",
    "product_description_lenght": "product_description_length"
})

# fill missing category and add english names
products["product_category_name"] = products["product_category_name"].fillna("unknown")
products = products.merge(translation, on="product_category_name", how="left")
products["product_category_name_english"] = products["product_category_name_english"].fillna(
    products["product_category_name"])

# remove duplicate rows in geolocation
geo = geo.drop_duplicates()

# keep only one row for each zip code
geo = geo.groupby("geolocation_zip_code_prefix", as_index=False).agg({
    "geolocation_lat": "mean",
    "geolocation_lng": "mean",
    "geolocation_city": "first",
    "geolocation_state": "first"
})

# make city names lowercase and state names uppercase
customers["customer_city"] = customers["customer_city"].str.strip().str.lower()
customers["customer_state"] = customers["customer_state"].str.strip().str.upper()
sellers["seller_city"] = sellers["seller_city"].str.strip().str.lower()
sellers["seller_state"] = sellers["seller_state"].str.strip().str.upper()
geo["geolocation_city"] = geo["geolocation_city"].str.strip().str.lower()
geo["geolocation_state"] = geo["geolocation_state"].str.strip().str.upper()

# add categories that are in products but missing from translation
missing = products[~products["product_category_name"].isin(translation["product_category_name"])]
missing = missing[["product_category_name"]].drop_duplicates()
missing["product_category_name_english"] = missing["product_category_name"]
translation = pd.concat([translation, missing], ignore_index=True)

# add zip codes that are in customers or sellers but missing from geolocation
all_zips = pd.concat([customers["customer_zip_code_prefix"],
                      sellers["seller_zip_code_prefix"]]).drop_duplicates()
new_zips = all_zips[~all_zips.isin(geo["geolocation_zip_code_prefix"])]
new_rows = pd.DataFrame({"geolocation_zip_code_prefix": new_zips})
geo = pd.concat([geo, new_rows], ignore_index=True)

# save cleaned files
customers.to_csv(cleaned + "customers.csv", index=False)
sellers.to_csv(cleaned + "sellers.csv", index=False)
payments.to_csv(cleaned + "order_payments.csv", index=False)
orders.to_csv(cleaned + "orders.csv", index=False)
items.to_csv(cleaned + "order_items.csv", index=False)
reviews.to_csv(cleaned + "order_reviews.csv", index=False)
products.to_csv(cleaned + "products.csv", index=False)
translation.to_csv(cleaned + "category_translation.csv", index=False)
geo.to_csv(cleaned + "geolocation.csv", index=False)

print("Cleaning finished.")
