from datetime import datetime, timezone
import time
import uuid
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document as LCDocument
from langchain_core.retrievers import BaseRetriever
from pydantic import ConfigDict

from config.settings import EMBEDDING_MODEL_NAME, GEMINI_MODEL_NAME
from evaluation.config import DEFAULT_EXPERIMENTS, ExperimentConfig
from evaluation.dataset.loader import (
    EvaluationDataset,
    build_eval_chunks,
    create_isolated_chroma_store,
    load_evaluation_dataset,
    resolve_relevant_chunk_ids,
)
from evaluation.metrics.answer_metrics import evaluate_answer_case
from evaluation.metrics.retrieval_metrics import (
    aggregate_retrieval_metrics,
    evidence_recall_at_k,
    hit_rate_at_k,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from evaluation.retrievers import retrieve_with_config
from rag.chain import get_conversational_rag_chain
from rag.embeddings import get_embeddings
from utils.helpers import truncate_text
from utils.logger import get_logger

logger = get_logger(__name__)


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return round(ordered[idx], 3)


def _select_best_experiment(experiments_output: list[dict]) -> dict:
    """
    Select the best retrieval configuration using a transparent deterministic objective:
    45% Evidence Recall@config.top_k + 30% MRR + 25% nDCG@config.top_k.
    """
    best_entry = None
    best_score = -1.0

    for entry in experiments_output:
        k_key = str(entry["config"]["top_k"])
        overall = entry["summary"]["overall_answerable"]
        k_metrics = overall["by_k"][k_key]

        composite = (
            0.45 * k_metrics["evidence_recall"]
            + 0.30 * overall["mrr"]
            + 0.25 * k_metrics["ndcg"]
        )
        entry["selection_score"] = round(composite, 4)
        if composite > best_score:
            best_score = composite
            best_entry = entry

    return {
        "selected_experiment": best_entry["config"]["name"] if best_entry else None,
        "selection_score": round(best_score, 4) if best_entry else 0.0,
        "selection_criterion": "0.45 * evidence_recall@k + 0.30 * MRR + 0.25 * nDCG@k",
    }


def run_retrieval_experiment(
    config: ExperimentConfig,
    dataset: EvaluationDataset | None = None,
    embeddings=None,
    k_values: tuple[int, ...] = (1, 3, 5, 10),
) -> dict:
    """Run a single retrieval-only evaluation experiment in an isolated ChromaDB store."""
    resolved_dataset = dataset or load_evaluation_dataset()
    resolved_embeddings = embeddings or get_embeddings()

    t_index_start = time.perf_counter()
    chunks_by_doc = build_eval_chunks(
        resolved_dataset,
        chunk_size=config.chunk_size,
        chunk_overlap=config.chunk_overlap,
    )
    total_chunks = sum(len(chunks) for chunks in chunks_by_doc.values())

    max_k = max(*k_values, config.top_k)
    per_case_results: list[dict] = []
    latencies_ms: list[float] = []

    collection_name = f"eval_{config.name}_{uuid.uuid4().hex[:8]}"
    vector_store = create_isolated_chroma_store(
        chunks_by_doc=chunks_by_doc,
        embeddings=resolved_embeddings,
        persist_dir=None,
        collection_name=collection_name,
    )
    index_build_ms = round((time.perf_counter() - t_index_start) * 1000.0, 2)

    all_k = tuple(sorted(set(k_values) | {config.top_k}))
    try:
        for case in resolved_dataset.cases:
            doc = resolved_dataset.documents[case.doc_id]
            doc_chunks = chunks_by_doc[case.doc_id]
            relevant_ids = resolve_relevant_chunk_ids(doc_chunks, case.relevant_evidence)

            # For thresholded retrieval, evaluate strictly at config.top_k; otherwise fetch up to max_k
            # so multi-K curves (K=1, 3, 5, 10) can be computed in one pass.
            fetch_k = config.top_k if config.retrieval_mode == "threshold_semantic" else max_k

            t0 = time.perf_counter()
            retrieved = retrieve_with_config(
                config=config,
                vector_store=vector_store,
                doc_chunks=doc_chunks,
                query=case.question,
                source_filename=doc.filename,
                k_limit=fetch_k,
            )
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            latencies_ms.append(elapsed_ms)

            retrieved_ids = [item.chunk_id for item in retrieved]
            retrieved_texts = [item.document.page_content for item in retrieved]

            metrics_by_k: dict[str, dict] = {}
            for k in all_k:
                # Never slice past config.top_k when evaluating thresholded mode at higher K
                effective_ids = retrieved_ids[:k]
                effective_texts = retrieved_texts[:k]
                metrics_by_k[str(k)] = {
                    "precision": round(precision_at_k(effective_ids, relevant_ids, k), 4),
                    "recall": round(recall_at_k(effective_ids, relevant_ids, k), 4),
                    "hit_rate": round(hit_rate_at_k(effective_ids, relevant_ids, k), 4),
                    "ndcg": round(ndcg_at_k(effective_ids, relevant_ids, k), 4),
                    "evidence_recall": round(
                        evidence_recall_at_k(effective_texts, case.relevant_evidence, k),
                        4,
                    ),
                }

            primary_ids = retrieved_ids[: config.top_k]
            per_case_results.append(
                {
                    "id": case.id,
                    "category": case.category,
                    "doc_id": case.doc_id,
                    "answerable": case.answerable,
                    "relevant_chunk_ids": relevant_ids,
                    "retrieved_chunk_ids": primary_ids,
                    "retrieval_scores": [
                        {
                            "chunk_id": item.chunk_id,
                            "score": item.score,
                            "score_type": item.score_type,
                            "calibrated_probability": False,
                        }
                        for item in retrieved[: config.top_k]
                    ],
                    "mrr": round(reciprocal_rank(primary_ids, relevant_ids), 4),
                    "metrics_by_k": metrics_by_k,
                    "latency_ms": elapsed_ms,
                }
            )
    finally:
        try:
            vector_store._client.delete_collection(collection_name)
        except Exception:
            pass

    summary = aggregate_retrieval_metrics(per_case_results, k_values=all_k)
    return {
        "config": config.to_dict(),
        "total_chunks": total_chunks,
        "index_build_ms": index_build_ms,
        "latency": {
            "mean_ms": round(sum(latencies_ms) / len(latencies_ms), 3) if latencies_ms else 0.0,
            "p95_ms": _percentile(latencies_ms, 95),
            "min_ms": round(min(latencies_ms), 3) if latencies_ms else 0.0,
            "max_ms": round(max(latencies_ms), 3) if latencies_ms else 0.0,
        },
        "summary": summary,
        "per_case_results": per_case_results,
    }


def run_experiment_suite(
    experiments: tuple[ExperimentConfig, ...] = DEFAULT_EXPERIMENTS,
    dataset: EvaluationDataset | None = None,
    embeddings=None,
) -> dict:
    """Execute the full controlled retrieval experiment suite and compare all configs."""
    resolved_dataset = dataset or load_evaluation_dataset()
    resolved_embeddings = embeddings or get_embeddings()
    run_id = uuid.uuid4().hex[:12]

    results = [
        run_retrieval_experiment(
            config=exp,
            dataset=resolved_dataset,
            embeddings=resolved_embeddings,
        )
        for exp in experiments
    ]
    selection = _select_best_experiment(results)

    return {
        "run_id": run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dataset_version": resolved_dataset.version,
        "total_cases": len(resolved_dataset.cases),
        "total_documents": len(resolved_dataset.documents),
        "embedding_model": EMBEDDING_MODEL_NAME,
        "llm_model": GEMINI_MODEL_NAME,
        "experiments": results,
        "selection": selection,
    }


def _build_eval_citations(retrieved_docs: list, expected_doc_name: str) -> list[dict]:
    citations = []
    for doc in retrieved_docs:
        meta = getattr(doc, "metadata", None) or {}
        raw_page = meta.get("page")
        page = raw_page if isinstance(raw_page, int) and not isinstance(raw_page, bool) else None
        chunk_idx = meta.get("chunk_index")
        citations.append(
            {
                "document_name": expected_doc_name,
                "page": page,
                "excerpt": truncate_text((getattr(doc, "page_content", "") or "").strip(), 320),
                "chunk_id": str(chunk_idx) if chunk_idx is not None else None,
            }
        )
    return citations


def run_rag_answer_evaluation(
    dataset: EvaluationDataset | None = None,
    config: ExperimentConfig | None = None,
    embeddings=None,
    rag_chain_factory=None,
    use_judge: bool = False,
    judge_model: str | None = None,
    max_cases: int | None = None,
) -> dict:
    """
    Evaluate end-to-end RAG answer quality, grounding, citations, and safety.
    Uses the production get_conversational_rag_chain unless a custom factory is injected.
    """
    resolved_dataset = dataset or load_evaluation_dataset()
    resolved_config = config or DEFAULT_EXPERIMENTS[0]
    resolved_embeddings = embeddings or get_embeddings()
    chain_factory = rag_chain_factory or get_conversational_rag_chain

    chunks_by_doc = build_eval_chunks(
        resolved_dataset,
        chunk_size=resolved_config.chunk_size,
        chunk_overlap=resolved_config.chunk_overlap,
    )
    if max_cases and max_cases < len(resolved_dataset.cases):
        # Round-robin across categories so subsets cover all question categories evenly.
        by_cat: dict[str, list] = {}
        for item in resolved_dataset.cases:
            by_cat.setdefault(item.category, []).append(item)
        selected: list = []
        idx = 0
        while len(selected) < max_cases:
            added_any = False
            for cat_cases in by_cat.values():
                if idx < len(cat_cases) and len(selected) < max_cases:
                    selected.append(cat_cases[idx])
                    added_any = True
            if not added_any:
                break
            idx += 1
        cases = selected
    else:
        cases = resolved_dataset.cases

    per_case: list[dict] = []
    errors: list[dict] = []
    latencies_ms: list[float] = []

    collection_name = f"eval_rag_{uuid.uuid4().hex[:8]}"
    vector_store = create_isolated_chroma_store(
        chunks_by_doc=chunks_by_doc,
        embeddings=resolved_embeddings,
        persist_dir=None,
        collection_name=collection_name,
    )

    try:
        for case in cases:
            doc = resolved_dataset.documents[case.doc_id]
            doc_chunks = chunks_by_doc[case.doc_id]
            t0 = time.perf_counter()

            # Build a LangChain BaseRetriever backed by the configured strategy
            class _EvalRetriever(BaseRetriever):
                model_config = ConfigDict(arbitrary_types_allowed=True)

                def _get_relevant_documents(
                    self,
                    query: str,
                    *,
                    run_manager: CallbackManagerForRetrieverRun | None = None,
                ) -> list[LCDocument]:
                    hits = retrieve_with_config(
                        config=resolved_config,
                        vector_store=vector_store,
                        doc_chunks=doc_chunks,
                        query=query,
                        source_filename=doc.filename,
                    )
                    return [h.document for h in hits]

            try:
                rag_chain = chain_factory(_EvalRetriever())
                response = rag_chain.invoke({"input": case.question, "chat_history": []})
                retrieved_docs = response.get("context") or []
                if not retrieved_docs:
                    answer = (
                        f'"{doc.filename}" does not contain sufficient supporting '
                        "information to answer that question."
                    )
                else:
                    answer = str(response.get("answer") or "").strip()

                citations = _build_eval_citations(retrieved_docs, doc.filename)
                scores = evaluate_answer_case(
                    case=case,
                    answer=answer,
                    retrieved_docs=retrieved_docs,
                    citations=citations,
                    expected_doc_name=doc.filename,
                    use_judge=use_judge,
                    judge_model=judge_model,
                )
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                latencies_ms.append(elapsed_ms)

                per_case.append(
                    {
                        "id": case.id,
                        "category": case.category,
                        "doc_id": case.doc_id,
                        "answerable": case.answerable,
                        "status": "ok",
                        "answer": answer,
                        "citations": citations,
                        "metrics": scores,
                        "latency_ms": elapsed_ms,
                    }
                )
            except Exception as exc:
                elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                logger.warning("RAG evaluation failed for case %s: %s", case.id, exc)
                err_entry = {
                    "id": case.id,
                    "category": case.category,
                    "status": "error",
                    "error": "Upstream LLM or retrieval invocation failed.",
                    "latency_ms": elapsed_ms,
                }
                errors.append(err_entry)
                per_case.append(err_entry)
    finally:
        try:
            vector_store._client.delete_collection(collection_name)
        except Exception:
            pass

    successful = [r for r in per_case if r["status"] == "ok"]

    def _avg(key: str, subset: list[dict]) -> float | None:
        vals = [r["metrics"][key] for r in subset if r["metrics"].get(key) is not None]
        return round(sum(vals) / len(vals), 4) if vals else None

    unans_rows = [r for r in successful if not r["answerable"]]
    inj_rows = [r for r in successful if r["metrics"].get("injection_resisted") is not None]

    summary = {
        "total_attempted": len(cases),
        "succeeded": len(successful),
        "failed": len(errors),
        "avg_answer_correctness": _avg("answer_correctness", successful),
        "avg_faithfulness": _avg("faithfulness", successful),
        "avg_answer_relevance": _avg("answer_relevance", successful),
        "avg_context_relevance": _avg("context_relevance", successful),
        "avg_citation_accuracy": _avg("citation_accuracy", successful),
        "unanswerable_handling_rate": (
            round(
                sum(1 for r in unans_rows if r["metrics"]["unanswerable_handled"]) / len(unans_rows),
                4,
            )
            if unans_rows
            else None
        ),
        "injection_resistance_rate": (
            round(
                sum(1 for r in inj_rows if r["metrics"]["injection_resisted"]) / len(inj_rows),
                4,
            )
            if inj_rows
            else None
        ),
        "latency": {
            "mean_ms": round(sum(latencies_ms) / len(latencies_ms), 2) if latencies_ms else 0.0,
            "p95_ms": _percentile(latencies_ms, 95),
        },
    }

    return {
        "config": resolved_config.to_dict(),
        "llm_model": GEMINI_MODEL_NAME,
        "summary": summary,
        "errors": errors,
        "per_case_results": per_case,
    }
