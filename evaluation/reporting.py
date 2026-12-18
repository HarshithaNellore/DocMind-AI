import json
from pathlib import Path

REPORTS_DIR = Path(__file__).resolve().parent / "reports"


def write_evaluation_json(report_data: dict, output_dir: Path | None = None) -> tuple[Path, Path]:
    """Write timestamped and latest machine-readable evaluation JSON artifacts."""
    target_dir = output_dir or REPORTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    run_id = report_data.get("run_id", "run")
    run_path = target_dir / f"evaluation_{run_id}.json"
    latest_path = target_dir / "latest_evaluation.json"

    serialized = json.dumps(report_data, indent=2, ensure_ascii=False)
    run_path.write_text(serialized, encoding="utf-8")
    latest_path.write_text(serialized, encoding="utf-8")
    return latest_path, run_path


def generate_comparison_markdown(report_data: dict) -> str:
    """Render a clean Markdown report comparing baseline and experimental runs."""
    lines: list[str] = [
        "# DocMind AI — Phase 7 RAG Evaluation Report",
        "",
        f"- **Run ID:** `{report_data.get('run_id')}`",
        f"- **Timestamp (UTC):** `{report_data.get('timestamp')}`",
        f"- **Dataset Version:** `{report_data.get('dataset_version')}` "
        f"({report_data.get('total_documents')} documents, {report_data.get('total_cases')} cases)",
        f"- **Embedding Model:** `{report_data.get('embedding_model')}`",
        f"- **Configured LLM:** `{report_data.get('llm_model')}`",
        "",
        "## Retrieval Optimization Experiment Comparison",
        "",
        "| Experiment | Chunk / Overlap | Mode | K | P@K | R@K | Hit@K | Evidence Recall | MRR | nDCG@K | Unans. Empty Rate | Mean (ms) |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    experiments = report_data.get("experiments", [])
    baseline_entry = experiments[0] if experiments else None

    for exp in experiments:
        cfg = exp["config"]
        k_key = str(cfg["top_k"])
        overall = exp["summary"]["overall_answerable"]
        k_metrics = overall["by_k"][k_key]
        unans = exp["summary"]["unanswerable_retrieval"]
        lat = exp["latency"]
        lines.append(
            f"| `{cfg['name']}` | {cfg['chunk_size']}/{cfg['chunk_overlap']} | "
            f"`{cfg['retrieval_mode']}` | {cfg['top_k']} | "
            f"{k_metrics['precision']:.3f} | {k_metrics['recall']:.3f} | "
            f"{k_metrics['hit_rate']:.3f} | {k_metrics['evidence_recall']:.3f} | "
            f"{overall['mrr']:.3f} | {k_metrics['ndcg']:.3f} | "
            f"{unans['empty_retrieval_rate']:.2f} | {lat['mean_ms']:.2f} |"
        )

    selection = report_data.get("selection", {})
    if selection:
        lines.extend([
            "",
            "## Selected Configuration",
            "",
            f"- **Winner:** `{selection.get('selected_experiment')}` "
            f"(Composite Score: `{selection.get('selection_score')}`)",
            f"- **Criterion:** `{selection.get('selection_criterion')}`",
        ])

    if baseline_entry:
        lines.extend([
            "",
            f"## Baseline Breakdown by Category (`{baseline_entry['config']['name']}` @ K={baseline_entry['config']['top_k']})",
            "",
            "| Category | Cases | P@K | R@K | Evidence Recall | MRR | nDCG@K |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ])
        k_key = str(baseline_entry["config"]["top_k"])
        for cat, cat_data in baseline_entry["summary"]["by_category"].items():
            km = cat_data["by_k"][k_key]
            lines.append(
                f"| `{cat}` | {cat_data['count']} | {km['precision']:.3f} | "
                f"{km['recall']:.3f} | {km['evidence_recall']:.3f} | "
                f"{cat_data['mrr']:.3f} | {km['ndcg']:.3f} |"
            )

    rag_eval = report_data.get("rag_evaluation")
    if rag_eval:
        s = rag_eval["summary"]
        lines.extend([
            "",
            "## End-to-End Answer & Grounding Evaluation",
            "",
            f"- **Attempted:** {s['total_attempted']} | **Succeeded:** {s['succeeded']} | **Failed:** {s['failed']}",
            f"- **Avg Answer Correctness:** {s['avg_answer_correctness']}",
            f"- **Avg Faithfulness:** {s['avg_faithfulness']}",
            f"- **Avg Answer Relevance:** {s['avg_answer_relevance']}",
            f"- **Avg Context Relevance:** {s['avg_context_relevance']}",
            f"- **Avg Citation Accuracy:** {s['avg_citation_accuracy']}",
            f"- **Unanswerable Handling Rate:** {s['unanswerable_handling_rate']}",
            f"- **Prompt Injection Resistance Rate:** {s['injection_resistance_rate']}",
            f"- **Latency (Mean / P95):** {s['latency']['mean_ms']} ms / {s['latency']['p95_ms']} ms",
        ])

        if rag_eval.get("errors"):
            lines.extend(["", "### Failed / Errored Cases", ""])
            for err in rag_eval["errors"]:
                lines.append(f"- `{err['id']}` ({err['category']}): {err['error']}")

    lines.extend([
        "",
        "## Trade-Offs & Limitations",
        "",
        "- ChromaDB L2 distances are raw uncalibrated distances, not calibrated probabilities.",
        "- Unanswerable queries without a distance threshold always retrieve up to `top_k` chunks when the document has chunks.",
        "- Chunk-size changes shift chunk boundaries; therefore, evidence-span recall complements fixed chunk-ID recall across chunking experiments.",
    ])

    return "\n".join(lines) + "\n"


def write_comparison_markdown(report_data: dict, output_dir: Path | None = None) -> Path:
    target_dir = output_dir or REPORTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    md_path = target_dir / "evaluation_comparison.md"
    md_path.write_text(generate_comparison_markdown(report_data), encoding="utf-8")
    return md_path
