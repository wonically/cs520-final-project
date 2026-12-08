# RQ2 — How often does reuse cross programming languages?

**Owner:** Duc Anh Vu  
**Question:** How frequently are identical skills reused across repositories
with different programming languages?  
**Status:** Results and analysis details not yet available in this repository.

**Shared sample:** Use the 13,000 `file_sha` values in
[`../data/sample_file_sha.txt`](../data/sample_file_sha.txt), retaining every
repository occurrence and its language metadata. Follow
[`../data/README.md`](../data/README.md) to obtain and verify the shared source
data. Do not independently resample.

This README is the collection point for the completed RQ2 analysis. Fill it
from the actual queries, tables, and figures; do not infer missing values.

## What we did

Document enough detail for a teammate to explain and reproduce the analysis:

- **Dataset and scope:** dataset/sample version, snapshot date, repositories
  included, and any filters.
- **Unit of analysis:** explain how identical skill contents were identified
  and how each content was linked to its repository occurrences.
- **Reuse definition:** state whether the cross-language analysis is restricted
  to skills found in at least two distinct repositories.
- **Language definition:** identify the repository-language field used, how
  missing/unknown language values were handled, and whether repositories with
  multiple languages are represented by a primary language.
- **Classification:** state exactly when reuse is counted as same-language or
  cross-language.
- **Analysis:** describe the denominators and summaries/plots used, including
  how language-pair counts were calculated.
- **Tools and reproduction:** list scripts/notebooks, dependencies, and exact
  commands to reproduce the results.

## Results

Add verified estimates and always give counts alongside percentages:

- Reused skill contents analyzed: **pending**
- Contents with known language metadata: **pending**
- Same-language reuse: **pending** (count / denominator / share)
- Cross-language reuse: **pending** (count / denominator / share)
- Missing/unknown language coverage: **pending**
- Most common language pairs or groups, if sample sizes support reporting:
  **pending**
- Short direct answer to RQ2: **pending**

Explain whether “frequency” means a share of reused skill contents, a share of
repository pairs, or another denominator. Do not mix these measures.

## Figures and tables

Add final images/tables here and link them with captions:

- [ ] Same-language versus cross-language reuse, with denominator and
      language-data coverage.
- [ ] Language-pair heatmap or bar chart, only if cells have adequate counts.
- [ ] Summary table of counts, shares, and missing-language handling.

No RQ2 figure or result file has been supplied in the starter repository yet.

## Interpretation and caveats

Discuss whether cross-language reuse is common, what the language field can and
cannot establish, and how missing or dominant-language metadata affects the
result. Repository language is not necessarily the language of a skill or proof
that a skill was intentionally transferred between language communities.

## Reproducibility and source files

Record paths to the final analysis code, input-data instructions (do not commit
large or restricted data without team approval), and generated outputs. Include
the exact command and expected output filenames.

