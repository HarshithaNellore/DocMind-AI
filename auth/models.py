from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime, timezone

Base = declarative_base()


def utc_now_naive() -> datetime:
    """Return current UTC timestamp as a naive datetime for MySQL DATETIME columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utc_now_naive)
    last_login = Column(DateTime, nullable=True)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")

class Document(Base):
    __tablename__ = 'documents'

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    file_type = Column(String(10), nullable=False)
    file_size = Column(Float, nullable=False) # in MB
    page_count = Column(Integer, nullable=True)
    upload_date = Column(DateTime, default=utc_now_naive)
    user_id = Column(Integer, ForeignKey('users.id'))

    owner = relationship("User", back_populates="documents")
    chat_session = relationship("ChatSession", back_populates="document", uselist=False, cascade="all, delete-orphan")

class ChatSession(Base):
    """One chat session per document. Created automatically when the document is first chatted with."""
    __tablename__ = 'chat_sessions'

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), unique=True, nullable=False)
    created_at = Column(DateTime, default=utc_now_naive)
    updated_at = Column(DateTime, default=utc_now_naive, onupdate=utc_now_naive)

    document = relationship("Document", back_populates="chat_session")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan", order_by="ChatMessage.created_at")

class ChatMessage(Base):
    """A single message within a chat session."""
    __tablename__ = 'chat_messages'

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey('chat_sessions.id'), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now_naive)

    session = relationship("ChatSession", back_populates="messages")
    citations = relationship(
        "ChatCitation",
        back_populates="message",
        cascade="all, delete-orphan",
        order_by="ChatCitation.id",
    )


class ChatCitation(Base):
    """Persisted source citation linked to an assistant ChatMessage and Document."""

    __tablename__ = 'chat_citations'

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey('chat_messages.id', ondelete='CASCADE'), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey('documents.id', ondelete='CASCADE'), nullable=False, index=True)
    document_name = Column(String(255), nullable=False)
    page = Column(Integer, nullable=True)
    chunk_id = Column(String(64), nullable=True)
    excerpt = Column(Text, nullable=False)

    message = relationship("ChatMessage", back_populates="citations")
