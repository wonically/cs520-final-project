# CS520 Final Project — Skill Reuse

This repository brings together the three research questions for the CS520 final
presentation and report. It is the team's working source of truth for methods,
results, figures, reproducibility, and final deliverables.

## Team

| Research question | Owner |
|---|---|
| RQ1 | Olive Do |
| RQ2 | Duc Anh Vu |
| RQ3 | Wony Nguyen |

## Project and dataset

**Topic:** Skill reuse in GitHub repositories.

The project uses the full GitSkills dataset:

- [GitSkills dataset](https://huggingface.co/datasets/mvaccargiu/gitskills)

All three research questions use the same full July 2026 dataset snapshot,
downloaded on December 9, 2026. It contains 3,797,117 file-occurrence rows,
1,877,981 distinct `file_sha` contents, and 282,200 repositories. No content-ID
sampling is applied. RQ-specific filters and analysis units may differ, but
each analysis must use these same source shards and document its denominator.
The source files are stored locally under `data-full/` and are not committed
because of their size; see [`data/README.md`](data/README.md) for shared setup
and verification instructions.

## Research questions

1. **RQ1:** Is skill reuse broadly distributed or concentrated among a small set
   of popular skills?
2. **RQ2:** How frequently are identical skills reused across repositories
   with different programming languages?
3. **RQ3:** Which attributes (skill description, file size, repository
   language, or skill popularity) are most effective for predicting skill
   reuse?

## Status

| RQ | Owner | Status |
|---|---|---|
| RQ1 | Olive Do | Completed on full dataset |
| RQ2 | Duc Anh Vu | Completed on full dataset |
| RQ3 | Wony Nguyen | Completed on full dataset |

## Repository layout

```text
cs520-final-project/
├── README.md
├── data/
│   └── README.md                # shared dataset instructions
├── rq1/
│   ├── README.md
│   ├── out/                     # figures and result tables
│   ├── requirements.txt
│   └── src/rq1_analysis.py
├── rq2/
│   ├── README.md
│   ├── out/                     # figures and result tables
│   ├── out_extended/            # randomization and sensitivity runs
│   ├── out_pilot_validation/    # pilot reproduction check
│   ├── requirements.txt
│   ├── rq2_full_analysis.py
│   └── rq2_full_extended.py
└── rq3/
    ├── README.md
    ├── out/                     # figures and result tables
    ├── requirements.txt
    └── src/
        ├── prep_full.py
        └── rq3_analysis.py
```

Keep each question's analysis, result tables, and figure files in its own
folder. Do not commit the downloaded dataset or generated per-content tables;
`data-full/` and `rq3/data/*.parquet` are git-ignored.

## Presentation and final-report checklist

### Required project-wide material

- [ ] One-sentence motivation and the definition of a “skill.”
- [ ] Dataset citation, source URL, version/snapshot date, full-data scope, and
      any RQ-specific filters.
- [ ] Data-cleaning and deduplication steps, including the identifier used to
      recognize identical skill contents.
- [ ] A clear definition of reuse and the unit of analysis for every RQ.
- [ ] One concise, evidence-backed answer to each research question.
- [ ] A comparison/synthesis section explaining how the three answers fit
      together.
- [ ] Limitations, threats to validity, and conclusions that distinguish
      association/prediction from causation.
- [ ] Captions, axis labels, units, sample sizes, and source notes on every
      figure and table.
- [ ] References for the dataset, related work, and any external tools or
      methods.
- [ ] Reproduction instructions and the environment/commands needed to
      regenerate each reported result.

### Figures and diagrams to prepare

Save final, presentation-ready images in the corresponding `rq*/` folder and
link them from that RQ's README. Prefer PNG or SVG, legible text, descriptive
filenames, and captions in the README. Include the data source and the sample
size in the caption or accompanying text.

- [ ] **RQ1 reuse distribution:** histogram or frequency plot with a
      logarithmic scale; include the long tail and identify the most reused
      skills without exposing unnecessary file contents.
- [ ] **RQ1 concentration:** cumulative share/Pareto plot showing how much
      reuse is accounted for by the most reused skills.
- [ ] **RQ2 language overlap:** same-language versus cross-language reuse
      comparison, with the denominator and language-metadata coverage stated.
- [ ] **RQ2 language detail:** a heatmap or compact bar chart of cross-language
      reuse by language/pair, if the sample sizes support meaningful
      comparisons.
- [ ] **RQ3 attribute importance:** grouped permutation-importance/AUC-drop
      chart, distinguishing the four attributes in the question from controls
      and other feature families.
- [ ] **RQ3 supporting evidence:** selected, clearly labeled reuse-rate plots
      by description, file size, popularity, language, and host-repository
      size; add sensitivity-analysis comparisons where helpful.
- [ ] Any workflow/data-preparation diagram needed to explain how distinct
      skill content is mapped to repositories and repository attributes.

Do not make up missing figures or results. If a planned analysis is not
available, leave it marked as pending in the relevant README.

## Suggested final deliverables

- [ ] Presentation slides, with a shared narrative and one results section per
      RQ.
- [ ] Final report with introduction, related work, dataset/method, results,
      discussion, limitations, and references.
- [ ] Final figures and tables used in the slides/report, with their source
      data or regeneration path recorded.
- [ ] Reproducibility notes for all analyses included in the report.
- [ ] A final consistency pass: same reuse definition, dataset scope, counts,
      terminology, and caveats across slides, report, and RQ READMEs.

## Research-question notes

- [RQ1 — Olive Do](rq1/README.md)
- [RQ2 — Duc Anh Vu](rq2/README.md)
- [RQ3 — Wony Nguyen](rq3/README.md)

