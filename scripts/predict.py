from mlflow.tracking import MlflowClient
import mlflow
import pandas as pd
import pickle

client = MlflowClient()
# model in registry
model_name = "Cafe_Revenue_XGB"
model_version_details = client.get_latest_versions(model_name, stages=["None"])[0]
run_id = model_version_details.run_id

print(f"Found Model Version {model_version_details.version} from Run: {run_id}")

model_uri = f"runs:/{run_id}/model"
model = mlflow.sklearn.load_model(model_uri)

# download load dv
dv_path = client.download_artifacts(run_id, "preprocess/dv.pkl")
with open(dv_path,'rb') as f:
    dv = pickle.load(f)

def predict_revenue(data_dict):
    """Takes a dictionary of raw data, transforms it, and returns a prediction"""
    X= dv.transform([data_dict])

    #predict
    prediction = model.predict(X)
    return float(prediction[0])

# test
sample_input={
    'item_name': 'coffe',
    'store_location': 'in-store',
    'qty': 5,
    'unit_price': 2
}

result = predict_revenue(sample_input)
print(f"Predicted Revenue: ${result:.2f}")