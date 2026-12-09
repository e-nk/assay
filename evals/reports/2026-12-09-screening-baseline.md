❯ uv run assay eval-screening
## Screening eval: 20261209-020104-screening-claude-haiku-5-5

Commit `171218b` (dirty: False), model `claude-haiku-5-5`, rubric v1, prompt `6b86045da1d8`.

| Scope | n | exact | within_one | mae | bias | spearman | qwk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **overall** | 150 | 0.42 | 0.673 | 1.06 | 1.007 | 0.791 | 0.599 |
| python_api_services | 30 | 0.467 | 0.733 | 0.933 | 0.867 | 0.724 | 0.641 |
| postgres_data_integrity | 30 | 0.333 | 0.5 | 1.433 | 1.433 | 0.787 | 0.442 |
| event_driven_workers | 30 | 0.5 | 0.833 | 0.733 | 0.667 | 0.848 | 0.777 |
| production_ownership | 30 | 0.433 | 0.567 | 1.067 | 0.933 | 0.83 | 0.587 |
| payments_domain | 30 | 0.367 | 0.733 | 1.133 | 1.133 | 0.721 | 0.554 |
| planted vs gold | 150 | 0.38 | 0.86 | 0.787 | 0.413 | 0.825 | 0.754 |

**Recommendation agreement:** 0.467 over 30 CVs

Decision disagreements (yours -> screener's):

- decline -> advance
- decline -> advance
- decline -> advance
- decline -> advance
- decline -> advance
- decline -> review
- decline -> review
- decline -> review
- review -> advance
- review -> advance
- review -> advance
- review -> advance
- review -> advance
- review -> advance
- review -> advance
- review -> advance

**Reliability:** failure rate 0.0, first-try 0.867, crashed CVs 0
**Latency per CV:** median 3.75s, p90 5.11s
**Tokens per CV:** 12472 in, 1879 out

Saved run to ../evals/runs/20261209-020104-screening-claude-haiku-5-5.json