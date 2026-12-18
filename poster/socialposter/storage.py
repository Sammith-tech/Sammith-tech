"""Cloudflare R2 (S3-compatible) hosting so Instagram can fetch the video from a URL."""
from pathlib import Path

import boto3

from .config import env


def _client():
    acct = env("R2_ACCOUNT_ID", required=True)
    return boto3.client(
        "s3", endpoint_url=f"https://{acct}.r2.cloudflarestorage.com",
        aws_access_key_id=env("R2_ACCESS_KEY_ID", required=True),
        aws_secret_access_key=env("R2_SECRET_ACCESS_KEY", required=True), region_name="auto")


def upload_and_sign(video: Path, hours: int = 24) -> tuple[str, str]:
    """Upload video, return (object_key, presigned_https_url). Bucket stays private."""
    bucket = env("R2_BUCKET", required=True)
    key = f"reels/{video.name}"
    c = _client()
    c.upload_file(str(video), bucket, key, ExtraArgs={"ContentType": "video/mp4"})
    url = c.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key},
                                   ExpiresIn=hours * 3600)
    return key, url


def delete(key: str) -> None:
    _client().delete_object(Bucket=env("R2_BUCKET", required=True), Key=key)
