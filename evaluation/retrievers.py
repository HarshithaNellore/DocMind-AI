from dataclasses import dataclass
import math
import re
from langchain_chroma import Chroma
from langchain_core.documents import Document as LCDocument
from evaluation.config import ExperimentConfig


@dataclass(frozen=True)
class RetrievedChunk:
    document: LCDocument
    chunk_id: str
    score: float | None
    score_type: str


def _tokenize_bm25(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", (text or "").lower())


class BM25Index:
    """Lightweight Okapi BM25 lexical index over a single document's chunks."""

    def __init__(self, chunks: list[LCDocument], k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.doc_tokens = [_tokenize_bm25(c.page_content) for c in chunks]
        self.doc_lengths = [len(tokens) for tokens in self.doc_tokens]
        self.avg_dl = (sum(self.doc_lengths) / len(self.doc_lengths)) if self.doc_lengths else 1.0

        self.term_freqs: list[dict[str, int]] = []
        df: dict[str, int] = {}
        for tokens in self.doc_tokens:
            tf: dict[str, int] = {}
            for tok in tokens:
                tf[tok] = tf.get(tok, 0) + 1
            self.term_freqs.append(tf)
            for tok in tf:
                df[tok] = df.get(tok, 0) + 1

        n_docs = len(chunks)
        self.idf: dict[str, float] = {
            tok: math.log(1.0 + (n_docs - freq + 0.5) / (freq + 0.5))
            for tok, freq in df.items()
        }

    def search(self, query: str, top_k: int) -> list[tuple[LCDocument, float]]:
        if not self.chunks or top_k <= 0:
            return []
        q_tokens = _tokenize_bm25(query)
        if not q_tokens:
            return []

        scored: list[tuple[int, float]] = []
        for idx, tf in enumerate(self.term_freqs):
            dl = self.doc_lengths[idx]
            score = 0.0
            for tok in q_tokens:
                if tok not in tf:
                    continue
                freq = tf[tok]
                idf = self.idf.get(tok, 0.0)
                denom = freq + self.k1 * (1.0 - self.b + self.b * (dl / max(self.avg_dl, 1e-6)))
                score += idf * (freq * (self.k1 + 1.0)) / max(denom, 1e-6)
            if score > 0.0:
                scored.append((idx, score))

        scored.sort(key=lambda item: item[1], reverse=True)
        return [(self.chunks[idx], score) for idx, score in scored[:top_k]]


def _to_retrieved(doc: LCDocument, score: float | None, score_type: str) -> RetrievedChunk:
    chunk_id = str((doc.metadata or {}).get("chunk_id") or (doc.metadata or {}).get("chunk_index"))
    return RetrievedChunk(
        document=doc,
        chunk_id=chunk_id,
        score=round(float(score), 6) if score is not None else None,
        score_type=score_type,
    )


def retrieve_with_config(
    config: ExperimentConfig,
    vector_store: Chroma,
    doc_chunks: list[LCDocument],
    query: str,
    source_filename: str,
    k_limit: int | None = None,
) -> list[RetrievedChunk]:
    """Execute the configured retrieval strategy restricted strictly to source_filename."""
    target_k = k_limit if k_limit is not None else config.top_k
    if target_k <= 0:
        return []

    if config.retrieval_mode == "semantic":
        hits = vector_store.similarity_search_with_score(
            query,
            k=target_k,
            filter={"source": source_filename},
        )
        return [_to_retrieved(doc, dist, "chroma_l2_distance") for doc, dist in hits]

    if config.retrieval_mode == "threshold_semantic":
        hits = vector_store.similarity_search_with_score(
            query,
            k=target_k,
            filter={"source": source_filename},
        )
        threshold = config.l2_distance_threshold
        filtered = [
            _to_retrieved(doc, dist, "chroma_l2_distance")
            for doc, dist in hits
            if threshold is None or dist <= threshold
        ]
        return filtered

    if config.retrieval_mode == "hybrid_bm25_rrf":
        cand_k = max(config.candidate_k, target_k)
        semantic_hits = vector_store.similarity_search_with_score(
            query,
            k=cand_k,
            filter={"source": source_filename},
        )
        bm25 = BM25Index(doc_chunks)
        lexical_hits = bm25.search(query, top_k=cand_k)

        rrf_scores: dict[str, float] = {}
        doc_by_id: dict[str, LCDocument] = {}

        for rank, (doc, _dist) in enumerate(semantic_hits, start=1):
            cid = str(doc.metadata["chunk_id"])
            doc_by_id[cid] = doc
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (config.rrf_k + rank)

        for rank, (doc, _bm25_score) in enumerate(lexical_hits, start=1):
            cid = str(doc.metadata["chunk_id"])
            doc_by_id[cid] = doc
            rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (config.rrf_k + rank)

        ranked_ids = sorted(rrf_scores.keys(), key=lambda cid: rrf_scores[cid], reverse=True)[:target_k]
        return [_to_retrieved(doc_by_id[cid], rrf_scores[cid], "rrf_score") for cid in ranked_ids]

    if config.retrieval_mode == "rerank_two_stage":
        cand_k = max(config.candidate_k, target_k)
        semantic_hits = vector_store.similarity_search_with_score(
            query,
            k=cand_k,
            filter={"source": source_filename},
        )
        if not semantic_hits:
            return []

        q_tokens = set(_tokenize_bm25(query))
        raw_sims = [1.0 / (1.0 + max(float(dist), 0.0)) for _doc, dist in semantic_hits]
        max_sim = max(raw_sims) or 1.0

        reranked: list[tuple[LCDocument, float]] = []
        for (doc, _dist), sim in zip(semantic_hits, raw_sims):
            norm_sem = sim / max_sim
            doc_tokens = set(_tokenize_bm25(doc.page_content))
            lex_cov = (len(q_tokens & doc_tokens) / len(q_tokens)) if q_tokens else 0.0
            combined = (config.semantic_weight * norm_sem) + (config.lexical_weight * lex_cov)
            reranked.append((doc, combined))

        reranked.sort(key=lambda item: item[1], reverse=True)
        return [_to_retrieved(doc, score, "rerank_score") for doc, score in reranked[:target_k]]

    raise ValueError(f"Unsupported retrieval mode: {config.retrieval_mode}")
