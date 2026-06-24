"""Application layer for ETL business logic.

This module contains the core transformation logic, fully decoupled from
infrastructure concerns like AWS Lambda or S3 storage.
"""
import io
import os
import pandas as pd
from typing import Optional

from src.config.settings import settings
from src.domain.exceptions import DataDecodeError

class EtlUseCase:
    """Core business logic for processing ETL data."""

    def process_file(self, file_bytes: bytes, file_name: str) -> bytes:
        """Processes raw file bytes, applies business rules, and returns CSV bytes.

        Args:
            file_bytes: The raw data of the file.
            file_name: The name/key of the file to determine extension.

        Returns:
            The processed data as UTF-8 encoded CSV bytes.

        Raises:
            DataDecodeError: If the file cannot be decoded using configured encodings.
        """
        file_ext = os.path.splitext(file_name)[1].lower()
        df = self._read_data(file_bytes, file_name, file_ext)
        processed_df = self._transform_data(df, file_name)
        return self._write_data(processed_df)

    def _read_data(self, file_bytes: bytes, file_name: str, file_ext: str) -> pd.DataFrame:
        """Reads raw bytes into a pandas DataFrame."""
        if file_ext in settings.EXCEL_EXTENSIONS:
            return pd.read_excel(io.BytesIO(file_bytes), engine='openpyxl')

        df: Optional[pd.DataFrame] = None
        for enc in settings.CSV_ENCODINGS:
            try:
                df = pd.read_csv(io.BytesIO(file_bytes), encoding=enc)
                break
            except UnicodeDecodeError:
                continue
        
        if df is None:
            raise DataDecodeError(file_name, settings.CSV_ENCODINGS)
        
        return df

    def _transform_data(self, df: pd.DataFrame, file_name: str) -> pd.DataFrame:
        """Applies business transformations to the DataFrame."""
        # 1. Standardize column names and normalize schema
        df.columns = df.columns.str.strip().str.lower()
        df = self._normalize_schema(df)
        
        # 2. Extract country from filename
        filename_only = file_name.split('/')[-1]
        base = filename_only.split('.')[0]
        if base.endswith('videos'):
            country = base[:-6]
        else:
            country = base[:2].upper()
        df['country'] = country
        
        # 3. Apply domain rules based on configuration
        views_col = settings.VIEWS_COLUMN_NAME
        if views_col in df.columns:
            df[views_col] = pd.to_numeric(df[views_col], errors='coerce')
            df = df.dropna(subset=[views_col])
            df = df.nlargest(settings.TOP_N_RECORDS, views_col)
        
        # Add metadata
        df['processed_at'] = pd.Timestamp.now().isoformat()
        
        # 4. Sanitize strings for Athena
        df = self._sanitize_strings(df)
        
        return df

    def _normalize_schema(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardizes columns to keep only known columns and injects defaults."""
        # For any missing columns, add them with default values
        for col in settings.OUTPUT_COLUMNS:
            if col not in df.columns:
                if col in settings.NUMERIC_COLUMNS:
                    df[col] = 0
                else:
                    df[col] = ""
        
        # Some columns might not exist if we added them above, but since we just added
        # missing ones from OUTPUT_COLUMNS, we can safely index them.
        # But wait, df might not have all OUTPUT_COLUMNS if it's empty? We added them!
        # Just return the DataFrame with only the OUTPUT_COLUMNS
        # Filter down to just the columns defined in OUTPUT_COLUMNS
        columns_to_keep = [col for col in settings.OUTPUT_COLUMNS if col in df.columns]
        return df[columns_to_keep]

    def _sanitize_strings(self, df: pd.DataFrame) -> pd.DataFrame:
        """Sanitizes string columns to prevent Athena/Hive SerDe parsing errors."""
        # Identify non-numeric columns
        string_cols = [col for col in df.columns if col not in settings.NUMERIC_COLUMNS]
        
        for col in string_cols:
            if df[col].dtype == 'object' or df[col].dtype == 'string':
                # Remove newlines and carriage returns
                df[col] = df[col].astype(str).str.replace(r'[\n\r]+', ' ', regex=True)
                # Replace internal double quotes with single quotes to avoid escaping issues
                df[col] = df[col].str.replace('"', "'")
        return df

    def _write_data(self, df: pd.DataFrame) -> bytes:
        """Converts the processed DataFrame into JSON Lines (NDJSON) bytes."""
        with io.StringIO() as output:
            df.to_json(output, orient='records', lines=True, force_ascii=False)
            return output.getvalue().encode('utf-8')
