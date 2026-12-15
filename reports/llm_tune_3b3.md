<!-- eval_llm.py --tune 3b3; v3 SHA-256 254ab5c232170bcf5bb84c4bd44cd02d44c174062fb58c69a96456e89e71487e -->

| ölçüt | kural tabanlı, ayar (28) | LLM'li qwen/qwen3.8-27b, ayar alt kümesi (10) |
|---|---|---|
| R@5 | 0.721 | 0.787 |
| P@5 | 0.582 | 0.650 |
| MRR | 0.720 | 0.906 |
| nDCG@5 | 0.682 | 0.783 |
| S5_ret | 100.0% | 100.0% |
| S6_ret | 50.0% | 100.0% |
| false_reject | 18.2% | 0.0% |
| excl_violation | 0.0% | 0.0% |
| policy | 71.4% | 100.0% |
| turn_p50 | 0.127 | 7.164 |
| turn_p95 | 0.307 | 59.880 |
| citation_precision | — | 94.4% |
| fabricated_rate | — | 12.5% |
| uncited_rate | — | 0.0% |
| llm_answers | — | 8 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 1/1 |
| meta_noted | — | 0/0 |
| requests | — | 22 |
| retries | — | 2 |
| tokens | — | 24881 |
