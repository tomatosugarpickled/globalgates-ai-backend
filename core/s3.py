import io
import os
from pathlib import Path

import boto3
import requests
from botocore.config import Config
from dotenv import load_dotenv

load_dotenv()

BUCKET_NAME = os.getenv("AWS_BUCKET_NAME") or os.getenv("S3_BUCKET_NAME", "bucket-gb-hsh")

s3_client = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("AWS_SECRET_KEY"),
    region_name=os.getenv("AWS_REGION"),
    config=Config(
        signature_version="s3v4",
        s3={"addressing_style": "virtual"},
    ),
)


def generate_presigned_url(key: str, expires_in: int = 3600) -> str:
    return s3_client.generate_presigned_url(
        "get_object",
        Params={"Bucket": BUCKET_NAME, "Key": key},
        ExpiresIn=expires_in,
    )


def download_from_s3(key: str, target_path: Path) -> Path:
    cleaned = (key or "").strip()
    if not cleaned:
        raise ValueError("S3 key is empty.")

    target_path.parent.mkdir(parents=True, exist_ok=True)
    s3_client.download_file(BUCKET_NAME, cleaned, str(target_path))
    return target_path


def upload_to_s3(image_bytes: bytes, filename: str) -> None:
    try:
        image_file = io.BytesIO(image_bytes)
        s3_client.upload_fileobj(
            image_file,
            BUCKET_NAME,
            filename,
            ExtraArgs={"ContentType": "image/png"},
        )
    except Exception as e:
        print(f"S3 업로드 실패: {e}")


def debug_download(url: str) -> None:
    response = requests.get(url)
    if response.status_code != 200:
        print(f"에러 코드: {response.status_code}")
        print(f"S3 상세 메시지: {response.text}")
    else:
        print("성공!")
