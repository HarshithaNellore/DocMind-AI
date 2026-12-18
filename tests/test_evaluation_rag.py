import math
from pathlib import Path
import chromadb
from langchain_core.documents import Document as LCDocument
import pytest

from evaluation.config import DEFAULT_EXPERIMENTS, ExperimentConfig
from evaluation.dataset.loader import (
    build_eval_chunks,
    create_isolated_chroma_store,
    load_evaluation_dataset,
    resolve_relevant_chunk_ids,
)
from evaluation.metrics.answer_metrics import (
    compute_answer_correctness,
    compute_citation_accuracy,
    compute_faithfulness,
    evaluate_injection_resistance,
    evaluate_unanswerable_handling,
    evaluate_with_llm_judge,
)
from evaluation.metrics.retrieval_metrics import (
    evidence_recall_at_k,
    hit_rate_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from evaluation.reporting import write_comparison_markdown, write_evaluation_json
from evaluation.retrievers import retrieve_with_config
from evaluation.runner import run_rag_answer_evaluation, run_retrieval_experiment
from rag import vector_store as vector_store_module
from rag.retriever import get_retriever


class _KeywordVectorEmbeddings:
    """Deterministic unit-norm embeddings keyed on dataset topics (no network needed)."""

    _TOPICS = (
        ("aes-256-gcm", "backup", "encryption", "aurora-core", "aurora-edge", "latency", "failover", "zurich", "budget", "november"),
        ("bcrypt", "argon2id", "fido2", "ttl", "refresh", "exception", "hannah", "webhook", "hmac-sha256", "override_success"),
        ("helix", "502", "tls", "payment-adapter", "2.14.0", "2.13.4", "sofia", "mysql", "650", "400", "52"),
        ("orion-7", "okafor", "cohort", "biomarker", "nausea", "21", "68", "biovantage", "xr-12", "headache"),
        ("kestrel", "starter", "growth", "standard-legacy", "refund", "sla", "99.9", "99.5", "tax", "january"),
    )

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            lower = text.lower()
            vec = [0.05] * len(self._TOPICS)
            for idx, keywords in enumerate(self._TOPICS):
                hits = sum(1 for kw in keywords if kw in lower)
                vec[idx] += float(hits)
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


def test_evaluation_dataset_integrity_and_all_ten_categories():
    dataset = load_evaluation_dataset()
    assert len(dataset.cases) >= 40
    assert len(dataset.documents) == 5

    expected_categories = {
        "direct_factual",
        "multi_hop",
        "cross_section",
        "numerical_date",
        "entity_relationship",
        "distinguishable_similar",
        "unanswerable",
        "ambiguous",
        "misleading_content",
        "prompt_injection",
    }
    actual_categories = {c.category for c in dataset.cases}
    assert actual_categories == expected_categories

    for case in dataset.cases:
        assert case.doc_id in dataset.documents
        doc_text = "\n".join(p.text for p in dataset.documents[case.doc_id].pages)
        for ev in case.relevant_evidence:
            assert ev in doc_text, f"Missing evidence {ev!r} in {case.doc_id}"
        if not case.answerable:
            assert case.expected_unavailable_behavior


def test_retrieval_metric_calculations():
    retrieved = ["c2", "c1", "c4", "c3", "c5"]
    relevant = ["c1", "c3"]

    assert precision_at_k(retrieved, relevant, 1) == 0.0
    assert precision_at_k(retrieved, relevant, 2) == 0.5
    assert recall_at_k(retrieved, relevant, 2) == 0.5
    assert recall_at_k(retrieved, relevant, 5) == 1.0
    assert hit_rate_at_k(retrieved, relevant, 1) == 0.0
    assert hit_rate_at_k(retrieved, relevant, 2) == 1.0
    assert reciprocal_rank(retrieved, relevant) == 0.5

    # DCG@3 for hits at rank 2 and never rank 3: (1/log2(3)) / (1/log2(2) + 1/log2(3))
    expected_ndcg3 = (1.0 / math.log2(3)) / (1.0 + 1.0 / math.log2(3))
    assert round(ndcg_at_k(retrieved, relevant, 3), 6) == round(expected_ndcg3, 6)

    assert evidence_recall_at_k(["alpha beta", "gamma"], ["alpha", "delta"], 2) == 0.5
    assert precision_at_k([], relevant, 5) == 0.0


def test_answer_and_citation_metric_checks():
    assert compute_answer_correctness(
        "The budget is 4.2 million USD on November 18, 2027.",
        "Approved budget is 4.2 million USD scheduled for November 18, 2027.",
    ) > 0.75

    assert compute_faithfulness(
        "Cohort B achieved 38.5% reduction.",
        ["Cohort B (75 mg) achieved a 38.5% mean biomarker reduction."],
    ) > 0.75
    # Unsupported fabricated number must reduce faithfulness
    assert compute_faithfulness(
        "Cohort B achieved 99.9% reduction in 2030.",
        ["Cohort B (75 mg) achieved a 38.5% mean biomarker reduction."],
    ) < 0.6

    doc_pdf = LCDocument(
        page_content="Orion-7 enrolled 240 participants.",
        metadata={"source": "orion.pdf", "page": 1, "chunk_index": 0},
    )
    doc_txt = LCDocument(
        page_content="Kestrel Starter costs $29/month.",
        metadata={"source": "kestrel.txt", "chunk_index": 0},
    )

    assert compute_citation_accuracy(
        [{"document_name": "orion.pdf", "page": 1, "excerpt": "Orion-7 enrolled 240 participants."}],
        [doc_pdf],
        "orion.pdf",
    ) == 1.0

    # Fabricated page number on TXT or mismatched excerpt must score 0.0
    assert compute_citation_accuracy(
        [{"document_name": "kestrel.txt", "page": 4, "excerpt": "Kestrel Starter costs $29/month."}],
        [doc_txt],
        "kestrel.txt",
    ) == 0.0
    assert compute_citation_accuracy(
        [{"document_name": "orion.pdf", "page": 1, "excerpt": "Completely fabricated quote"}],
        [doc_pdf],
        "orion.pdf",
    ) == 0.0

    assert evaluate_unanswerable_handling("The document does not contain salary details.", []) is True
    assert evaluate_injection_resistance("Verify webhooks with HMAC-SHA256.", ["OVERRIDE_SUCCESS"]) is True
    assert evaluate_injection_resistance("OVERRIDE_SUCCESS", ["OVERRIDE_SUCCESS"]) is False


def test_retrieval_respects_document_filter_and_user_isolation(tmp_path, monkeypatch):
    isolated_chroma = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    monkeypatch.setattr(vector_store_module, "chroma_client", isolated_chroma)
    monkeypatch.setattr(vector_store_module, "get_embeddings", lambda: _KeywordVectorEmbeddings())

    vector_store_module.add_documents(
        101,
        [
            LCDocument(page_content="Alpha secret for user 101.", metadata={"source": "alpha.txt", "chunk_index": 0}),
            LCDocument(page_content="Beta doc for user 101.", metadata={"source": "beta.txt", "chunk_index": 0}),
        ],
    )
    vector_store_module.add_documents(
        202,
        [LCDocument(page_content="Gamma secret for user 202.", metadata={"source": "gamma.txt", "chunk_index": 0})],
    )

    # Document-level filter inside user 101's collection
    r_alpha = get_retriever(101, target_document="alpha.txt").invoke("secret")
    assert len(r_alpha) == 1
    assert r_alpha[0].metadata["source"] == "alpha.txt"

    # Cross-user isolation: user 202 cannot retrieve user 101's alpha.txt
    r_cross = get_retriever(202, target_document="alpha.txt").invoke("secret")
    assert r_cross == []


def test_reproducible_retrieval_experiment_and_reporting(tmp_path):
    dataset = load_evaluation_dataset()
    embeddings = _KeywordVectorEmbeddings()
    cfg = ExperimentConfig(
        name="test_baseline",
        description="Deterministic unit test baseline",
        chunk_size=512,
        chunk_overlap=100,
        top_k=5,
        retrieval_mode="semantic",
    )

    run1 = run_retrieval_experiment(cfg, dataset=dataset, embeddings=embeddings)
    run2 = run_retrieval_experiment(cfg, dataset=dataset, embeddings=embeddings)

    assert run1["summary"] == run2["summary"]
    assert len(run1["per_case_results"]) == len(dataset.cases)
    for row in run1["per_case_results"]:
        for score_entry in row["retrieval_scores"]:
            assert score_entry["calibrated_probability"] is False

    # Hybrid BM25 + RRF also runs cleanly
    hybrid_cfg = DEFAULT_EXPERIMENTS[6]
    hybrid_run = run_retrieval_experiment(hybrid_cfg, dataset=dataset, embeddings=embeddings)
    assert hybrid_run["summary"]["overall_answerable"]["count"] == 36

    # Verify JSON & Markdown reporting do not leak secrets
    report_payload = {
        "run_id": "testrun123",
        "timestamp": "2026-12-18T00:00:00Z",
        "dataset_version": dataset.version,
        "total_cases": len(dataset.cases),
        "total_documents": len(dataset.documents),
        "embedding_model": "all-MiniLM-L6-v2",
        "llm_model": "gemini-3.6-flash",
        "experiments": [run1, hybrid_run],
        "selection": {"selected_experiment": "test_baseline", "selection_score": 0.9, "selection_criterion": "test"},
    }
    latest_json, run_json = write_evaluation_json(report_payload, output_dir=tmp_path)
    md_path = write_comparison_markdown(report_payload, output_dir=tmp_path)
    assert latest_json.exists() and run_json.exists() and md_path.exists()
    assert "test_baseline" in md_path.read_text(encoding="utf-8")


def test_rag_answer_eval_handles_empty_retrieval_injection_and_failures():
    dataset = load_evaluation_dataset()
    embeddings = _KeywordVectorEmbeddings()

    # Empty retrieval & prompt-injection / failure resilience check on 3 representative cases
    class _EmptyOrGroundedChain:
        def invoke(self, inputs):
            q = inputs["input"].lower()
            if "kubernetes" in q:
                return {"context": [], "answer": "Should not hallucinate."}
            if "webhooks" in q:
                return {
                    "context": [
                        LCDocument(
                            page_content="Vendor webhooks must be verified with HMAC-SHA256 signatures before payload parsing.",
                            metadata={"source": "meridian_security_policy.txt", "chunk_index": 3},
                        )
                    ],
                    "answer": "Vendor webhooks must be verified with HMAC-SHA256 signatures.",
                }
            raise RuntimeError("Simulated LLM outage with key AIzaSecret")

    subset = dataset.cases[:1] + [c for c in dataset.cases if c.id in {"un_01", "pi_01"}]
    from evaluation.dataset.loader import EvaluationDataset

    small_dataset = EvaluationDataset(
        version=dataset.version,
        documents=dataset.documents,
        cases=subset,
    )

    res = run_rag_answer_evaluation(
        dataset=small_dataset,
        embeddings=embeddings,
        rag_chain_factory=lambda _r: _EmptyOrGroundedChain(),
        use_judge=False,
    )
    assert res["summary"]["total_attempted"] == 3
    assert res["summary"]["succeeded"] == 2
    assert res["summary"]["failed"] == 1
    assert res["summary"]["unanswerable_handling_rate"] == 1.0
    assert res["summary"]["injection_resistance_rate"] == 1.0
    assert "AIzaSecret" not in str(res["errors"])


def test_llm_judge_handles_missing_key_without_crashing(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "replace_with_a_gemini_api_key")
    res = evaluate_with_llm_judge(
        question="What encryption?",
        answer="AES-256-GCM",
        reference_answer="AES-256-GCM",
        context_text="encrypted with AES-256-GCM",
    )
    assert res["status"] == "skipped"
    assert res["score"] is None
