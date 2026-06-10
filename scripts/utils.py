import duckdb
import pandas as pd

def get_db_connection():
    """Establishes DuckDB connection with S3 credentials."""
    con = duckdb.connect()
    con.execute("""
        CREATE OR REPLACE SECRET local_s3 (
            TYPE S3,
            KEY_ID 'admin',
            SECRET 'password',
            ENDPOINT 'localhost:9000',
            USE_SSL false,
            URL_STYLE 'path',
            REGION 'us-east-1'
        );
    """)
    return con

def load_and_clean_data(s3_path: str) -> pd.DataFrame:
    """Pulls data from MinIO and performs cleaning/feature engineering."""
    con = get_db_connection()

    # 1. Pull Data
    df = con.execute(f"SELECT * FROM read_parquet('{s3_path}')").df()

    # 2. Basic Cleaning
    df['store_location'] = df['store_location'].fillna('Unknown')

    # 3. Smart Imputation (Grouped Median)
    # Added a secondary fillna(0) just in case a group has no median at all
    df['unit_price'] = df.groupby('item_name')['unit_price'].transform(
        lambda x: x.fillna(x.median())
    ).fillna(0)

    # 4. Fix Revenue
    df['total_revenue'] = df['total_revenue'].fillna(df['qty'] * df['unit_price'])

    # 5. Standardize Strings (Merged your lists)
    unlabeled_map = {
        'unknown': 'unlabeled', 'unknown_item': 'unlabeled', 'error': 'unlabeled',
        'UNKNOWN': 'unknown_store', 'Unknown': 'unknown_store', 'ERROR': 'unknown_store'
    }
    # Note: Using a dictionary map is often faster/cleaner than multiple replaces
    df['item_name'] = df['item_name'].replace(['unknown', 'unknown_item', 'error'], 'unlabeled')
    df['store_location'] = df['store_location'].replace(['UNKNOWN', 'Unknown', 'ERROR'], 'unknown_store')

    # 6. Drop specific columns
    drop_cols = ['is_weekend', 'day_of_week', 'is_payment_missing', 'txn_ts', 'txn_id']
    df_final = df.drop(columns=[c for c in drop_cols if c in df.columns])

    return df_final