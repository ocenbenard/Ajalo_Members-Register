import boto3
import os
from botocore.exceptions import NoCredentialsError
from dotenv import load_dotenv
from .db import get_db



load_dotenv()


S3_BUCKET = os.getenv("S3_BUCKET")
AWS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")




s3 = boto3.client(
"s3",
aws_access_key_id=AWS_KEY,
aws_secret_access_key=AWS_SECRET,
region_name=AWS_REGION
)




def upload_to_s3(file_bytes, filename):
	try:
		s3.put_object(Bucket=S3_BUCKET, Key=filename, Body=file_bytes)
		return filename
	except NoCredentialsError:
		return None




def generate_presigned_url(key):
	return s3.generate_presigned_url(
		"get_object",
		Params={"Bucket": S3_BUCKET, "Key": key},
		ExpiresIn=3600
	)