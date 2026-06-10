import pickle
import numpy as np
import pandas as pd
import mlflow
import os
import boto3
from io import BytesIO
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction import DictVectorizer
from sklearn.metrics import r2_score, mean_squared_error
from xgboost import XGBRegressor

def load_data_from_minio():
    """load dataset from MinIO"""
    bucket = os.getenv('bronze_bucket', 'bronze-layer')
    key = os.getenv('bronze_key', 'cafe_sales_clean.parquet')

    s3_endpoint = os.getenv("S3_ENDPOINT", "http://localhost:9000")
    access_key = os.getenv("AWS_ACCESS_KEY_ID", "admin")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY", "password")

    s3 = boto3.client(
        "s3",
        endpoint_url=s3_endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
    )

    obj = s3.get_object(Bucket=bucket, Key=key)
    data = obj["Body"].read()

    return pd.read_parquet(BytesIO(data))


def prepare_features(df: pd.DataFrame, is_training: bool = True, dv=None):
    """
    Clean data, validate numeric fields, handle unknown categories,
    and return features + target safely for XGBoost.
    """

    df = df.copy()

    # =============================
    # 1. VALIDATE REQUIRED COLUMNS
    # =============================
    required_cols = ['item_name', 'store_location', 'qty', 'unit_price', 'total_revenue']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")

    # =============================
    # 2. CLEAN CATEGORICAL COLUMNS
    # =============================
    junk_names = ['unknown', 'unknown_item', 'error']
    df['item_name'] = df['item_name'].replace(junk_names, 'unlabeled')

    df['store_location'] = (
        df['store_location']
        .str.replace('in_store', 'In-store', regex=False)
        .str.replace('takeaway', 'Takeaway', regex=False)
    )

    dirty_strings = ['UNKNOWN', 'Unknown', 'ERROR']
    df['store_location'] = df['store_location'].replace(dirty_strings, 'unknown_location')

    # =============================
    # 3. CONVERT NUMERIC SAFELY
    # =============================
    df['qty'] = pd.to_numeric(df['qty'], errors='coerce')
    df['unit_price'] = pd.to_numeric(df['unit_price'], errors='coerce')
    df['total_revenue'] = pd.to_numeric(df['total_revenue'], errors='coerce')

    # =============================
    # 4. DROP INVALID ROWS
    # =============================
    df = df.dropna(subset=['qty', 'unit_price', 'total_revenue'])

    # Remove infinite values
    df = df[np.isfinite(df['qty'])]
    df = df[np.isfinite(df['unit_price'])]
    df = df[np.isfinite(df['total_revenue'])]

    # Optional: remove absurd values (safety guard)
    df = df[df['total_revenue'] < 1e9]

    # =============================
    # 5. DEBUG INFO (TEMPORARY)
    # =============================
    print("Rows after cleaning:", len(df))
    print("Target max:", df['total_revenue'].max())
    print("Target min:", df['total_revenue'].min())
    print("NaN target:", df['total_revenue'].isna().sum())

    if len(df) == 0:
        raise ValueError("No valid rows left after cleaning!")

    # =============================
    # 6. SYNTHETIC UNKNOWN (TRAIN ONLY)
    # =============================
    if is_training and len(df) > 10:
        unknown_sample = df.sample(frac=0.1, random_state=42).copy()
        unknown_sample['store_location'] = 'unknown_location'
        df = pd.concat([df, unknown_sample], ignore_index=True)

    # =============================
    # 7. FEATURE VECTORIZE
    # =============================
    feature_cols = ['item_name', 'store_location', 'qty', 'unit_price']
    dicts = df[feature_cols].to_dict(orient='records')

    if is_training:
        dv = DictVectorizer(sparse=False)
        X = dv.fit_transform(dicts)
        y = df['total_revenue'].values
        return X, dv, y
    else:
        X = dv.transform(dicts)
        return X

def train_best_model(df: pd.DataFrame):
    """
    Main training function to be called by Prefect.
    """

    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    mlflow.set_tracking_uri(tracking_uri)

    mlflow.set_experiment("Cafe-Revenue-Experiment")
    # 1. PREPROCESS & FEATURE ENGINEER
    X_full, dv, y_full = prepare_features(df, is_training=True)

    # 2. SPLIT
    X_train, X_test, y_train, y_test = train_test_split(
        X_full, y_full, test_size=0.2, random_state=42
    )

    if np.isnan(y_train).any():
        raise ValueError("y_train contains NaN")

    if np.isinf(y_train).any():
        raise ValueError("y_train contains Inf")

    # Save DV locally for artifact logging
    with open('dv.pkl', 'wb') as f:
        pickle.dump(dv, f)

    # 3. PRODUCTION PARAMETERS
    best_params = {'n_estimators': 50, 'max_depth': 5, 'learning_rate': 0.1}

    # 4. MLFLOW RUN
    with mlflow.start_run(run_name="XGB_Champion_Production"):
        model = XGBRegressor(**best_params)
        model.fit(X_train, y_train)

        # Evaluation
        y_pred = model.predict(X_test)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        # Logging
        mlflow.log_params(best_params)
        mlflow.log_metric("rmse", rmse)
        mlflow.log_metric("r2", r2)
        mlflow.set_tag("stage", "production")
        mlflow.set_tag("processor", "XGBoost")

        # Log Vectorizer and Model
        mlflow.log_artifact('dv.pkl', artifact_path='preprocess')
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path="model",
            registered_model_name="Cafe_Revenue_XGB"
        )

        print(f"Training Complete. RMSE: {rmse:.4f}, R2: {r2:.4f}")
        return {"rmse": rmse, "r2": r2}

if __name__ == "__main__":
   df = load_data_from_minio()
   train_best_model(df)