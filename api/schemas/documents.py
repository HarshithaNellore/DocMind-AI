from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    file_type: str
    file_size: float
    page_count: int | None = None
    upload_date: datetime
    processing_status: Literal["processed"] = "processed"


class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    processing_status: Literal["processed"] = "processed"
    message: str


class DocumentLibrarySummary(BaseModel):
    total_documents: int
    total_pdf_pages: int | None = None
    total_storage_mb: float


class DocumentListResponse(BaseModel):
    items: list[DocumentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    summary: DocumentLibrarySummary


class DocumentDeleteResponse(BaseModel):
    id: int
    deleted: Literal[True] = True
    message: str
