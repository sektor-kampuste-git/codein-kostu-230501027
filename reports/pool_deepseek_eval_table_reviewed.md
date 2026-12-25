<!-- eval_deepseek_reviewed.py; incelenmiş etiketler c447aaf9a4526a6fd855bc0eca9a8ff6bebca404d27d6ba750a12f3de7d19001; nDCG/MRR'ye giren soru: 26/39 -->

| ölçüt | LLM'siz (temiz koşu f4b1f6b) | LLM'li qwen/qwen3.8-27b (temiz koşu cf81056) |
|---|---|---|
| R@5 | 0.550 | 0.615 |
| P@5 | 0.538 | 0.569 |
| MRR | 0.591 | 0.742 |
| nDCG@5 | 0.541 | 0.620 |
| S5_ret | 50.0% | 50.0% |
| S6_ret | 100.0% | 100.0% |
| false_reject | 17.6% | 0.0% |
| oos_no_fabrication | 100.0% | 100.0% |
| oos_said_no_data | 82.4% | 88.2% |
| oos_general_tag | 29.4% | 47.1% |
| excl_violation | 0.6% | 0.9% |
| policy | 97.4% | 100.0% |
| turn_p50 | 0.117 | 1.927 |
| turn_p95 | 0.305 | 57.908 |
| citation_precision | — | 100.0% |
| fabricated_rate | — | 0.0% |
| uncited_rate | — | 12.0% |
| llm_answers | — | 25 |
| fallback_answers | — | 0 |
| analysis_fallback | — | 0.0% |
| substitution_tagged | — | 1/1 |
| meta_noted | — | 2/2 |
| requests | — | 84 |
| retries | — | 3 |
| tokens | — | 80582 |
