import os
from collections import Counter
from sqlalchemy.orm import Session

from auth.models import Document as DBDocument
from config.settings import UPLOAD_DIR
from document_processing.chunker import chunk_documents
from document_processing.loaders import load_document
from rag.vector_store import (
    _MISSING_COLLECTION_ERRORS,
    add_documents,
    chroma_client,
    delete_document,
    get_user_collection_name,
)
from utils.logger import get_logger

logger = get_logger(__name__)


def backfill_document_ids(db: Session, user_id: int | None = None) -> dict[str, int]:
    """
    Non-destructively backfill `document_id` metadata onto legacy ChromaDB vectors
    where `source == Document.filename` uniquely identifies one MySQL Document row.
    """
    query = db.query(DBDocument)
    if user_id is not None:
        query = query.filter(DBDocument.user_id == user_id)
    docs = query.all()

    docs_by_user: dict[int, list[DBDocument]] = {}
    for doc in docs:
        docs_by_user.setdefault(doc.user_id, []).append(doc)

    stats = {"updated_chunks": 0, "skipped_ambiguous": 0, "missing_collections": 0}

    for uid, user_docs in docs_by_user.items():
        filename_counts = Counter(d.filename for d in user_docs)
        try:
            collection = chroma_client.get_collection(get_user_collection_name(uid))
        except _MISSING_COLLECTION_ERRORS:
            stats["missing_collections"] += 1
            continue

        for doc in user_docs:
            if filename_counts[doc.filename] > 1:
                stats["skipped_ambiguous"] += 1
                continue

            existing = collection.get(where={"source": doc.filename})
            ids = existing.get("ids") or []
            metadatas = existing.get("metadatas") or []
            if not ids:
                continue

            ids_to_update: list[str] = []
            new_metadatas: list[dict] = []
            for chunk_id, meta in zip(ids, metadatas):
                meta_copy = dict(meta or {})
                if meta_copy.get("document_id") == doc.id:
                    continue
                meta_copy["document_id"] = doc.id
                meta_copy.setdefault("user_id", uid)
                ids_to_update.append(chunk_id)
                new_metadatas.append(meta_copy)

            if ids_to_update:
                collection.update(ids=ids_to_update, metadatas=new_metadatas)
                stats["updated_chunks"] += len(ids_to_update)

    return stats


def reindex_document_vectors(db: Session, user_id: int, document_id: int) -> int:
    """
    Idempotently re-index an owned document from disk using deterministic chunk IDs
    so re-indexing never creates duplicate vector entries.
    """
    owned_doc = (
        db.query(DBDocument)
        .filter(DBDocument.id == document_id, DBDocument.user_id == user_id)
        .first()
    )
    if owned_doc is None:
        raise ValueError("Document not found.")

    file_path = os.path.join(UPLOAD_DIR, os.path.basename(owned_doc.filename))
    if not os.path.exists(file_path):
        raise FileNotFoundError("Stored document file is unavailable for re-indexing.")

    documents = load_document(file_path)
    chunks = chunk_documents(documents, user_id)
    if not chunks:
        raise ValueError("No searchable text could be extracted during re-indexing.")

    chunk_ids: list[str] = []
    for idx, chunk in enumerate(chunks):
        chunk.metadata["source"] = owned_doc.filename
        chunk.metadata["document_id"] = owned_doc.id
        chunk.metadata["user_id"] = user_id
        chunk_ids.append(f"doc_{owned_doc.id}_chunk_{idx}")

    # Clear existing vectors for this document first so shrinking chunk counts do not leave orphans.
    delete_document(user_id, owned_doc.filename, document_id=owned_doc.id)
    add_documents(user_id, chunks, ids=chunk_ids)
    return len(chunks)
