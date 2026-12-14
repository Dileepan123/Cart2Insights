# Data Dictionary

PK = primary key, FK = foreign key.

## customers
| Column | Meaning |
|---|---|
| customer_id (PK) | ID created for each order's customer record |
| customer_unique_id | Identifies the actual customer |
| customer_zip_code_prefix (FK) | First digits of the zip code |
| customer_city, customer_state | Customer location |

## orders
| Column | Meaning |
|---|---|
| order_id (PK) | Order ID |
| customer_id (FK) | Links to customers |
| order_status | Delivered, shipped, canceled and so on |
| order_purchase_timestamp | When the order was placed |
| order_approved_at | When payment was approved |
| order_delivered_carrier_date | When it was handed to the carrier |
| order_delivered_customer_date | When the customer received it |
| order_estimated_delivery_date | Promised delivery date |

## order_items
| Column | Meaning |
|---|---|
| order_id (PK, FK), order_item_id (PK) | Item number within an order |
| product_id (FK), seller_id (FK) | Product and seller |
| shipping_limit_date | Seller's deadline to ship |
| price, freight_value | Item price and shipping charge |

## order_payments
| Column | Meaning |
|---|---|
| order_id (PK, FK), payment_sequential (PK) | Payment number within an order |
| payment_type | Credit card, boleto, voucher, debit card |
| payment_installments | Number of instalments |
| payment_value | Amount paid |

## order_reviews
| Column | Meaning |
|---|---|
| review_id (PK), order_id (PK, FK) | Review of an order |
| review_score | Rating from 1 to 5 |
| review_comment_title, review_comment_message | Optional written review |
| review_creation_date, review_answer_timestamp | Survey sent and answered dates |

## products
| Column | Meaning |
|---|---|
| product_id (PK) | Product ID |
| product_category_name (FK) | Category in Portuguese |
| product_category_name_english | Category in English |
| product_name_length, product_description_length | Number of characters |
| product_photos_qty | Number of photos |
| product_weight_g | Weight in grams |
| product_length_cm, product_height_cm, product_width_cm | Size in centimetres |

## sellers
| Column | Meaning |
|---|---|
| seller_id (PK) | Seller ID |
| seller_zip_code_prefix (FK) | First digits of the zip code |
| seller_city, seller_state | Seller location |

## category_translation
| Column | Meaning |
|---|---|
| product_category_name (PK) | Portuguese name |
| product_category_name_english | English name |

## geolocation
| Column | Meaning |
|---|---|
| geolocation_zip_code_prefix (PK) | Zip code prefix |
| geolocation_lat, geolocation_lng | Average coordinates |
| geolocation_city, geolocation_state | Location |

## Engineered tables
| Table | Columns |
|---|---|
| order_features | order_value (price plus freight), delivery_days, delay_days, is_delayed |
| customer_features | order_count, total_spending, avg_order_value, is_repeat |
| seller_features | seller_revenue (price only), seller_order_count |
