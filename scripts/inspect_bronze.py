import duckdb
import os
from dotenv import load_dotenv

load_dotenv()

def get_schema(bucket_name, file_name):
    #1. connect
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")

    #2 local cloud config
    con.execute(f"""
        CREATE OR REPLACE SECRET local_s3(
            TYPE S3,
                KEY_ID 'admin',
                SECRET 'password',
                ENDPOINT 'localhost:9000',
                USE_SSL false,
                URL_STYLE 'path',
                REGION 'us-east-1'
                );
""")
    path = f's3://{bucket_name}/{file_name}'
    print(f"\n--- Inspecting: {path} ---")

    # 3. Get coloumn Names and Types
    # DESCRIBE gives name, type, and nullability
    schema = con.execute(f"DESCRIBE SELECT * FROM read_csv_auto('{path}')").df()

    # 4. Get a quick Preview
    preview = con.execute(f"SELECT * FROM read_csv_auto('{path}') LIMIT 5").df()
    return schema, preview

if __name__ == "__main__":
    #change these to match actual bucket and file
    df_schema, df_preview = get_schema("bronze-layer", "dirty_cafe_sales.csv")
    print("\n[COLUMN NAMES & TYPES]")
    print(df_schema[['column_name', 'column_type']])

    print("\n[DATA PREVIEW]")
    print(df_preview)