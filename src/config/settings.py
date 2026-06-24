"""Configuration settings for the ETL pipeline.

This module acts as the single source of truth for all configurable parameters,
ensuring zero hardcoding in the application logic. Values are retrieved via
environment variables, with sensible defaults provided where applicable.
"""
import os
from typing import List

class Settings:
    """Application configuration settings."""

    # AWS and S3 Configuration
    AWS_ENDPOINT_URL: str = os.getenv('AWS_ENDPOINT_URL', 'http://localhost:4566')
    AWS_DEFAULT_REGION: str = os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
    S3_RAW_PREFIX: str = os.getenv('S3_RAW_PREFIX', 'raw/youtube/')
    S3_PROCESSED_PREFIX: str = os.getenv('S3_PROCESSED_PREFIX', 'processed/youtube/')

    # File Processing Configuration
    EXCEL_EXTENSIONS: List[str] = ['.xlsx', '.xls']
    CSV_ENCODINGS: List[str] = ['utf-8', 'utf-16', 'utf-8-sig']
    
    # Transformation Rules Configuration
    VIEWS_COLUMN_NAME: str = os.getenv('VIEWS_COLUMN_NAME', 'views')
    TOP_N_RECORDS: int = int(os.getenv('TOP_N_RECORDS', '10'))
    
    # Schema Normalization
    OUTPUT_COLUMNS: List[str] = [
        'video_id', 'trending_date', 'title', 'views', 'likes', 
        'dislikes', 'comment_count', 'thumbnail_link', 
        'comments_disabled', 'ratings_disabled', 
        'video_error_or_removed', 'description', 'country'
    ]
    NUMERIC_COLUMNS: List[str] = ['views', 'likes', 'dislikes', 'comment_count']

settings = Settings()
