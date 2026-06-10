import pytest
from prefect import flow, task
from scripts.utils import load_and_clean_data
from scripts.train import train_best_model
from mlflow import MlflowClient
from dotenv import load_dotenv

load_dotenv()

@task(name="Run Quality Tests", retries=1)
def run_pre_flight_tests():
    """Step 1: Automated Testing Gatekeeper"""
    print("Running pre-flight unit tests...")

    exit_code = pytest.main(["tests/test_utils.py"])

    if exit_code != 0:
        raise Exception("Tests failed! Aborting pipeline to prevent bad training.")
    return "Tests Passed"

@task(name="Ingest & Clean Data", retries=3, retry_delay_seconds=30)
def data_preparation_task():
    """Step 2: Fetch data from MinIO via DuckDB"""
    print("Fetching data from Bronze layer...")
    return load_and_clean_data('s3://bronze-layer/cafe_sales_clean.parquet')

@task(name="Train Champion Model")
def model_training_task(df):
    """Step 3: Train and Register in MLflow"""
    print("Training the XGBoost Model...")
    train_best_model(df)
    return "Training Complete"

@flow(name='cafe revenue pipeline')
def main_flow():
    # 1. Execute the Quality Gate
    status = run_pre_flight_tests()

    if status == "Tests Passed":
        # 2. Data & Training
        data = data_preparation_task()
        model_status = model_training_task(data)
        print(f"Pipeline Finished: {model_status}")

        # 3. Auto-Promote to Production
        client = MlflowClient()
        model_name = "Cafe_Revenue_XGB"

        # Get ALL versions
        all_versions = client.search_model_versions(f"name='{model_name}'")

        if all_versions:
            # Ambil version dengan nomor terbesar
            latest_version = max(int(v.version) for v in all_versions)

            print(f"Promoting version {latest_version} to Production...")

            client.transition_model_version_stage(
                name=model_name,
                version=str(latest_version),
                stage="Production",
                archive_existing_versions=True
            )
        else:
            print("No model versions found.")


if __name__ == "__main__":
    main_flow()