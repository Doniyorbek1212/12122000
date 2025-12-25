"""
Custom exceptions
"""
from fastapi import HTTPException, status


class PDFAIException(HTTPException):
    """Base exception for PDF Chat AI"""
    def __init__(self, detail: str, status_code: int = 500, error_code: str = "INTERNAL_ERROR"):
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code


class DocumentProcessingException(PDFAIException):
    """Document processing related exceptions"""
    def __init__(self, detail: str):
        super().__init__(
            detail=detail,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="DOCUMENT_PROCESSING_ERROR"
        )
