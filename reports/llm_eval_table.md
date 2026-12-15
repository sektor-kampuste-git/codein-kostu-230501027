<!-- eval_llm.py --final qwen/qwen3.8-27b çıktısı; v3 SHA-256 254ab5c232170bcf5bb84c4bd44cd02d44c174062fb58c69a96456e89e71487e; test 32 soru, ayar 28 -->

| ölçüt | LLM'siz (kural tabanlı analiz) | LLM'li (qwen/qwen3.8-27b) |
|---|---|---|
| R@5 | 0.608 | 0.736 |
| P@5 | 0.512 | 0.624 |
| MRR | 0.740 | 0.834 |
| nDCG@5 | 0.630 | 0.749 |
| S5_ret | 100.0% | 100.0% |
| S6_ret | 75.0% | 25.0% |
| false_reject | 20.0% | 8.0% |
| excl_violation | 47.5% | 0.0% |
| policy | 71.9% | 84.4% |
| turn_p50 | 0.112 | 3.272 |
| turn_p95 | 0.331 | 59.541 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 3.8% |
| llm_answers | — | 26 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 0/0 |
| meta_noted | — | 0/0 |
| requests | — | 66 |
| retries | — | 2 |
| tokens | — | 80808 |

