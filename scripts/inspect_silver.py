import boto3

#connect to MinIO
s3 = boto3.client('s3',
        endpoint_url= 'http://localhost:9000',
        aws_access_key_id ='admin',
        aws_secret_access_key='password')

# list files in bucket
try:
    response = s3.list_objects_v2(Bucket='bronze-layer')
    if 'Contents' in response:
        for obj in response['Contents']:
            print(f"Found: {obj['Key']} ({obj['Size']} bytes)")
    else:
        print("Bucket is empty! Did the upload work?")
except Exception as e:
    print(f"Connection Error: {e}")