# RQ3 — Which attributes predict skill reuse?

**Owner:** Wony Nguyen  
**Question:** Which attributes (skill description, file size, repository
language, or skill popularity) are most effective for predicting skill reuse?  
**Status:** Completed on the full GitSkills dataset (July 2026 snapshot).

**Shared dataset:** the full July 2026 GitSkills snapshot described in
[`../data/README.md`](../data/README.md). All 31 artifact shards and the
repository shard were used; no content-ID sampling was applied.

---

## 1. Answer in one paragraph

On the full data, none of the four attributes named in the question is a strong
predictor on its own: shuffling an entire attribute family lowers random-forest
AUC by only **0.037–0.056**. Among the four, **popularity (0.0556)** and
**repository language (0.0527)** matter most, followed by **file size (0.0386)**
and **description (0.0372)**; composition (scripts/references/siblings) is
weakest overall (0.0118). Two non-skill factors dominate: host-repository
context such as repo age and front-matter validity (**0.1393**) and, above all,
how many skills the hosting repository ships (**0.2672**, used as a control).
In other words, **where a skill lives predicts reuse far better than what the
skill contains**. This reverses the exploratory sample's ordering, in which
description ranked first — the sample was not representative, which is why the
full-data re-run was necessary.

---

## 2. Unit of analysis, label, and dataset

| Item | Value |
|---|---:|
| File-occurrence rows | 3,797,117 |
| Distinct skill contents (`file_sha`) | 1,877,981 |
| Repositories represented | 282,200 |
| Reused contents (≥2 distinct repositories) | 306,088 |
| Reuse rate | **16.30%** |
| Not reused (1 repository) | 1,571,893 (83.70%) |
| Median repositories per content | 1 |
| Mean repositories per content | 1.665 |
| Maximum repositories for one content | 951 |

One row = one distinct skill content. Equal `file_sha` values are byte-identical
files. Multiple paths to the same content inside one repository count as **one**
repository presence, so a repository cannot inflate its own reuse count.

**Validation performed before analysis** (all passed):

- no missing `file_sha` or `repo_full_name`;
- exactly one `dedup_primary = 1` row per distinct content (1,877,981);
- no duplicate `(repo_full_name, path)` locations;
- repository metadata present for every referenced repository.

---

## 3. Method

### 3.1 Predictor families

| Family | Features |
|---|---|
| **A. Description** | `description_len`, `description_words`, `has_description` |
| **B. File size** | `body_chars`, `sibling_bytes` |
| **C. Repository language** | `language_group` (top 10 languages + `Other` + `Unknown`) |
| **D. Popularity** | `stars_log` of the hosting repository |
| **E. Composition** | `has_scripts`, `has_references`, `sibling_count` |
| **F. Repository context** | `repo_age_months`, `frontmatter_valid`, `commit_count` |
| **G. Control** | `host_repo_skill_count`, `host_repo_log_skill_count` |

### 3.2 Leakage guards

1. `n_repos`, `n_owners`, `n_languages`, and `dominant_language_share` are
   tautologically determined by the label (non-reused contents always have
   `n_repos = 1`). They are computed for auditing but **never** enter a model.
2. Repository attributes (language, stars, age, commits) are taken from the
   representative row's **own single repository**, never aggregated across every
   repository where the content appears. An aggregate over N copies changes with
   N, and N is the label.
3. `host_repo_skill_count` counts how many distinct contents a repository ships.
   It is a property of the host repository, not of the content's copy count, so
   it does not encode the label; it is included as an explicit control because a
   small number of "skill marketplace" repositories dominate the distributions
   (39.5% of contents live in repositories shipping 100+ skills).

### 3.3 Models and importance

- **Logistic regression** and **random forest**, evaluated with **3-fold
  stratified cross-validation** (out-of-fold AUC).
- Family importance = mean AUC drop after permuting every feature in a family
  (10 shuffles), measured on 250,000 held-out rows from the last fold.
- Sensitivity analyses exclude repositories hosting more than 50 and more than
  10 skills.

