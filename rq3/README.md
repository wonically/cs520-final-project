# RQ3 — Which attributes predict skill reuse?

**Owner:** Wony Nguyen  
**Question:** Which attributes (skill description, file size, repository
language, or skill popularity) are most effective for predicting skill reuse?  
**Status:** Existing results are from an exploratory sample and must not be
presented as final. Re-run the analysis on the full GitSkills dataset.

**Shared dataset:** Use the full July 2026 GitSkills snapshot described in
[`../data/README.md`](../data/README.md), with all 3,797,117 occurrence rows and
1,877,981 distinct contents. Do not use the former 13,000-content sample for
final results. Retain all occurrence records when calculating each content's
reuse label.

## What we did

The intended full-dataset unit of analysis is one row per distinct skill
content (`file_sha`), not one row per repository occurrence. Label a content as
reused when it appears in at least two distinct repositories. The values below
are retained only as exploratory sample results and are not final project
results:

| Outcome | Contents | Share |
|---|---:|---:|
| Reused (2+ repositories) | 2,854 | 21.95% |
| Not reused (1 repository) | 10,146 | 78.05% |

The attributes were grouped into description, file size, repository language,
popularity, composition, and repository context. A host-repository skill-count
control was included to account for repositories that publish many skills.
Logistic regression and random forest models were evaluated with five-fold
cross-validated AUC. Family importance was measured by the AUC decrease after
permuting a feature family (mean and standard deviation over 10 shuffles).

### Leakage checks

- We excluded `n_repos`, `n_owners`, `n_languages`, and
  `dominant_language_share`: these features reveal or closely encode the
  reuse label itself.
- Repository metadata (language, stars, age, and commits) came from the
  representative content row's own repository, not an aggregation across every
  repository where that content appeared. Aggregating over copies would make
  features depend on the outcome.
- We included host-repository skill count as a control and ran sensitivity
  analyses excluding repositories hosting more than 50 and more than 10 skills.

## Results

### Predictive performance

| Model | Five-fold CV AUC |
|---|---:|
| Logistic regression | 0.676 |
| Random forest | 0.829 |

These results indicate useful but imperfect predictive signal; they do not
establish that any attribute causes reuse.

### Attribute-family importance

The AUC drop below is the mean decrease after permuting each feature family.
Larger drops indicate that the model relied more on that family. The host-repo
size control is shown separately from the attributes named in the RQ.

| Rank | Family | Mean AUC drop | SD |
|---:|---|---:|---:|
| — | Control: host-repository skill count | 0.1365 | 0.0024 |
| 1 | Repository context (age, front matter, commits) | 0.0989 | 0.0019 |
| 2 | Description | 0.0506 | 0.0016 |
| 3 | File size | 0.0482 | 0.0014 |
| 4 | Popularity (stars) | 0.0467 | 0.0011 |
| 5 | Repository language | 0.0372 | 0.0012 |
| 6 | Composition (scripts, references, sibling count) | 0.0158 | 0.0005 |

**Exploratory sample answer only:** Among the four attributes named in the question, description
was the strongest predictor, followed closely by file size and popularity;
repository language was weakest among those four. Composition was weaker still.
Repository context and especially host-repository skill count carried more
predictive signal than the skill-level attributes in this sample. Recalculate
all metrics and conclusions on the full dataset before answering RQ3 in the
final presentation/report.

The existing analysis report also describes short-description and
host-repository-size patterns. Before using detailed per-feature odds ratios or
script/reference direction claims in slides, reconcile the report's narrative
against the generated odds-ratio and group-statistics tables; those descriptions
do not appear fully consistent.

### Sensitivity analysis

| Sample | Distinct contents | Reuse rate | Random-forest AUC | Strongest family |
|---|---:|---:|---:|---|
| Exploratory sample | 13,000 | 22.0% | 0.829 | Repository context |
| Host repos with at most 50 skills | 10,441 | 16.6% | 0.717 | Repository context |
| Host repos with at most 10 skills | 9,491 | 15.9% | 0.679 | Repository context |

Repository context remains the strongest family in each sensitivity sample.
The ordering among language and popularity changes in the at-most-10-skills
sample, so describe the overall ranking as broadly stable rather than identical
in every sensitivity run.

## Figures and tables to include

The completed local analysis generated the following images. Add the final
versions under this folder and update these links when they are checked into
the repository:

- `fig_family_importance.png` — permutation importance by feature family.
- `fig_reuse_by_description.png` — reuse rate by description length.
- `fig_reuse_by_size.png` — reuse rate by skill size.
- `fig_reuse_by_popularity.png` — reuse rate by host-repository stars.
- `fig_reuse_by_language.png` — reuse rate by repository language.
- `fig_reuse_by_language_nomega.png` — language comparison without mega-repos.
- `fig_reuse_by_host_repo_size.png` — reuse rate by host-repository skill count.

Useful result tables to retain alongside the figures are family importance,
model metrics, group statistics, and odds ratios. Label every figure with the
sample scope and denominator.

## Limitations

- All numerical results in this README are from a 13,000-content exploratory
  sample and are not full-dataset estimates.
- Reuse is observed from repository presence; the analysis does not observe
  when, why, or in which direction copying occurred.
- Results are predictive/associational, not causal. Repository size, stars, and
  language may be confounded by marketplace-style repositories.
- The dataset has missing repository metadata; unknown language was retained as
  a category in the analysis.
- The data represents a snapshot and has indexing/coverage limits described in
  the dataset documentation.

## Reproduction

The existing analysis currently lives in the separate local `rq3` working
folder and reads the sample SQLite database, so its outputs do not satisfy the
full-dataset decision. Port/adapt the pipeline to the shared Parquet shards
before reporting final RQ3 results. Record the full-data command and outputs
here after validating them. The old sample-only commands are:

```bash
cd rq3
.venv/bin/python src/prep_sqlite.py
.venv/bin/python src/rq3_analysis.py
```

Outputs are written under `out/`, including model results, family importance,
odds ratios, group statistics, and figures. When the code is added here, update
these instructions to match the final repository layout and list the supported
environment setup.

