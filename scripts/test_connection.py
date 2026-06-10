import boto3
import os
from dotenv import load_dotenv

load_dotenv()

# We manually provide the local credentials here
s3 = boto3.client(
    's3',
    endpoint_url="http://localhost:9000",
    aws_access_key_id="admin",
    aws_secret_access_key="password",   
    region_name="us-east-1"             # S3 always needs a region name (even if fake)
)


try:
    # This checks if we can talk to the server
    s3.create_bucket(Bucket='bronze-layer')
    response = s3.list_buckets()
    print("Success!  The local 'Cloud' is online.")
    print("Buckets:", [b['Name'] for b in response['Buckets']])

except Exception as e:
    print(f"Still failing: {e}")