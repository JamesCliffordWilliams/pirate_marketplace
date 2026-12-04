# utils/s3.py
# Pirate Market
# Created by Day Ekoi - Iteration 5 4/10/26
# Handles all S3 image upload functionality
# Updated by James Williams - 10/26/26 - added a delete function for when creating a listing fails
#Updated by Cletus Hyacinth

import boto3
import os
import uuid
import logging
from botocore.exceptions import BotoCoreError, ClientError
from boto3.exceptions import S3UploadFailedError
from dotenv import load_dotenv

# Added by Cletus Hyacinth - Security logging
logger = logging.getLogger(__name__)

load_dotenv()

# S3 client setup
s3_client = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION", "us-east-2")
)

BUCKET_NAME = os.getenv("AWS_S3_BUCKET")
REGION = os.getenv("AWS_REGION", "us-east-2")
# Added by Cletus Hyacinth - Image signature validation
def has_valid_image_signature(file, ext):
    """Check whether the file header matches its extension."""
    try:
        file.seek(0)
        header = file.read(12)
        file.seek(0)

        if ext == "png":
            return header.startswith(b"\x89PNG\r\n\x1a\n")

        if ext in {"jpg", "jpeg"}:
            return header.startswith(b"\xff\xd8\xff")

        if ext == "gif":
            return header.startswith((b"GIF87a", b"GIF89a"))

        if ext == "webp":
            return (
                header.startswith(b"RIFF")
                and header[8:12] == b"WEBP"
            )

        return False

    except (OSError, ValueError):
        return False

def upload_image_to_s3(file, folder="uploads"):
    """
    Uploads an image file to S3 and returns the public URL.
    
    Args:
        file: file object from request.files
        folder: subfolder in S3 bucket (e.g. 'storefronts', 'listings')
    
    Returns:
        Public S3 URL string or None if upload fails
    """
    try:
    # Added by Cletus Hyacinth - File extension validation
        allowed_extensions = {"png", "jpg", "jpeg", "gif", "webp"}

        original_name = file.filename or ""

        if "." not in original_name:
            return None

        ext = original_name.rsplit(".", 1)[-1].lower()

        if ext not in allowed_extensions:
            logger.warning("Rejected unsupported image extension.")
            return None
        # Added by Cletus Hyacinth - Reject invalid image headers
        if not has_valid_image_signature(file, ext):
            logger.warning("Rejected invalid image signature.")
            return None
        filename = f"{folder}/{uuid.uuid4().hex}.{ext}"

        # upload to S3 - bucket policy handles public read access
        s3_client.upload_fileobj(
            file,
            BUCKET_NAME,
            filename,
            ExtraArgs={"ContentType": file.content_type}
        )

        # return public URL
        url = f"https://{BUCKET_NAME}.s3.{REGION}.amazonaws.com/{filename}"
        return url

    #Updated by Cletus Hyacinth
    except (BotoCoreError, ClientError, S3UploadFailedError, OSError) as e:
        logger.error("S3 upload failed: %s", type(e).__name__)
        return None

# Added by James Williams 10/26/26 - lets a failed create listing delete the photos it uploaded
def key_from_url(url):
    """Gets the S3 key from a URL that upload_image_to_s3 made."""
    return url.split(".amazonaws.com/", 1)[1]


def delete_image_from_s3(key):
    """Deletes one image from S3. Returns True if it worked and False if it didn't."""
    try:
        s3_client.delete_object(Bucket=BUCKET_NAME, Key=key)
        return True
   #Updated By Cletus Hyacinth
    except (BotoCoreError, ClientError) as e:
        logger.error("S3 deletion failed: %s", type(e).__name__)
        return False
