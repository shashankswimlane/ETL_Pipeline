"""AWS Lambda interface for the ETL pipeline.

This module acts as the entry point for AWS Lambda. It parses incoming
SQS events, extracts S3 information, and coordinates between the
storage infrastructure and business logic layers.
"""
import json
from typing import Any, Dict

from src.config.settings import settings
from src.infrastructure.s3_storage import S3Storage
from src.application.etl_use_case import EtlUseCase

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """AWS Lambda entry point for processing SQS events.

    Args:
        event: The AWS Lambda event dictionary.
        context: The AWS Lambda context object.

    Returns:
        A dictionary containing the HTTP status code.
    """
    print(f"Received event: {json.dumps(event)}")
    
    storage = S3Storage()
    use_case = EtlUseCase()

    for record in event.get('Records', []):
        body = json.loads(record.get('body', '{}'))
        
        for s3_record in body.get('Records', []):
            bucket = s3_record['s3']['bucket']['name']
            key = s3_record['s3']['object']['key']
            
            print(f"[INFO] Processing: s3://{bucket}/{key}")
            
            try:
                # 1. Fetch raw bytes from Infrastructure
                raw_bytes = storage.get_file_bytes(bucket, key)
                
                # 2. Process data using Business Logic (Application Layer)
                processed_bytes = use_case.process_file(raw_bytes, key)
                
                # 3. Determine new destination key
                processed_key = key.replace(settings.S3_RAW_PREFIX, settings.S3_PROCESSED_PREFIX)
                if not processed_key.endswith('.json'):
                    processed_key = processed_key.rsplit('.', 1)[0] + '.json'
                
                # 4. Save processed bytes via Infrastructure
                storage.put_file_bytes(bucket, processed_key, processed_bytes)
                
                print(f"[SUCCESS] Processed saved to: s3://{bucket}/{processed_key}")
                
            except Exception as e:
                print(f"[ERROR] Failed to process s3://{bucket}/{key}: {str(e)}")
                # In a real environment, you might want to raise the exception or send to DLQ
                # For now, we print and continue processing other records
                raise e
                
    return {'statusCode': 200}
