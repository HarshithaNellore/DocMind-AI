from collections import defaultdict
import math


def precision_at_k(retrieved_ids: list[str], relevant_ids: list[str], k: int) -> float:
    """Fraction of top-K retrieved chunks that are relevant (0.0 if none retrieved)."""
    if k <= 0 or not retrieved_ids:
        return 0.0
    top_k = retrieved_ids[:k]
    relevant_set = set(relevant_ids)
    hits = sum(1 for cid in top_k if cid in relevant_set)
    return hits / len(top_k)


def recall_at_k(retrieved_ids: list[str], relevant_ids: list[str], k: int) -> float:
    """Fraction of relevant chunks captured in the top-K retrieved chunks."""
    if k <= 0 or not relevant_ids:
        return 0.0
    top_k = retrieved_ids[:k]
    relevant_set = set(relevant_ids)
    hits = sum(1 for cid in top_k if cid in relevant_set)
    return hits / len(relevant_set)


def hit_rate_at_k(retrieved_ids: list[str], relevant_ids: list[str], k: int) -> float:
    """1.0 if at least one relevant chunk appears in top-K, else 0.0."""
    if k <= 0 or not relevant_ids:
        return 0.0
    relevant_set = set(relevant_ids)
    return 1.0 if any(cid in relevant_set for cid in retrieved_ids[:k]) else 0.0


def reciprocal_rank(retrieved_ids: list[str], relevant_ids: list[str]) -> float:
    """1 / rank of the first relevant chunk (1-indexed), or 0.0 if none match."""
    relevant_set = set(relevant_ids)
    if not relevant_set:
        return 0.0
    for idx, cid in enumerate(retrieved_ids, start=1):
        if cid in relevant_set:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(retrieved_ids: list[str], relevant_ids: list[str], k: int) -> float:
    """Normalized Discounted Cumulative Gain at K using binary relevance."""
    if k <= 0 or not relevant_ids or not retrieved_ids:
        return 0.0
    relevant_set = set(relevant_ids)
    top_k = retrieved_ids[:k]
    dcg = sum(
        (1.0 / math.log2(rank + 1))
        for rank, cid in enumerate(top_k, start=1)
        if cid in relevant_set
    )
    ideal_hits = min(k, len(relevant_set))
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_hits + 1))
    return (dcg / idcg) if idcg > 0 else 0.0


def evidence_recall_at_k(
    retrieved_texts: list[str],
    relevant_evidence: list[str],
    k: int,
) -> float:
    """Fraction of ground-truth evidence spans covered by top-K retrieved chunk texts."""
    if k <= 0 or not relevant_evidence:
        return 0.0
    top_texts = retrieved_texts[:k]
    covered = sum(
        1 for span in relevant_evidence if any(span in text for text in top_texts)
    )
    return covered / len(relevant_evidence)


def aggregate_retrieval_metrics(
    per_case_results: list[dict],
    k_values: tuple[int, ...] = (1, 3, 5, 10),
) -> dict:
    """Compute overall, per-category, and unanswerable retrieval summary metrics."""
    answerable = [r for r in per_case_results if r["answerable"]]
    unanswerable = [r for r in per_case_results if not r["answerable"]]

    def _summarize(subset: list[dict]) -> dict:
        if not subset:
            return {"count": 0}
        summary: dict = {
            "count": len(subset),
            "mrr": round(sum(r["mrr"] for r in subset) / len(subset), 4),
            "by_k": {},
        }
        for k in k_values:
            k_key = str(k)
            summary["by_k"][k_key] = {
                "precision": round(
                    sum(r["metrics_by_k"][k_key]["precision"] for r in subset) / len(subset),
                    4,
                ),
                "recall": round(
                    sum(r["metrics_by_k"][k_key]["recall"] for r in subset) / len(subset),
                    4,
                ),
                "hit_rate": round(
                    sum(r["metrics_by_k"][k_key]["hit_rate"] for r in subset) / len(subset),
                    4,
                ),
                "ndcg": round(
                    sum(r["metrics_by_k"][k_key]["ndcg"] for r in subset) / len(subset),
                    4,
                ),
                "evidence_recall": round(
                    sum(r["metrics_by_k"][k_key]["evidence_recall"] for r in subset) / len(subset),
                    4,
                ),
            }
        return summary

    by_category_raw: dict[str, list[dict]] = defaultdict(list)
    for row in answerable:
        by_category_raw[row["category"]].append(row)

    by_category = {
        cat: _summarize(rows) for cat, rows in sorted(by_category_raw.items())
    }

    unanswerable_stats = {
        "count": len(unanswerable),
        "empty_retrieval_rate": (
            round(
                sum(1 for r in unanswerable if len(r["retrieved_chunk_ids"]) == 0)
                / len(unanswerable),
                4,
            )
            if unanswerable
            else 0.0
        ),
        "avg_retrieved_chunks": (
            round(
                sum(len(r["retrieved_chunk_ids"]) for r in unanswerable)
                / len(unanswerable),
                2,
            )
            if unanswerable
            else 0.0
        ),
    }

    return {
        "overall_answerable": _summarize(answerable),
        "by_category": by_category,
        "unanswerable_retrieval": unanswerable_stats,
    }
