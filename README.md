# Skill Reuse in GitSkills — Replication Package

This repository contains the analysis code, result tables, and figures for a
study of agent-skill reuse across GitHub repositories. It is the replication
package for the CS 520 final project; the report and presentation slides are
submitted separately through Canvas.

**Team:** Olive Do (RQ1) · Duc Anh Vu (RQ2) · Wony Nguyen (RQ3)

## Study overview

We analyzed the full July 2026 GitSkills snapshot: 3,797,117 file occurrences
collapsing to 1,877,981 distinct byte-identical skill contents across 282,200
repositories.

| Question | Answer |
|---|---|
| **RQ1.** Is reuse broadly distributed or concentrated? | Concentrated. 83.70% of contents appear in one repository; the top 5% of reused contents account for 48.19% of reuse appearances (Gini 0.650). |
| **RQ2.** How often do identical skills cross programming languages? | 50.62% of reused contents appear in repositories with two or more known primary languages, below a randomized-label baseline of 72.96% (*p* = 0.0002). |
| **RQ3.** Which attributes predict reuse? | Host-repository skill count, included separately as a control feature, ranks highest (mean AUC drop 0.267); the four named attributes have modest mean drops (0.037–0.056) and unstable rankings. |

The full methodology, interpretation, and threats to validity are presented in
the project report.

## Dataset

