## Note: Note: By only passing aws_access_key_id and aws_secret_access_key when they are explicitly set, boto3 falls back cleanly to IRSA / IAM Role credentials in AWS EKS instead of forcing dummy "test" keys.

import os
import boto3
from botocore.exceptions import ClientError
from fastapi import FastAPI, UploadFile, File, HTTPException, Response
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="SrinuTechGuru S3 Storage API", version="1.0.0")

# Configuration:
# - LocalStack (Docker Compose / KinD): set S3_ENDPOINT_URL=http://localstack:4566 (or http://host.docker.internal:4566)
# - Real AWS EKS (with IRSA): leave S3_ENDPOINT_URL empty and omit AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY
AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
S3_BUCKET = os.getenv("S3_BUCKET", "srinutechguru-uploads-dev")
S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL") or None

boto_kwargs = {"region_name": AWS_REGION}
if S3_ENDPOINT_URL:
    boto_kwargs["endpoint_url"] = S3_ENDPOINT_URL

access_key = os.getenv("AWS_ACCESS_KEY_ID")
secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
if access_key and secret_key:
    boto_kwargs["aws_access_key_id"] = access_key
    boto_kwargs["aws_secret_access_key"] = secret_key

s3_client = boto3.client("s3", **boto_kwargs)

UPLOAD_COUNTER = Counter(
    "srinutechguru_p03_uploads_total",
    "Total files uploaded to S3",
    ["status"],
)


def ensure_bucket():
    try:
        s3_client.head_bucket(Bucket=S3_BUCKET)
    except ClientError:
        if AWS_REGION == "us-east-1":
            s3_client.create_bucket(Bucket=S3_BUCKET)
        else:
            s3_client.create_bucket(
                Bucket=S3_BUCKET,
                CreateBucketConfiguration={"LocationConstraint": AWS_REGION},
            )


@app.on_event("startup")
def startup():
    try:
        ensure_bucket()
    except Exception as exc:
        print(f"Bucket initialization warning: {exc}")


@app.get("/health")
def health():
    return {
        "status": "UP",
        "service": "srinutechguru-p03-s3-storage",
        "bucket": S3_BUCKET,
        "endpoint": S3_ENDPOINT_URL or "AWS S3",
    }


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    try:
        ensure_bucket()
        content = await file.read()
        s3_client.put_object(Bucket=S3_BUCKET, Key=file.filename, Body=content)
        UPLOAD_COUNTER.labels(status="success").inc()
        return {
            "success": True,
            "bucket": S3_BUCKET,
            "key": file.filename,
            "size": len(content),
        }
    except Exception as exc:
        UPLOAD_COUNTER.labels(status="error").inc()
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/files")
def list_files():
    try:
        ensure_bucket()
        resp = s3_client.list_objects_v2(Bucket=S3_BUCKET)
        files = [
            {
                "key": obj["Key"],
                "size": obj["Size"],
                "last_modified": str(obj["LastModified"]),
            }
            for obj in resp.get("Contents", [])
        ]
        return {"success": True, "bucket": S3_BUCKET, "files": files}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.delete("/files/{filename}")
def delete_file(filename: str):
    try:
        s3_client.delete_object(Bucket=S3_BUCKET, Key=filename)
        return {"success": True, "bucket": S3_BUCKET, "deleted": filename}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/presign/{filename}")
def get_presigned_url(filename: str, expires_in: int = 300):
    try:
        url = s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": S3_BUCKET, "Key": filename},
            ExpiresIn=expires_in,
        )
        return {
            "success": True,
            "key": filename,
            "expires_in": expires_in,
            "url": url,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
