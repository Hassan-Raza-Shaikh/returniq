"""Private evidence storage: Amazon S3 when S3_BUCKET is set, local disk otherwise.

S3 objects are written with server-side encryption and are never public.
Staff download them only through the authenticated, tenant-scoped API.
"""

from pathlib import Path

import boto3

from app.config import settings

S3_PREFIX = "s3:"


def _s3():
    return boto3.client("s3", region_name=settings.aws_region)


def save_evidence(key: str, data: bytes, content_type: str) -> str:
    """Store bytes and return the storage_key to persist on the EvidenceFile row."""
    if settings.s3_bucket:
        _s3().put_object(
            Bucket=settings.s3_bucket,
            Key=f"evidence/{key}",
            Body=data,
            ContentType=content_type,
            ServerSideEncryption="AES256",
        )
        return f"{S3_PREFIX}evidence/{key}"
    dest = Path(settings.evidence_dir) / key
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return key


def load_evidence(storage_key: str) -> bytes | None:
    """Return stored bytes, or None when the object is missing."""
    if storage_key.startswith(S3_PREFIX):
        if not settings.s3_bucket:
            return None
        try:
            obj = _s3().get_object(Bucket=settings.s3_bucket, Key=storage_key[len(S3_PREFIX):])
        except Exception:
            return None
        return obj["Body"].read()
    path = Path(settings.evidence_dir) / storage_key
    return path.read_bytes() if path.exists() else None
