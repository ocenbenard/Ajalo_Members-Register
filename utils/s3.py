import boto3
import mimetypes
import streamlit as st
from botocore.exceptions import NoCredentialsError, ClientError
import logging

# -----------------------------
#  S3 CONFIG
# -----------------------------
AWS_ACCESS_KEY_ID = st.secrets.get("AWS_ACCESS_KEY_ID", None)
AWS_SECRET_ACCESS_KEY = st.secrets.get("AWS_SECRET_ACCESS_KEY", None)
AWS_REGION = st.secrets.get("AWS_REGION", "us-east-1")
S3_BUCKET = st.secrets.get("S3_BUCKET", None)

def get_s3_client():
    """Create S3 client safely."""
    return boto3.client(
        "s3",
        region_name=AWS_REGION,
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        config=boto3.session.Config(signature_version="s3v4"),
    )

# -----------------------------
#  UPLOAD FUNCTION
# -----------------------------
def upload_to_s3(file):
    """Upload a file to S3 with correct MIME type."""
    s3 = get_s3_client()

    content_type, _ = mimetypes.guess_type(file.name)
    if content_type is None:
        content_type = file.type or "application/octet-stream"

    try:
        s3.upload_fileobj(
            file,
            S3_BUCKET,
            file.name,
            ExtraArgs={
                "ContentType": content_type,
                "ACL": "public-read"
            },
        )
        return True

    except NoCredentialsError:
        st.error("❌ AWS credentials not found.")
    except Exception as e:
        st.error(f"❌ Upload failed: {e}")

    return False

# -----------------------------
#  PRESIGNED URL FUNCTION
# -----------------------------
def get_media_url(filename, expiry=3600):
    """Generate a presigned URL for media playback."""
    s3 = get_s3_client()
    try:
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": S3_BUCKET, "Key": filename},
            ExpiresIn=expiry,
        )
        return url
    except ClientError as e:
        logging.error(e)
        return None

# -----------------------------
#  BACKWARD COMPATIBILITY LAYER
# -----------------------------
def generate_presigned_url(filename, expiry=3600):
    """Alias for older code expecting generate_presigned_url()."""
    return get_media_url(filename, expiry)

# -----------------------------
#  LIST FILES
# -----------------------------
def list_s3_files():
    s3 = get_s3_client()
    try:
        objects = s3.list_objects_v2(Bucket=S3_BUCKET)
        if "Contents" in objects:
            return [obj["Key"] for obj in objects["Contents"]]
        return []
    except ClientError as e:
        st.error(f"❌ Failed to list files: {e}")
        return []

# -----------------------------
#  DELETE FILE
# -----------------------------
def delete_from_s3(key):
    s3 = get_s3_client()
    try:
        s3.delete_object(Bucket=S3_BUCKET, Key=key)
        return True
    except Exception as e:
        st.error(f"❌ Delete failed: {e}")
        return False