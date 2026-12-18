import math
import re
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document as LCDocument
from langchain_core.retrievers import BaseRetriever
from pydantic import ConfigDict

from config.settings import RETRIEVAL_STRATEGY
from rag.vector_store import chroma_client, get_user_collection_name, get_vector_store, has_document_id_vectors
from utils.logger import get_logger

logger = get_logger(__name__)


def _resolve_document_filter(
    user_id: int,
    target_document: str | None,
    document_id: int | None,
) -> dict | None:
    if document_id is not None and has_document_id_vectors(user_id, document_id):
        return {"document_id": document_id}
    if target_document and target_document != "All Documents":
        return {"source": target_document}
    return None


def _tokenize_terms(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", (text or "").lower())


class _HybridBM25RRFRetriever(BaseRetriever):
    """
    Experimental hybrid retriever gated behind RETRIEVAL_STRATEGY=hybrid_bm25_rrf.
    Combines ChromaDB semantic search with document-scoped Okapi BM25 via RRF.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    user_id: int
    where_filter: dict | None = None
    top_k: int = 5
    candidate_k: int = 15
    rrf_k: int = 60

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun | None = None,
    ) -> list[LCDocument]:
        vector_store = get_vector_store(self.user_id)
        search_kwargs: dict = {"k": self.candidate_k}
        if self.where_filter:
            search_kwargs["filter"] = self.where_filter
        semantic_docs = vector_store.similarity_search(query, **search_kwargs)

        try:
            collection = chroma_client.get_collection(get_user_collection_name(self.user_id))
            raw = collection.get(where=self.where_filter) if self.where_filter else collection.get()
        except Exception:
            return semantic_docs[: self.top_k]

        raw_ids = raw.get("ids") or []
        raw_texts = raw.get("documents") or []
        raw_metas = raw.get("metadatas") or []
        if not raw_ids:
            return semantic_docs[: self.top_k]

        corpus_docs = [
            LCDocument(page_content=text or "", metadata=meta or {})
            for text, meta in zip(raw_texts, raw_metas)
        ]
        bm25_ranked = self._bm25_search(query, corpus_docs, raw_ids, self.candidate_k)

        rrf_scores: dict[str, float] = {}
        doc_map: dict[str, LCDocument] = {}

        for rank, doc in enumerate(semantic_docs, start=1):
            key = self._doc_key(doc)
            doc_map[key] = doc
            rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (self.rrf_k + rank)

        for rank, (key, doc) in enumerate(bm25_ranked, start=1):
            doc_map.setdefault(key, doc)
            rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (self.rrf_k + rank)

        ordered_keys = sorted(rrf_scores, key=lambda k: rrf_scores[k], reverse=True)[: self.top_k]
        return [doc_map[k] for k in ordered_keys]

    @staticmethod
    def _doc_key(doc: LCDocument) -> str:
        meta = doc.metadata or {}
        if "document_id" in meta and "chunk_index" in meta:
            return f"doc_{meta['document_id']}_chunk_{meta['chunk_index']}"
        return f"{meta.get('source', '')}::{meta.get('chunk_index', '')}::{hash(doc.page_content)}"

    def _bm25_search(
        self,
        query: str,
        docs: list[LCDocument],
        _ids: list[str],
        top_k: int,
    ) -> list[tuple[str, LCDocument]]:
        q_tokens = _tokenize_terms(query)
        if not q_tokens or not docs:
            return []
        tokenized = [_tokenize_terms(d.page_content) for d in docs]
        avg_dl = sum(len(t) for t in tokenized) / len(tokenized)
        df: dict[str, int] = {}
        tfs: list[dict[str, int]] = []
        for tokens in tokenized:
            tf: dict[str, int] = {}
            for tok in tokens:
                tf[tok] = tf.get(tok, 0) + 1
            tfs.append(tf)
            for tok in tf:
                df[tok] = df.get(tok, 0) + 1

        n_docs = len(docs)
        k1, b = 1.5, 0.75
        scored: list[tuple[int, float]] = []
        for idx, tf in enumerate(tfs):
            dl = len(tokenized[idx])
            score = 0.0
            for tok in q_tokens:
                if tok not in tf:
                    continue
                idf = math.log(1.0 + (n_docs - df[tok] + 0.5) / (df[tok] + 0.5))
                denom = tf[tok] + k1 * (1.0 - b + b * (dl / max(avg_dl, 1e-6)))
                score += idf * (tf[tok] * (k1 + 1.0)) / max(denom, 1e-6)
            if score > 0.0:
                scored.append((idx, score))
        scored.sort(key=lambda item: item[1], reverse=True)
        return [(self._doc_key(docs[idx]), docs[idx]) for idx, _ in scored[:top_k]]


def get_retriever(
    user_id: int,
    target_document: str | None = None,
    document_id: int | None = None,
    strategy: str | None = None,
):
    """
    Returns a configured retriever.
    Filters strictly by document_id when vectors carry document_id metadata,
    falling back to source=target_document for legacy unmigrated vectors.
    """
    try:
        where_filter = _resolve_document_filter(user_id, target_document, document_id)
        active_strategy = (strategy or RETRIEVAL_STRATEGY).strip().lower()

        if active_strategy == "hybrid_bm25_rrf":
            return _HybridBM25RRFRetriever(
                user_id=user_id,
                where_filter=where_filter,
                top_k=5,
            )

        vector_store = get_vector_store(user_id)
        search_kwargs: dict = {"k": 5}
        if where_filter:
            search_kwargs["filter"] = where_filter

        return vector_store.as_retriever(
            search_type="similarity",
            search_kwargs=search_kwargs,
        )
    except Exception as e:
        logger.error("Error creating retriever: %s", e)
        raise
