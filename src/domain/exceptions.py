"""Domain exceptions for the ETL pipeline.

This module contains custom exceptions that the business logic can raise.
"""

class EtlError(Exception):
    """Base class for all ETL exceptions."""
    pass

class DataDecodeError(EtlError):
    """Raised when data cannot be decoded with any configured encoding."""
    def __init__(self, key: str, encodings: list):
        self.key = key
        self.encodings = encodings
        super().__init__(f"Could not decode file {key} with encodings: {encodings}")
