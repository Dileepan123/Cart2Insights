from pathlib import Path
import pandas as pd

for file in sorted(Path("data/raw").rglob("*.csv")):
    df = pd.read_csv(file)
    print(f"\n=== {file.name} | rows, columns: {df.shape}")
    print(df.dtypes.to_string())
    missing = df.isnull().sum()
    print("Missing:", missing[missing > 0].to_dict())
    print("Duplicate rows:", df.duplicated().sum())