# Screening baseline: Haiku, prompt v1

## Question
How closely does the CV screener agree with expert labels on a fixed set of CVs?

## Setup
- Dataset: 30 synthetic CVs for the fintech backend role, rubric v1 (5 criteria), 150 gold labels.
- Gold labels: scored by me, blind to the screener and to the planted levels.
- Model: claude-haiku-5-5, prompt v1, commit 171218b.

## My prediction
[What you wrote down before the run.]

## Results (original labels)
[Paste the first report table.]

## Label quality
- The five largest disagreements: four were my labelling errors, one was debatable.
- Audit: [N] labels flagged by gap from the planted level, [M] changed.
- Corrections made after seeing screener output are marked adjudicated: [list each, one line why].
- Rater drift: [cv-018 in your own words].

## Results (corrected labels)
[The eval-compare table: original vs rescored.]

## Findings
- Label errors explained about 0.1 of the +1.0 bias. The rest is the screener.
- The screener ranks well (Spearman 0.84) but scores about a point high.
- Every decision disagreement goes the generous way. 5 CVs I would decline were advanced.
- It sometimes names a missing item and still gives a 5 (cv-018).
- Planted vs gold: QWK 0.80, bias +0.32. I label more strictly than the generator wrote.