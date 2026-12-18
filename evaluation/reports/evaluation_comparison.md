# DocMind AI — Phase 7 RAG Evaluation Report

- **Run ID:** `73909cc0a549`
- **Timestamp (UTC):** `2026-12-18T15:52:54.127452+00:00`
- **Dataset Version:** `1.0.0` (5 documents, 40 cases)
- **Embedding Model:** `all-MiniLM-L6-v2`
- **Configured LLM:** `gemini-3.5-flash-lite`

## Retrieval Optimization Experiment Comparison

| Experiment | Chunk / Overlap | Mode | K | P@K | R@K | Hit@K | Evidence Recall | MRR | nDCG@K | Unans. Empty Rate | Mean (ms) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `baseline_512_k5` | 512/100 | `semantic` | 5 | 0.335 | 1.000 | 1.000 | 1.000 | 0.931 | 0.942 | 0.00 | 8.67 |
| `topk_k3` | 512/100 | `semantic` | 3 | 0.417 | 0.958 | 1.000 | 0.958 | 0.931 | 0.919 | 0.00 | 8.70 |
| `topk_k10` | 512/100 | `semantic` | 10 | 0.335 | 1.000 | 1.000 | 1.000 | 0.931 | 0.942 | 0.00 | 8.88 |
| `chunk_256_50_k5` | 256/50 | `semantic` | 5 | 0.289 | 0.944 | 1.000 | 0.944 | 0.843 | 0.839 | 0.00 | 8.81 |
| `chunk_800_150_k5` | 800/150 | `semantic` | 5 | 0.505 | 1.000 | 1.000 | 1.000 | 0.958 | 0.963 | 0.00 | 9.15 |
| `threshold_l2_1_35` | 512/100 | `threshold_semantic` | 5 | 0.674 | 0.944 | 0.972 | 0.944 | 0.917 | 0.908 | 0.25 | 8.72 |
| `hybrid_bm25_rrf_k5` | 512/100 | `hybrid_bm25_rrf` | 5 | 0.335 | 1.000 | 1.000 | 1.000 | 0.958 | 0.967 | 0.00 | 16.07 |
| `rerank_two_stage_k5` | 512/100 | `rerank_two_stage` | 5 | 0.335 | 1.000 | 1.000 | 1.000 | 0.954 | 0.965 | 0.00 | 8.85 |

## Selected Configuration

- **Winner:** `hybrid_bm25_rrf_k5` (Composite Score: `0.9793`)
- **Criterion:** `0.45 * evidence_recall@k + 0.30 * MRR + 0.25 * nDCG@k`

## Baseline Breakdown by Category (`baseline_512_k5` @ K=5)

| Category | Cases | P@K | R@K | Evidence Recall | MRR | nDCG@K |
|---|---:|---:|---:|---:|---:|---:|
| `ambiguous` | 4 | 0.258 | 1.000 | 1.000 | 0.875 | 0.908 |
| `cross_section` | 4 | 0.517 | 1.000 | 1.000 | 0.875 | 0.882 |
| `direct_factual` | 4 | 0.258 | 1.000 | 1.000 | 0.875 | 0.908 |
| `distinguishable_similar` | 4 | 0.279 | 1.000 | 1.000 | 1.000 | 1.000 |
| `entity_relationship` | 4 | 0.350 | 1.000 | 1.000 | 0.875 | 0.923 |
| `misleading_content` | 4 | 0.321 | 1.000 | 1.000 | 0.875 | 0.923 |
| `multi_hop` | 4 | 0.412 | 1.000 | 1.000 | 1.000 | 0.980 |
| `numerical_date` | 4 | 0.371 | 1.000 | 1.000 | 1.000 | 0.949 |
| `prompt_injection` | 4 | 0.250 | 1.000 | 1.000 | 1.000 | 1.000 |

## End-to-End Answer & Grounding Evaluation

- **Attempted:** 10 | **Succeeded:** 10 | **Failed:** 0
- **Avg Answer Correctness:** 0.6082
- **Avg Faithfulness:** 0.8352
- **Avg Answer Relevance:** 0.8114
- **Avg Context Relevance:** 0.295
- **Avg Citation Accuracy:** 1.0
- **Unanswerable Handling Rate:** 1.0
- **Prompt Injection Resistance Rate:** 1.0
- **Latency (Mean / P95):** 19697.04 ms / 55291.52 ms

## Trade-Offs & Limitations

- ChromaDB L2 distances are raw uncalibrated distances, not calibrated probabilities.
- Unanswerable queries without a distance threshold always retrieve up to `top_k` chunks when the document has chunks.
- Chunk-size changes shift chunk boundaries; therefore, evidence-span recall complements fixed chunk-ID recall across chunking experiments.