Full-data compute was scaled down from the exploratory sample (5 folds/500 trees
→ 3 folds/200 trees; sensitivity runs use 100 trees; permutation importance on a
250k held-out subsample). This is recorded in `rq3_results.json` under
`config`.

---

## 4. Results

### 4.1 Predictive performance

| Model | Out-of-fold AUC |
|---|---:|
| Logistic regression | 0.6505 |
| Random forest | 0.9220 |
| Random forest (holdout used for permutation) | 0.9228 |

The gap between logistic and forest is itself a finding: the effect of
host-repository size is strongly **non-linear**, which a linear model cannot
capture. Reuse is predictable, but mostly from repository-level structure rather
than from skill-level attributes.

### 4.2 Attribute-family importance (the core RQ3 result)

| Rank | Family | Mean AUC drop | SD |
|---:|---|---:|---:|
| — | *Control: host-repository skill count* | *0.2672* | *0.0009* |
| 1 | Repository context (age, front matter, commits) | 0.1393 | 0.0009 |
| 2 | **Popularity (stars)** | **0.0556** | 0.0003 |
| 3 | **Repository language** | **0.0527** | 0.0004 |
| 4 | **File size** | **0.0386** | 0.0004 |
| 5 | **Description** | **0.0372** | 0.0003 |
| 6 | Composition (scripts, references, siblings) | 0.0118 | 0.0001 |

![Family importance](out/fig_family_importance.png)

**Figure 1.** AUC drop when each attribute family is shuffled in the random
forest. Grey = control (host-repository skill count). Full dataset,
`n = 1,877,981`; error bars are ±1 SD over 10 shuffles.

**Reading the result.** Of the four attributes the question names, popularity is
the strongest and description the weakest, but the spread between them is only
0.018 AUC — roughly one third of the repository-context effect and one seventh
of the host-repository-size control. The ordering is therefore best described as
*"popularity ≳ language > size ≳ description ≫ composition"*, not as a clear
winner.

### 4.3 Reuse rates by group (descriptive)

**Description length** — no monotone "short is better" effect on full data:

| Group | n | Reuse rate |
|---|---:|---:|
| Q1 shortest | 333,569 | 15.91% |
| Q2 | 327,260 | 16.70% |
| Q3 | 330,542 | 15.57% |
| Q4 | 328,177 | 16.62% |
| Q5 longest | 329,213 | 14.99% |
| No description | 229,220 | **18.74%** |

![Reuse by description](out/fig_reuse_by_description.png)

**Figure 2.** Reuse rate by description length (chars), full dataset.

**File size** — reuse generally rises with size, but non-monotonically:

| Body-size quintile | n | Reuse rate |
|---|---:|---:|
| Q1 smallest | 375,709 | 12.77% |
| Q2 | 375,614 | 19.28% |
| Q3 | 375,502 | 14.28% |
| Q4 | 375,570 | 16.52% |
| Q5 largest | 375,586 | 18.65% |

![Reuse by file size](out/fig_reuse_by_size.png)

**Figure 3.** Reuse rate by skill body size quintile, full dataset.

**Popularity (host-repository stars)** — non-monotone, with the highest-rate
bucket being 100+ stars:

| Stars | n | Reuse rate |
|---|---:|---:|
| 0 | 783,466 | 16.72% |
| 1–2 | 357,199 | 12.60% |
| 3–10 | 314,872 | 18.97% |
| 11–100 | 294,062 | 12.44% |
| 100+ | 128,382 | **26.28%** |

![Reuse by popularity](out/fig_reuse_by_popularity.png)

**Figure 4.** Reuse rate by hosting-repository star bucket, full dataset. Buckets
replace quantiles because 41.7% of contents live in zero-star repositories.

**Repository language** — HTML stands out; shell-family languages are lowest:

| Language | n | Reuse rate |
|---|---:|---:|
| HTML | 138,234 | 32.20% |
| C# | 25,916 | 21.89% |
| Other | 131,337 | 19.81% |
| TypeScript | 331,667 | 15.68% |
| Python | 708,703 | 15.61% |
| Unknown | 162,154 | 15.11% |
| JavaScript | 151,605 | 13.62% |
| Java | 11,222 | 11.65% |
| Rust | 35,572 | 11.11% |
| Go | 33,256 | 10.88% |
| PowerShell | 14,929 | 9.73% |
| Shell | 133,386 | 8.84% |

