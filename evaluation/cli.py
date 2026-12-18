import argparse
from evaluation.config import DEFAULT_EXPERIMENTS
from evaluation.reporting import write_comparison_markdown, write_evaluation_json
from evaluation.runner import (
    run_experiment_suite,
    run_rag_answer_evaluation,
)


def main():
    parser = argparse.ArgumentParser(description="Run DocMind AI Phase 7 RAG evaluation suite.")
    parser.add_argument(
        "--mode",
        choices=("retrieval", "experiments", "full"),
        default="experiments",
        help="retrieval=baseline only, experiments=all retrieval configs, full=experiments + RAG answers",
    )
    parser.add_argument(
        "--use-judge",
        action="store_true",
        help="Enable optional LLM-as-a-judge scoring during full RAG evaluation.",
    )
    parser.add_argument(
        "--judge-model",
        default=None,
        help="Override LLM judge model name.",
    )
    parser.add_argument(
        "--max-rag-cases",
        type=int,
        default=None,
        help="Optional cap on number of cases for live LLM answer evaluation.",
    )
    args = parser.parse_args()

    experiments = (DEFAULT_EXPERIMENTS[0],) if args.mode == "retrieval" else DEFAULT_EXPERIMENTS
    report = run_experiment_suite(experiments=experiments)

    if args.mode == "full":
        selected_name = report["selection"].get("selected_experiment")
        selected_cfg = next(
            (cfg for cfg in experiments if cfg.name == selected_name),
            DEFAULT_EXPERIMENTS[0],
        )
        report["rag_evaluation"] = run_rag_answer_evaluation(
            config=selected_cfg,
            use_judge=args.use_judge,
            judge_model=args.judge_model,
            max_cases=args.max_rag_cases,
        )

    latest_json, run_json = write_evaluation_json(report)
    md_path = write_comparison_markdown(report)
    print(f"Run ID: {report['run_id']}")
    print(f"Selected config: {report['selection']}")
    print(f"JSON report: {latest_json} ({run_json})")
    print(f"Markdown report: {md_path}")


if __name__ == "__main__":
    main()
