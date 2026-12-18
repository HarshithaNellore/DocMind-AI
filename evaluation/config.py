from dataclasses import asdict, dataclass
from typing import Literal

RetrievalMode = Literal[
    "semantic",
    "threshold_semantic",
    "hybrid_bm25_rrf",
    "rerank_two_stage",
]


@dataclass(frozen=True)
class ExperimentConfig:
    """Configuration for a reproducible retrieval or RAG evaluation experiment."""

    name: str
    description: str
    chunk_size: int = 512
    chunk_overlap: int = 100
    top_k: int = 5
    retrieval_mode: RetrievalMode = "semantic"
    l2_distance_threshold: float | None = None
    candidate_k: int = 15
    rrf_k: int = 60
    semantic_weight: float = 0.65
    lexical_weight: float = 0.35

    def to_dict(self) -> dict:
        return asdict(self)


DEFAULT_EXPERIMENTS: tuple[ExperimentConfig, ...] = (
    ExperimentConfig(
        name="baseline_512_k5",
        description="Production baseline: 512-char chunks, 100 overlap, semantic top-5.",
        chunk_size=512,
        chunk_overlap=100,
        top_k=5,
        retrieval_mode="semantic",
    ),
    ExperimentConfig(
        name="topk_k3",
        description="Narrower top-k (k=3) on baseline 512/100 chunks.",
        chunk_size=512,
        chunk_overlap=100,
        top_k=3,
        retrieval_mode="semantic",
    ),
    ExperimentConfig(
        name="topk_k10",
        description="Broader top-k (k=10) on baseline 512/100 chunks.",
        chunk_size=512,
        chunk_overlap=100,
        top_k=10,
        retrieval_mode="semantic",
    ),
    ExperimentConfig(
        name="chunk_256_50_k5",
        description="Finer chunking (256-char chunks, 50 overlap) with semantic top-5.",
        chunk_size=256,
        chunk_overlap=50,
        top_k=5,
        retrieval_mode="semantic",
    ),
    ExperimentConfig(
        name="chunk_800_150_k5",
        description="Coarser chunking (800-char chunks, 150 overlap) with semantic top-5.",
        chunk_size=800,
        chunk_overlap=150,
        top_k=5,
        retrieval_mode="semantic",
    ),
    ExperimentConfig(
        name="threshold_l2_1_35",
        description="Semantic top-5 filtered by Chroma L2 distance <= 1.35.",
        chunk_size=512,
        chunk_overlap=100,
        top_k=5,
        retrieval_mode="threshold_semantic",
        l2_distance_threshold=1.35,
    ),
    ExperimentConfig(
        name="hybrid_bm25_rrf_k5",
        description="Hybrid Okapi BM25 + semantic vector retrieval combined via RRF (k=5).",
        chunk_size=512,
        chunk_overlap=100,
        top_k=5,
        retrieval_mode="hybrid_bm25_rrf",
        candidate_k=15,
        rrf_k=60,
    ),
    ExperimentConfig(
        name="rerank_two_stage_k5",
        description="Two-stage retrieval: top-15 semantic candidates reranked by semantic + lexical coverage.",
        chunk_size=512,
        chunk_overlap=100,
        top_k=5,
        retrieval_mode="rerank_two_stage",
        candidate_k=15,
        semantic_weight=0.65,
        lexical_weight=0.35,
    ),
)
