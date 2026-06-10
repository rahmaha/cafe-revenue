import os
import pickle
import mlflow
import logging
import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator
from prometheus_client import Counter, Histogram, generate_latest
from fastapi.responses import Response
from enum import Enum
from typing import Literal

# SETUP LOGGING (Write to a file so can review 'unknowns' later)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    filename="data_drift.log"
)
unknown_logger = logging.getLogger("model_drift")

app = FastAPI(title="Cafe Revenue Predictor")

# MLflow setup
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

model = None
dv = None

@app.on_event("startup")
def load_production_model():
    global model, dv
    try:
        model_name = "Cafe_Revenue_XGB"
        model_uri = f"models:/{model_name}/Production"

        model = mlflow.pyfunc.load_model(model_uri)

        client = mlflow.tracking.MlflowClient()
        latest_versions = client.get_latest_versions(model_name, stages=["Production"])

        if not latest_versions:
            raise Exception("No Production model found")

        latest = latest_versions[0]

        dv_path = client.download_artifacts(latest.run_id, "preprocess/dv.pkl")
        with open(dv_path, "rb") as f:
            dv = pickle.load(f)

        print(f"Loaded Production model version {latest.version}")

    except Exception as e:
        print("STARTUP ERROR:", e)
        model = None
        dv = None

#fixed menu
class MenuItem(str, Enum):
    juice = 'juice'
    coffee = 'coffee'
    salad = 'salad'
    cake = 'cake'
    sandwich = 'sandwich'
    smoothie = 'smoothie'
    cookie = 'cookie'
    tea = 'tea'


class CafeOrder(BaseModel):
    item_name: MenuItem
    store_location: str
    qty: int
    unit_price: float

    @field_validator('store_location')
    @classmethod
    def check_location(cls, v: str) -> str:
        # Standardize casing to match training data
        known_locations = ['In-store', 'Takeaway']
        if v not in known_locations:
            # data drift signal
            unknown_logger.warning(f"drift_alert|unknown_location_detected|{v}")
            # Map to 'unknown' so the model doesn't crash
            return "unknown_location"
        return v

    def to_model_input(self):
        """
        Converts API data to the exact format the model was trained on.
        """
        return {
            "item_name": self.item_name.lower(), # 'Coffee' -> 'coffee'
            "store_location": self.store_location, # Keeps 'In-store'
            "qty": self.qty,
            "unit_price": self.unit_price
        }

predicion_counter = Counter(
    "prediction_requests_total",
    "Total prediction requests"
)
unknown_counter = Counter(
    "unknown_location_total",
    "Unknown store location occurrences"
)
latency_histogram = Histogram(
    "prediction_latency_seconds",
    "Prediction latency"
)
@app.post("/predict")
def predict(order: CafeOrder):
    if model is None or dv is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    prediction_counter.inc()

    # Use the conversion method to match the model's training
    input_dict = order.to_model_input()

    # Transform and Predict
    input_data = dv.transform([input_dict])
    prediction = model.predict(input_data)
    latency_histogram.observe(time.time() - start)
    
    return {"predicted_total_revenue": float(prediction[0])}

@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type="text/plain")