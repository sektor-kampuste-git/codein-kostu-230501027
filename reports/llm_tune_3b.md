<!-- eval_llm.py --tune 3b; v3 SHA-256 254ab5c232170bcf5bb84c4bd44cd02d44c174062fb58c69a96456e89e71487e -->

| ölçüt | kural tabanlı, ayar (28) | LLM'li qwen/qwen3.8-27b, ayar alt kümesi (10) |
|---|---|---|
| R@5 | 0.721 | 0.662 |
| P@5 | 0.582 | 0.575 |
| MRR | 0.720 | 0.781 |
| nDCG@5 | 0.682 | 0.658 |
| S5_ret | 100.0% | 100.0% |
| S6_ret | 50.0% | 100.0% |
| false_reject | 18.2% | 12.5% |
| excl_violation | 0.0% | 0.0% |
| policy | 71.4% | 90.0% |
| turn_p50 | 0.118 | 2.556 |
| turn_p95 | 0.304 | 59.558 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 0.0% |
| llm_answers | — | 7 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 1/1 |
| meta_noted | — | 0/0 |
| requests | — | 22 |
| retries | — | 3 |
| tokens | — | 23616 |