![Reuse by language](out/fig_reuse_by_language.png)

**Figure 5.** Reuse rate by hosting-repository language, full dataset.

![Reuse by language, no mega-repos](out/fig_reuse_by_language_nomega.png)

**Figure 6.** Same, restricted to repositories shipping ≤10 skills. The HTML
advantage shrinks once marketplace repositories are removed.

**Composition** — small differences, opposite to the sample's narrative:

| Feature | Reuse rate |
|---|---:|
| Has scripts: yes → no | 15.78% → 16.37% |
| Has references: yes → no | 16.70% → 16.16% |

**Host-repository size (the dominant correlate):**

| Skills shipped by host repo | n | Reuse rate |
|---|---:|---:|
| 1 | 104,368 | 6.38% |
| 2–5 | 207,711 | 9.10% |
| 6–20 | 411,470 | 11.36% |
| 21–100 | 412,559 | 14.94% |
| 100+ | 741,873 | **23.21%** |

![Reuse by host repo size](out/fig_reuse_by_host_repo_size.png)

**Figure 7.** Reuse rate by the number of skills shipped by the hosting
repository. This monotone gradient is the strongest single structure in the data.

### 4.4 Direction of effects (logistic odds ratios, per SD)

| Feature | OR | Reading |
|---|---:|---|
| `host_repo_log_skill_count` | 1.84 | larger host repository → more reuse |
| `host_repo_skill_count` | 0.77 | level term; interpret jointly with the log term |
| `description_len` | 1.19 | longer description → slightly more reuse |
| `description_words` | 0.81 | more words → less reuse (correlated with length) |
| `body_chars` | 1.07 | longer body → slightly more reuse |
| `sibling_bytes` | 0.95 | larger skill folder → slightly less reuse |
| `stars_log` | 0.96 | near-neutral once host size and language are controlled |
| `has_references` | 1.09 | reference files → slightly more reuse |
| `has_scripts` | 1.02 | essentially neutral |
| `repo_age_months` | 0.94 | older repo → slightly less reuse |
| `frontmatter_valid` | 1.03 | valid front matter → slightly more reuse |
| `language HTML` | 1.30 | highest among languages |
| `language PowerShell` / `Shell` | 0.33 | lowest |
| `language Python` | 0.40 | below the reference category |
| `language TypeScript` | 0.56 | below the reference category |

All continuous predictors are significantly associated with the label by
Mann–Whitney U (`p < 10⁻⁷`), and language by chi-square. Significance is not the
same as practical importance: the largest univariate correlation is only
`r = 0.164` (`host_repo_log_skill_count`); the four RQ attributes are between
`|r| = 0.022` and `0.033`.

### 4.5 Sensitivity analysis

| Sample | Contents | Reuse rate | RF AUC | Ranking of the six families |
|---|---:|---:|---:|---|
| Full | 1,877,981 | 16.30% | 0.9220 | ctx > popularity > language > size > description > composition |
| Host repos ≤50 skills | 988,493 | 11.19% | 0.8114 | ctx > language > size > popularity > description > composition |
| Host repos ≤10 skills | 502,765 | 9.13% | 0.7482 | ctx > size > language > description > popularity > composition |

**Interpretation.** Two things are stable: repository context is always the
strongest attribute family, and composition is always the weakest. The ordering
among the four named attributes is **not** stable — popularity falls from 1st to
5th when mega-repositories are removed, because "popular repository that ships
many skills" was doing most of the popularity work. Reporting a single winner
among the four would overstate the evidence.

---

## 5. What changed from the exploratory sample

| Aspect | Sample (13,000) | Full dataset |
|---|---|---|
| Reuse rate | 22.0% | 16.30% |
| RF AUC | 0.829 | 0.922 |
| Strongest attribute family | Repo context | Repo context |
| Rank of the four named attributes | description > size > popularity > language | popularity > language > size > description |
| Description effect | Strongest of the four | Weakest of the four |
| Host-repo control AUC drop | 0.136 | 0.267 |

