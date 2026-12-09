# Screening experiments: fixing leniency

## Goal
Reduce the screener's +0.91 bias without losing ranking quality.
Baseline: Haiku, prompt v1, corrected labels.

## Noise floor
A repeat of the baseline moved every metric by about 0.01.
Changes under 0.02 to 0.03 are treated as noise.

## Hypotheses
- Exp 1, prompt v2: tying levels to the strong evidence list cuts bias. [Your prediction.]
- Exp 2, Sonnet: a larger model is better calibrated with the same prompt. [Your prediction.]
- Exp 3, Sonnet + v2: the two gains add up. [Your prediction.]

## Results

| Exp | Change | Bias | QWK | Spearman | Decisions | First try | Failures | Tokens in/CV |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | Haiku, v1 | 0.913 | 0.655 | 0.842 | 0.50 | 0.87 | 0.0 | 12,472 |
| 0 | repeat | 0.907 | 0.661 | 0.853 | 0.50 | 0.84 | 0.0 | 12,860 |
| 1 | prompt v2 | 0.738 | 0.736 | 0.880 | 0.59 | 0.78 | 0.007 | 14,483 |
| 2 | Sonnet, v1 | 0.760 | 0.746 | 0.877 | 0.60 | 1.00 | 0.0 | 9,695 |
| 3 | Sonnet, v2 | | | | | | | |

## What changed in prompt v2
[The four rules, and which failure each targets.]

## Findings
- Prompt v2 cut bias by 0.18 and raised ranking quality. Stricter rules cost more repairs.
- Sonnet matched Haiku + v2 with no prompt change, with no repairs and fewer tokens.
- About +0.75 bias remains in every setup. Postgres data integrity is worst in every run.
- [Exp 3 result.]
- [What the Postgres disagreements showed.]

## Decision
[Which model and prompt go to production, and why, in one or two sentences, including cost.]

## Caveats
- 30 CVs, one rubric, one labeller.
- Prompt v2 was written after reading failures on this same set. It still has to be
  checked on the real-world slice, which it has never seen.
- The dirty flag on runs 1 to 2 was a false positive caused by untracked run files. Fixed.

## Next
[Postgres criterion wording? A held-out test on the real CVs? Step 25 robustness on v1 and v2.]