- **Source:** [GitSkills on Hugging Face](https://huggingface.co/datasets/mvaccargiu/gitskills)
- **Snapshot:** July 2026, downloaded 9 December 2026
- **Revision:** `ebab17454a7c236f8f26b183567f1a126f42e3f8`
- **Format:** Parquet — 31 artifact shards and 1 repository-metadata shard
- **Scope:** 3,797,117 rows, 1,877,981 distinct `file_sha`, 282,200 repositories

The dataset is approximately 6.5 GB and is not included in this repository.
Download the specified revision and arrange the files as follows:

```text
data-full/
├── artifacts/part-00000.parquet … part-00030.parquet
└── repos/part-00000.parquet
```

The download command requires `huggingface_hub`, pinned in
`rq2/requirements.txt`. Create the RQ2 environment first (see the Environment
section), then run:

```bash
rq2/.venv/bin/python - <<'PY'
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="mvaccargiu/gitskills",
    repo_type="dataset",
    revision="ebab17454a7c236f8f26b183567f1a126f42e3f8",
    local_dir="data-full",
    allow_patterns=["artifacts/*", "repos/*"],
)
PY
```

Record the revision for the RQ2 summary:

```bash
printf '%s\n' ebab17454a7c236f8f26b183567f1a126f42e3f8 > data-full/revision.txt
```

The analysis and preparation scripts check for 31 artifact shards and one
repository shard before processing. An incomplete download therefore fails
rather than producing partial results.

### Verifying the download

`rq2/out/source_shards.csv` records the SHA-256 and byte size of every input
shard from the recorded run. Compare with:

```bash
shasum -a 256 data-full/artifacts/*.parquet data-full/repos/*.parquet
```

## Environment

Use Python 3.12 and a separate environment for each research question. RQ1 pins
DuckDB 1.5.6; RQ2 and RQ3 pin DuckDB 2.0.1.

```bash
python3 -m venv rq1/.venv && rq1/.venv/bin/python -m pip install -r rq1/requirements.txt
python3 -m venv rq2/.venv && rq2/.venv/bin/python -m pip install -r rq2/requirements.txt
python3 -m venv rq3/.venv && rq3/.venv/bin/python -m pip install -r rq3/requirements.txt
```

On Windows use `rq1\.venv\Scripts\python.exe` and the equivalent paths for RQ2
and RQ3. All commands below are run from the repository root.

## Reproducing the results

### RQ1 — reuse distribution and concentration

```bash
rq1/.venv/bin/python rq1/src/rq1_analysis.py
```

Reads all 32 Parquet files, validates identifiers and representative rows, and
writes results to `rq1/out/`. Runtime is dominated by the full dataset scan.

| Output | Contents |
|---|---|
| `rq1/out/summary.json` | validation counts and headline statistics |
| `rq1/out/reuse_thresholds.csv` | counts and shares at 2, 5, 10, 25, 50, 100, 250, 500 repositories |
| `rq1/out/concentration.csv` | top 0.1%, 1%, 5%, 10%, 20% shares and Gini |
| `rq1/out/reuse_frequency.csv` | complete repository-count distribution |
| `rq1/out/top_reused_skills.csv` | 20 most widely present contents |
| `rq1/out/fig_reuse_frequency.png` | log–log frequency plot |
| `rq1/out/fig_reuse_concentration.png` | cumulative concentration curve |

Verify the run against these population totals: 1,877,981 distinct contents,
1,571,893 singletons, 306,088 reused contents, 1,249,161 reuse appearances, and
a maximum reach of 951 repositories.

### RQ2 — cross-language reuse

Both scripts protect existing results by refusing to write into non-empty output
directories. Use fresh destinations for reproduction, then compare them with
the committed `rq2/out/` and `rq2/out_extended/`.

```bash
# optional implementation self-checks (no data needed)
rq2/.venv/bin/python rq2/rq2_full_analysis.py --self-test
rq2/.venv/bin/python rq2/rq2_full_extended.py --self-test

# baseline classification, reach, removal sensitivity, 9,999-permutation null
rq2/.venv/bin/python rq2/rq2_full_analysis.py \
  --data data-full --out rq2/repro_primary \
  --memory 8GB --threads 64 --permutations 9999 --seed 520

# extended sensitivity analyses and the null distribution
rq2/.venv/bin/python rq2/rq2_full_extended.py \
  --data data-full --baseline rq2/repro_primary --out rq2/repro_extended \
  --memory 6GB --threads 16 --permutations 999 --seed 520
```

The recorded settings were 8 GB / 64 threads for the baseline and 6 GB / 16
threads for the extended run. Reduce these limits on machines with fewer
resources. On the recorded system, runtimes were approximately 127 seconds and
46 seconds, respectively.

| Output | Contents |
|---|---|
| `rq2/out/classification.csv`, `.png` | cross-, same-, and uncertain-language counts |
| `rq2/out/reach.csv` | cross-language share by repository reach |
| `rq2/out/repository_sensitivity.csv`, `.png` | classification after removing the largest repositories |
| `rq2/out/randomization.csv`, `randomization_draws.csv` | observed vs null statistic |
| `rq2/out/complete_metadata.csv`, `language_pairs.csv` | complete-metadata subset and language-pair overlaps |
| `rq2/out/source_shards.csv` | SHA-256 and size of each input shard |
| `rq2/out_extended/population_sensitivity.csv`, `pair_sensitivity.csv` | population variants and pair-level sensitivity |
| `rq2/out_extended/removal_randomization.csv`, `randomization_distribution.png` | removal null tests and the null histogram |

Expected classification: 154,948 cross-language contents (50.62%), 88,697
same-language contents (28.98%), and 62,443 uncertain contents (20.40%). The
randomized baseline mean is 72.96% (*p* = 0.0002).

With 9,999 draws, the two-sided Monte Carlo *p*-value has a minimum attainable
value of 0.0002. This is a simulation-resolution limit, not an exact probability.

`rq2/out_pilot_validation/summary.json` records agreement between an earlier
SQLite prototype and the DuckDB implementation on a 13,000-hash pilot. Its
manifest is not included, so the pilot cannot be reproduced from this repository;
these files document implementation validation and are not study results.

### RQ3 — predictors of reuse

```bash
# build the content-level table (~8 s); writes rq3/data/rq3_contents_full.parquet
rq3/.venv/bin/python rq3/src/prep_full.py

# fit models, compute permutation importance, write tables and figures (~9 min)
rq3/.venv/bin/python rq3/src/rq3_analysis.py
```

Before writing the content-level table, `prep_full.py` validates the 31+1 shard
layout, row counts, representative-row uniqueness, and duplicate locations. The
prepared Parquet file is git-ignored; the repository contains the analysis code,
figures, and result tables.

`rq3_analysis.py --stats-only` regenerates descriptive statistics and figures
without fitting models. `--figures-only` re-renders figures from the prepared
table.

| Output | Contents |
|---|---|
| `rq3/out/rq3_results.json` | headline metrics, family rankings, sensitivity, run config |
| `rq3/out/rq3_family_importance.csv` | mean AUC drop and SD per family |
| `rq3/out/rq3_family_importance_nomega50.csv`, `_nomega10.csv` | sensitivity samples |
| `rq3/out/rq3_odds_ratios.csv` | logistic coefficients and odds ratios |
| `rq3/out/rq3_group_stats.csv` | reuse rate with counts for every reported group |
| `rq3/out/rq3_univariate.csv` | Mann–Whitney and chi-square tests |
| `rq3/out/rq3_rf_gini.csv`, `_nomega50.csv`, `_nomega10.csv` | forest Gini importance |
| `rq3/out/fig_family_importance.png` | permutation importance by family |
| `rq3/out/fig_reuse_by_*.png` | descriptive reuse rates by group |

Expected out-of-fold AUCs are 0.6505 for logistic regression and 0.9220 for
the random forest. Mean family-level AUC drops are 0.2672 for host-repository
skill count (control), 0.1393 for repository context, 0.0556 for popularity,
0.0527 for repository language, 0.0386 for file size, 0.0372 for description,
and 0.0118 for composition.

## Where each reported number comes from

| Report item | Source |
|---|---|
| Table 1 (population), Table 2 (data points) | `rq1/out/summary.json`; `rq2/out/summary.json`; `rq3/out/rq3_results.json` |
| Table 4 (reuse thresholds) | `rq1/out/reuse_thresholds.csv` |
| Table 5 (concentration) | `rq1/out/concentration.csv` |
| Table 6 (language classification) | `rq2/out/classification.csv` |
| Table 7 (reach) | `rq2/out/reach.csv` |
| Table 8 (repository removal) | `rq2/out/repository_sensitivity.csv`, `rq2/out_extended/removal_randomization.csv` |
| Table 9 (permutation importance) | `rq3/out/rq3_family_importance.csv` |
| Table 10 (sensitivity ranking) | `rq3/out/rq3_family_importance_nomega50.csv`, `_nomega10.csv`, `rq3/out/rq3_results.json` |
| Figure 1 (reuse frequency) | `rq1/out/fig_reuse_frequency.png` |
| Figure 2 (concentration) | `rq1/out/fig_reuse_concentration.png` |
| Figure 3 (family importance) | `rq3/out/fig_family_importance.png` |

Table 3 in the report lists predictor families; it is defined in
[`rq3/README.md`](rq3/README.md) and implemented in `rq3/src/prep_full.py`.

## Definitions used throughout

- **Content.** One distinct `file_sha`, i.e. one byte-identical file. Path
  duplicates inside a repository are collapsed.
- **Reuse.** A content appearing in at least two distinct repositories.
- **Reuse appearance.** One repository presence after a content's first
  repository, so a content in *n* repositories contributes *n* − 1.
- **Cross-language.** A content whose repositories carry at least two distinct
  known primary languages. *Uncertain* means the metadata cannot establish
  either cross- or same-language reuse.
- **Permutation importance.** The mean drop in out-of-fold AUC after shuffling
  every feature in a family, over 10 shuffles on 250,000 held-out rows.
- **Control feature.** Host-repository skill count varies across observations;
  it is not held constant. It describes the hosting repository, not a content's
  copy count, and is included to compare repository scale with the four named
  attributes. Its importance is reported separately.

## Reproduction notes

- Randomization uses seed 520. Reproducing the same draws requires the same
  pinned dependencies and seed. Small floating-point or rendering differences
  can affect non-headline decimals and PNG bytes.
- Output directories are never overwritten in place by RQ2, by design. Delete a
  scratch directory if you want to rerun into the same path.
- Reported timings are from the recorded machine and will differ elsewhere.

## Repository layout

```text
.
├── README.md
├── data/README.md                  shared dataset and analysis rules
├── rq1/
│   ├── README.md                   method, results, caveats
│   ├── requirements.txt
│   ├── src/rq1_analysis.py
│   └── out/                        tables and figures
├── rq2/
│   ├── README.md
│   ├── requirements.txt
│   ├── rq2_full_analysis.py
│   ├── rq2_full_extended.py
│   ├── out/                        baseline results
│   ├── out_extended/               sensitivity results
│   └── out_pilot_validation/       implementation-validation evidence
└── rq3/
    ├── README.md
    ├── requirements.txt
    ├── src/prep_full.py
    ├── src/rq3_analysis.py
    └── out/                        tables and figures
```

The README in each `rq1/`, `rq2/`, and `rq3/` directory provides further detail
on its question's methods, results, sensitivity analyses, and limitations.

## Not included

- The GitSkills snapshot (`data-full/`), because of its size.
- The generated content-level table (`rq3/data/rq3_contents_full.parquet`),
  which `rq3/src/prep_full.py` rebuilds.
- Virtual environments and Python caches.

For questions about access or reproduction, contact the project team.
