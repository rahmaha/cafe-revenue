import boto3
import time

BUCKET = "bronze-layer"
FILE_PATH = "data/dirty_cafe_sales.csv"
OBJECT_NAME = "dirty_cafe_sales.csv"

s3 = boto3.client(
    "s3",
    endpoint_url="http://s3-storage:9000",
    aws_access_key_id="admin",
    aws_secret_access_key="password",
)

# wait until minio ready
for _ in range(10):
    try:
        s3.list_buckets()
        break
    except Exception:
        print("Waiting for MinIO...")
        time.sleep(3)

buckets = [b["Name"] for b in s3.list_buckets()["Buckets"]]

if BUCKET not in buckets:
    s3.create_bucket(Bucket=BUCKET)
    print("Bucket created")

objects = s3.list_objects_v2(Bucket=BUCKET)

existing = []
if "Contents" in objects:
    existing = [o["Key"] for o in objects["Contents"]]

if OBJECT_NAME not in existing:
    s3.upload_file(FILE_PATH, BUCKET, OBJECT_NAME)
    print("Dataset uploaded")
else:
    print("Dataset already exists")