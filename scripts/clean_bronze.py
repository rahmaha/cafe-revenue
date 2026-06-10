import duckdb
import os
from dotenv import load_dotenv

load_dotenv()

con = duckdb.connect()
con.execute("INSTALL httpfs; LOAD httpfs;")
con.execute(f"""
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

# --- THE CLEANING PIPELINE ---
# We wrap names in " " because they have spaces.
# We use TRY_CAST because 'dirty' data often has "ERROR" or "UNKNOWN" in number columns.
cleaning_query = """
    SELECT
        "Transaction ID" as txn_id,              -- Rename to 'snake_case' (industry standard)
        COALESCE(TRIM(LOWER("Item")), 'unknown_item') as item_name,         -- Fix " Coffee" or "COFFEE"

        COALESCE(TRY_CAST("Quantity" AS INTEGER), 0) as qty,   -- If it says "UNKNOWN", this becomes NULL

        --Filtering: If we dont have price, the row is useless for training
        TRY_CAST("Price Per Unit" AS DOUBLE) as unit_price,

        -- Business Logic: If Total Spent is missing, calculate it!
        COALESCE(
            TRY_CAST("Total Spent" AS DOUBLE),
            (TRY_CAST("Quantity" AS INTEGER) * TRY_CAST("Price Per Unit" AS DOUBLE))
        ) as total_revenue,

        --Flagging: Tell the model 'this data was missing'
        CASE WHEN "Payment Method" IS NULL THEN 1 ELSE 0 END as is_payment_missing,
        "Location" as store_location,

        -- Standardize the Date (Industry data often has weird date formats)
        try_strptime("Transaction Date", '%Y-%m-%d')::TIMESTAMP as txn_ts

    FROM read_csv_auto('s3://bronze-layer/dirty_cafe_sales.csv')
    WHERE "Price Per Unit" IS NOT NULL  -- Drop rows where we can't calculate revenue
"""

# Save as PARQUET (The 'Silver' Layer)
output_path = "s3://bronze-layer/cafe_sales_clean.parquet"
con.execute(f"COPY ({cleaning_query}) TO '{output_path}' (FORMAT PARQUET);")

print(f"✅ Cleaned data saved to: {output_path}")