The exploratory sample over-represented small repositories and consequently
overstated description and file size while understating host-repository
structure. **The sample results must not be quoted in the final report.**

---

## 6. Figures and result files

| File | Contents |
|---|---|
| [`out/fig_family_importance.png`](out/fig_family_importance.png) | AUC drop per attribute family |
| [`out/fig_reuse_by_description.png`](out/fig_reuse_by_description.png) | Reuse by description length |
| [`out/fig_reuse_by_size.png`](out/fig_reuse_by_size.png) | Reuse by file-size quintile |
| [`out/fig_reuse_by_popularity.png`](out/fig_reuse_by_popularity.png) | Reuse by star bucket |
| [`out/fig_reuse_by_language.png`](out/fig_reuse_by_language.png) | Reuse by repository language |
| [`out/fig_reuse_by_language_nomega.png`](out/fig_reuse_by_language_nomega.png) | Language effect without mega-repos |
| [`out/fig_reuse_by_host_repo_size.png`](out/fig_reuse_by_host_repo_size.png) | Reuse by host-repository size |
| `out/rq3_results.json` | Headline metrics, rankings, sensitivity, run config |
| `out/rq3_family_importance.csv` | Family AUC drops and SDs |
| `out/rq3_odds_ratios.csv` | Logistic coefficients and odds ratios |
| `out/rq3_group_stats.csv` | Reuse rate per group, with counts |
| `out/rq3_univariate.csv` | Mann–Whitney / chi-square tests |
| `out/rq3_rf_gini.csv` | Random-forest Gini importance per feature |
| `out/rq3_family_importance_nomega10.csv` | Sensitivity, ≤10 skills |
| `out/rq3_family_importance_nomega50.csv` | Sensitivity, ≤50 skills |

---

## 7. Limitations

- **Observational snapshot (July 2026).** Reuse is observed as co-presence, not
  as a copying event; direction and timing are unknown.
- **Association, not causation.** Stars, repo age, and repository size are
  confounded with each other and with project maturity. The analysis predicts
  *which* skills are reused, not *why*.
- **Repository attributes are not skill attributes.** "Repository language" and
  "popularity" are properties of the host repository, as the RQ wording implies.
  A skill can be language-agnostic; repository language is a proxy at best.
- **Mega-repositories dominate counts.** 39.5% of contents live in repositories
  shipping 100+ skills. This is why the control and the two sensitivity samples
  are reported; the attribute ranking is sensitive to them.
- **Missing metadata.** `commit_count` is missing for 75.6% of contents (filled
  with 0); 8.6% of repositories have no language (kept as `Unknown`).
  `description` is absent for 12.2% of contents and is treated as length 0.
- **Dataset coverage.** GitHub code-search limits apply: default branches,
  indexed file-size limits, and restricted fork coverage. Counts are a lower
  bound on true reuse.
- **Model scaling.** 3-fold CV and 200 trees were used for tractability at 1.88M
  rows; permutation importance is measured on 250k held-out rows. Values are
  therefore close to, but not identical with, a full 5-fold/500-tree run.

---

## 8. Reproduction

```bash
# environment
python3 -m venv rq3/.venv
rq3/.venv/bin/python -m pip install -r rq3/requirements.txt

# 1. download the full snapshot (about 6.5 GB) into data-full/
#    artifacts/part-00000..00030.parquet + repos/part-00000.parquet

# 2. build the content-level table (~8 s)
#    writes rq3/data/rq3_contents_full.parquet
rq3/.venv/bin/python rq3/src/prep_full.py

# 3. models + figures (~9 min on 11 cores)
rq3/.venv/bin/python rq3/src/rq3_analysis.py

# descriptive stats and figures only
rq3/.venv/bin/python rq3/src/rq3_analysis.py --stats-only
```

`prep_full.py` validates shard count, row counts, representative uniqueness, and
duplicate locations before writing anything. The prepared Parquet and
`data-full/` are git-ignored; only code, figures, and result tables are
committed.
