# RQ1 — Is skill reuse concentrated?

**Owner:** Olive Do

**Question:** Is skill reuse broadly distributed or concentrated among a small
set of popular skills?

**Status:** Completed on the full GitSkills dataset.

## What we did

We analyzed the July 2026 GitSkills snapshot from the
[full Hugging Face dataset](https://huggingface.co/datasets/mvaccargiu/gitskills),
downloaded on December 9, 2026. The inputs are all 31 Parquet shards under
`../data-full/artifacts/` and the repository metadata under
`../data-full/repos/`. No content-ID sampling or population filter was applied.

The data contains 3,797,117 file-occurrence rows from 282,200 repositories and
1,877,981 distinct skill contents. A distinct content is identified by
`file_sha`; equal hashes represent byte-identical files. All occurrence rows
were retained. The source validation found:

- no missing `file_sha` or `repo_full_name` values;
- exactly one `dedup_primary` representative for every distinct content;
- no duplicate `(repo_full_name, path)` locations; and
- repository metadata for all 282,200 represented repositories.

The unit of analysis is one distinct `file_sha`. For each content, we counted
the number of distinct `repo_full_name` values containing it. Multiple paths in
the same repository count as one repository presence. A content is **reused**
when it occurs in at least two distinct repositories.

We summarized the distribution of repository counts using singleton and reuse
shares, mean, median, maximum, and several reuse thresholds. For concentration,
one **reuse appearance** is a repository presence after a content's first
repository, so a content in `n` repositories contributes `n - 1` reuse
appearances. We ranked reused contents by this quantity and calculated the
cumulative share attributable to the most reused contents. We also report the
Gini coefficient over reuse appearances among reused contents.

## Results

### Reuse distribution

| Measure | Result |
|---|---:|
| Distinct skill contents | 1,877,981 |
| Contents in exactly one repository | 1,571,893 (83.70%) |
| Reused contents (2+ repositories) | 306,088 (16.30%) |
| Distinct repository presences | 3,127,142 |
| Reuse appearances beyond the first repository | 1,249,161 |
| Median repositories per content | 1 |
| Mean repositories per content | 1.665 |
| Maximum repositories for one content | 951 |

The typical content is therefore not reused: the median is one repository and
more than four-fifths of distinct contents are singletons. The mean is higher
than the median because a comparatively small upper tail appears in many
repositories.

### Reuse thresholds

| Minimum repositories | Distinct contents | Share of all contents |
|---:|---:|---:|
| 2 | 306,088 | 16.30% |
| 5 | 61,948 | 3.30% |
| 10 | 25,933 | 1.38% |
| 25 | 9,508 | 0.51% |
| 50 | 4,073 | 0.22% |
| 100 | 481 | 0.026% |
| 250 | 50 | 0.0027% |
| 500 | 13 | 0.0007% |

### Concentration

| Top share of reused contents | Contents | Share of reuse appearances |
|---:|---:|---:|
| 0.1% | 307 | 4.96% |
| 1% | 3,061 | 20.34% |
| 5% | 15,305 | 48.19% |
| 10% | 30,609 | 60.66% |
| 20% | 61,218 | 72.74% |

The Gini coefficient for reuse appearances among reused contents is **0.650**,
also indicating substantial inequality. The five contents appearing in the
largest number of repositories are:

| Skill name | `file_sha` | Repositories |
|---|---|---:|
| `frontend-design` | `5be498e2585843c7137bf9a74e262f57415de5ce` | 951 |
| `verification-before-completion` | `2f14076e59e6ce5cd6f88007421a85f0bd772520` | 914 |
| `webapp-testing` | `4726215301db64a0cc4d41fc3219c61f37a30f4a` | 781 |
| `pdf` | `f6a22ddf88fdc7e7b7603f4c9064cc51bd930ad9` | 661 |
| `systematic-debugging` | `111d2a98c2698b5a202ddae8906f75f16ecfcffd` | 656 |

**Answer to RQ1:** Skill reuse is concentrated rather than broadly
distributed. Only 16.30% of distinct contents appear in multiple repositories,
and among those reused contents, the top 5% account for 48.19% of all reuse
appearances while the top 10% account for 60.66%.

## Figures and tables

![Log-log reuse-frequency distribution](out/fig_reuse_frequency.png)

**Figure 1.** Number of distinct contents at each repository count in the full
GitSkills dataset. Both axes use logarithmic scales, and the dashed line marks
the two-repository reuse threshold. The isolated point at one repository
contains the 1,571,893 singleton contents; the long right tail reaches 951
repositories. Source: July 2026 GitSkills snapshot; `n = 1,877,981` distinct
contents.

![Cumulative concentration of reuse](out/fig_reuse_concentration.png)

**Figure 2.** Cumulative share of 1,249,161 reuse appearances accounted for by
306,088 reused contents, ranked from most to least reused. The curve's distance
above the equal-share reference shows strong concentration. Source: July 2026
GitSkills snapshot.

Machine-readable result files are under [`out/`](out/):

- [`summary.json`](out/summary.json) — dataset validation and headline results;
- [`reuse_frequency.csv`](out/reuse_frequency.csv) — complete repository-count
  frequency distribution;
- [`reuse_thresholds.csv`](out/reuse_thresholds.csv) — threshold counts and
  shares;
- [`concentration.csv`](out/concentration.csv) — top-share concentration values;
  and
- [`top_reused_skills.csv`](out/top_reused_skills.csv) — the 20 contents with
  the largest repository counts.

## Interpretation and caveats

The full distribution has two simultaneous features: most contents are unique
to one repository, while a small group of byte-identical contents is copied
widely. Conclusions about concentration are not an artifact of choosing only a
very high reuse threshold: 16.30% reach two repositories, but only 1.38% reach
ten and 0.026% reach one hundred.

These results describe exact-byte reuse, not semantic or near-duplicate reuse.
They establish repository co-presence but not when, why, or in which direction
copying occurred. A repository can contain the same content at several paths;
counting distinct repositories prevents those paths from inflating reuse.

The dataset is a July 2026 snapshot of public GitHub repositories and inherits
GitHub code-search coverage limits: default branches only, files under the
indexing size limit, recently active repositories, repository-size limits, and
restricted fork coverage. It also includes all filename matches collected by
GitSkills, including non-canonical locations and older files matching similar
names. Applying a stricter population filter could change the reported rates.
These findings are descriptive and do not show that popularity causes reuse.

## Reproduction

The analysis script is [`src/rq1_analysis.py`](src/rq1_analysis.py). It reads
the ignored local dataset directly, creates only a compact in-memory per-content
table, and writes the tables and figures under `out/`.

From the repository root:

```bash
python3 -m venv rq1/.venv
rq1/.venv/bin/python -m pip install -r rq1/requirements.txt
rq1/.venv/bin/python rq1/src/rq1_analysis.py
```

Required inputs:

```text
data-full/artifacts/part-00000.parquet ... part-00030.parquet
data-full/repos/part-00000.parquet
```

The pinned Python dependencies are in
[`requirements.txt`](requirements.txt). A successful run validates the expected
31 artifact shards and one repository shard, prints the JSON summary, and
regenerates all files under `out/`.
