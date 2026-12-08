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

The project plan uses the GitSkills dataset and its sample repository:

- [GitSkills dataset](https://huggingface.co/datasets/mvaccargiu/gitskills)
- [GitSkills sample repository](https://github.com/giuseppedestefanis/gitskills-sample)

All three research questions use the same fixed set of 13,000 distinct skill
contents. The authoritative list of their `file_sha` identifiers is
[`data/sample_file_sha.txt`](data/sample_file_sha.txt); data source, selection,
validation, and shared-dataset instructions are in [`data/README.md`](data/README.md).
The list was exported from the sample used by RQ3, so this is a sample analysis,
not a result from the full dataset. Each RQ may use its own appropriate unit
and filters, but must start from this same ID list and retain all repository
occurrences for each ID. Do not silently replace the manifest or combine results
from different snapshots.

## Research questions

1. **RQ1:** Is skill reuse broadly distributed or concentrated among a small set
   of popular skills?
2. **RQ2:** How frequently are identical skills reused across repositories
   with different programming languages?
3. **RQ3:** Which attributes (skill description, file size, repository
   language, or skill popularity) are most effective for predicting skill
   reuse?

## Repository layout

```text
cs520-final-project/
├── README.md
├── data/
│   ├── README.md
│   └── sample_file_sha.txt
├── rq1/
│   └── README.md
├── rq2/
│   └── README.md
└── rq3/
    └── README.md
```

Keep each question's analysis, result tables, and figure files in its own
folder. The initial commit intentionally contains documentation only; add
analysis outputs and presentation assets as the team verifies and contributes
them.

## Presentation and final-report checklist

### Required project-wide material

- [ ] One-sentence motivation and the definition of a “skill.”
- [ ] Dataset citation, source URL, version/snapshot date, sample or full-data
      scope, and any sampling method.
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

