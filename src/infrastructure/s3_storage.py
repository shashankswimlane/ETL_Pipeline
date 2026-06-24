"""S3 storage infrastructure layer.

This module encapsulates all external I/O operations with AWS S3, isolating
the business logic from infrastructure details.
"""
import boto3
from typing import Optional
from src.config.settings import settings

class S3Storage:
    """Handles communication with AWS S3."""

    def __init__(self):
        """Initializes the S3 client using configuration settings."""
        self.s3_client = boto3.client(
            's3',
            endpoint_url=settings.AWS_ENDPOINT_URL,
            region_name=settings.AWS_DEFAULT_REGION
        )

    def get_file_bytes(self, bucket: str, key: str) -> bytes:
        """Retrieves an object from S3 and returns its bytes.

        Args:
            bucket: The S3 bucket name.
            key: The S3 object key.

        Returns:
            The raw bytes of the S3 object.
        """
        response = self.s3_client.get_object(Bucket=bucket, Key=key)
        return response['Body'].read()

    def put_file_bytes(self, bucket: str, key: str, data: bytes) -> None:
        """Uploads raw bytes to S3.

        Args:
            bucket: The target S3 bucket name.
            key: The target S3 object key.
            data: The raw bytes to upload.
        """
        self.s3_client.put_object(Bucket=bucket, Key=key, Body=data)
