# Cart2Insights: Decoding E-Commerce Performance

## Objective
Analyse e-commerce data to understand sales, customers, sellers, delivery performance and customer satisfaction, and turn the findings into business actions.

## Dataset
Olist Brazilian e-commerce data: 9 related CSV files. Money values are in Brazilian reais (R$). See [DATA_DICTIONARY.md](DATA_DICTIONARY.md). The data files are not uploaded to this repository.

## Tools
Python, Pandas, MySQL, SQLAlchemy, Matplotlib, Seaborn, SciPy, Streamlit, Plotly, Git

## Project files
| File | Purpose |
|---|---|
| `check.py` | First look at the raw data |
| `clean.py` | Data cleaning |
| `quality_check.py` | Primary keys, relationships, invalid values, outliers |
| `load_to_mysql.py` | Create tables with keys and load data |
| `features.py` | Feature engineering |
| `eda.py` | Exploratory analysis (charts in `charts/`) |
| `stats_tests.py` | T-test, ANOVA, chi-square |
| `business_queries.sql` | SQL business analysis |
| `streamlit/app.py` | Interactive dashboard |

## How to run
1. Create and activate a virtual environment, then run `pip install -r requirements.txt`.
2. Unzip the dataset into `Data/raw/`.
3. In MySQL, run `CREATE DATABASE cart2insights;`.
4. Optionally create a `.env` file containing `DB_PASSWORD=your_password`. The scripts and dashboard use the `root` user on `localhost`.
5. Run in order:
```
python clean.py
python quality_check.py
python load_to_mysql.py
python features.py
python eda.py
python stats_tests.py
streamlit run streamlit/app.py
```

## Data cleaning
- Converted date columns from text to date types.
- Kept missing delivery dates and review comments empty.
- Labelled missing product categories as `unknown`.
- Removed duplicate geolocation rows and kept one row per zip code prefix.
- Added missing categories and zip codes to the parent tables so foreign keys work.
- Outliers were reported but not removed.

## Key findings
| Area | Finding |
|---|---|
| Delivery | Average delivery time is 12.09 days; 6.77% of delivered orders were late |
| Satisfaction | On-time orders average 4.29 stars, delayed orders 2.27 |
| Customers | 2,888 of 94,990 customers (about 3%) ordered more than once |
| Sales | Average order value is R$160.24 including freight |
| Trend | January to August 2018 revenue was about 140% higher than the same months of 2017, but flat during 2018 |
| Categories | Health and beauty, watches and gifts, and bed, bath and table lead revenue |

## Statistical tests (significance level 0.05)
| Test | Result | Effect size | Conclusion |
|---|---|---|---|
| Welch's t-test (delay and review score) | p < 0.001 | d = -1.47 | Delayed orders score much lower |
| One-way ANOVA (top 10 categories and order value) | p < 0.001 | eta squared = 0.031 | Significant but small difference |
| Chi-square (payment method and order status) | p < 0.001 | Cramer's V = 0.028 | Significant but negligible association |

Limitations: review scores and order values are skewed and group variances are unequal. Mann-Whitney and Kruskal-Wallis tests gave the same decisions. These results show associations, not proof of cause.

## Recommendations
1. **Reduce late deliveries:** review delayed routes and sellers, and warn customers early.
2. **Improve retention:** test follow-up offers for first-time buyers.
3. **Raise order value:** try bundles in low-value categories such as telephony.
4. **Protect leading categories:** keep stock and seller quality high.
5. **Prepare for peaks:** plan capacity before November, which saw a sharp rise in 2017.
6. **Check voucher orders:** they fail more often (3.6%) than credit card orders (1.2%).
