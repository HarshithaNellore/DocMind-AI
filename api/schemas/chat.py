from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class ChatDocumentItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    file_type: str
    file_size: float
    page_count: int | None = None
    upload_date: datetime


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)

    @field_validator("message")
    @classmethod
    def normalize_and_validate_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty.")
        if len(cleaned) > 4000:
            raise ValueError("Message must be 4,000 characters or fewer.")
        return cleaned


class SourceCitation(BaseModel):
    document_id: int | None = None
    document_name: str
    page: int | None = None
    excerpt: str
    chunk_id: str | None = None


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
    sources: list[SourceCitation] = Field(default_factory=list)


class ChatTurnResponse(BaseModel):
    session_id: int
    document_id: int
    document_name: str
    answer: str
    sources: list[SourceCitation] = Field(default_factory=list)
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


class ChatHistoryResponse(BaseModel):
    session_id: int | None = None
    document_id: int
    document_name: str
    messages: list[ChatMessageResponse] = Field(default_factory=list)


class ChatSessionSummary(BaseModel):
    session_id: int
    document_id: int
    document_name: str
    file_type: str
    message_count: int
    last_updated: datetime


class ChatSessionListResponse(BaseModel):
    items: list[ChatSessionSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class ChatHistoryDeleteResponse(BaseModel):
    document_id: int
    cleared: Literal[True] = True
    message: str
