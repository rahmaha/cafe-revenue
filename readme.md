So, The data is dirty but I managed to clean it up as we change the coloumn name to the standard and now we plan to clean the data. There's 3 ways to clean up

A. The "DROP" (for critical missing data). It's for **Transaction ID** and **Total Spent**, because yeah logically mean there's not actually happen.

B. "The Impute". Its for **Quantity** if there's missing, we can assume using the average or median

C. The "Flag". Some data can help ML learn better withh missing data. It used for **Payment Method**

Why ML for predicting total revenue?
there are some reasons:
- Handling dirty data. like what if the quantity or price coloumn is missing but still have item and location.
- Predicting the future. like: if I sell 300 croissant in new location, how mauch revenue I will get?


to run testing do command this **python -m pytest tests/**
**python -m workflows.cafe_flow**


the infrastructure(MinIO/DuckDB)
the Brain (XGBoost/MLflow)
the safety (pytest)
the conductor (prefect)
the interface(FastAPI, Docker)

docker build --no-cache -t cafe-api .
docker run -it --rm -p 8000:8000 \
  -e MLFLOW_TRACKING_URI="http://host.docker.internal:5000" \
  cafe-api


what we monitor
- prediction count
- unknown category count
- request latency