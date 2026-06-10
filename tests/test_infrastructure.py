import boto3
import os
from dotenv import load_dotenv

load_dotenv()

def test_minio_connection():
    """Check if we can connect to MinIO and see the bronze-layer bucket"""
    s3 = boto3.client('s3',
                      endpoint_url='http://localhost:9000',
                      aws_access_key_id='admin',
                      aws_secret_access_key='password')

    response = s3.list_buckets()
    buckets = [bucket['Name'] for bucket in response['Buckets']]

    assert 'bronze-layer' in buckets
    print("MinIO is reachable and bucket exists!")