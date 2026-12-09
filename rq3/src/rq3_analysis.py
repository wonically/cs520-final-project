"""RQ3 full-dataset analysis: which attributes predict skill reuse?

Unit of analysis: distinct skill content (file_sha), n = 1,877,981.
Label: reused = content appears in >= 2 distinct repositories.

Design mirrors the exploratory sample analysis:
  * Leakage features (n_repos, n_owners, n_languages, dominant_language_share)
    are present in the prepared table for auditing but never modelled.
  * Repository attributes come from the representative's own single repository,
    so they do not change with the number of copies elsewhere.
  * A host-repository skill-count control captures "skill marketplace" repos.

Compute scaling for the full dataset (documented in the README):
  * 3-fold stratified CV instead of 5-fold.
  * 200 random-forest trees instead of 500.
  * Family permutation importance is computed on the held-out fold, subsampled
    to PERM_SAMPLE rows, instead of on every row.

Input : rq3/data/rq3_contents_full.parquet (from prep_full.py)
Output: rq3/out/*
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "rq3-matplotlib"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

RQ3_DIR = Path(__file__).resolve().parents[1]
DATA = RQ3_DIR / "data" / "rq3_contents_full.parquet"
OUT = RQ3_DIR / "out"
OUT.mkdir(parents=True, exist_ok=True)

SEED = 42
N_FOLDS = 3
N_TREES = 200
PERM_SAMPLE = 250_000
PERM_REPEATS = 10
SENS_TREES = 100

LEAKY = ["n_repos", "n_owners", "n_languages", "dominant_language_share"]

FAMILIES = {
    "A_description": ["description_len", "description_words", "has_description"],
    "B_file_size": ["body_chars", "sibling_bytes"],
    "C_repo_language": ["language_group"],
    "D_popularity": ["stars_log"],
    "E_composition": ["has_scripts", "has_references", "sibling_count"],
    "F_repo_context": ["repo_age_months", "frontmatter_valid", "commit_count"],
}
CONTROLS = ["host_repo_skill_count", "host_repo_log_skill_count"]
FEATURES = [f for fs in FAMILIES.values() for f in fs] + CONTROLS
NUMERIC = [f for f in FEATURES if f != "language_group"]
CATEGORICAL = ["language_group"]

NICE = {
    "A_description": "Description",
    "B_file_size": "File size",
    "C_repo_language": "Repo language",
    "D_popularity": "Popularity",
    "E_composition": "Composition",
    "F_repo_context": "Repo context",
    "G_controls": "Control: host-repo size",
}


STAR_BINS = [-1, 0, 2, 10, 100, 10**9]
STAR_LABELS = ["0", "1-2", "3-10", "11-100", "100+"]


def load() -> pd.DataFrame:
    df = pd.read_parquet(DATA)
    assert not (set(LEAKY) & set(FEATURES))
    for col in ["stars_log", "repo_age_months", "body_chars", "sibling_bytes"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    for col in ["description_len", "description_words", "has_description", "has_scripts",
                "has_references", "sibling_count", "frontmatter_valid", "commit_count"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype("int32")
    for col in ["host_repo_skill_count", "host_repo_log_skill_count"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(1.0)
    df["language_group"] = df["language_group"].fillna("Unknown").astype(str)
    df["reused"] = df["reused"].astype("int8")
    return df


def family_of(column: str) -> str:
    if column.startswith("language_group_"):
        return "C_repo_language"
    for fam, feats in FAMILIES.items():
        if column in feats:
            return fam
    return "G_controls" if column in CONTROLS else "other"


# ---------------------------------------------------------------------------
# descriptive statistics
# ---------------------------------------------------------------------------
def group_stats(df: pd.DataFrame) -> pd.DataFrame:
    rows = []

    def add(group_name: str, feature: str, label: str, sub: pd.DataFrame) -> None:
        if len(sub) == 0:
            return
        rows.append(
            {
                "family": group_name,
                "feature": feature,
                "group": label,
                "n": len(sub),
                "reuse_rate": float(sub["reused"].mean()),
            }
        )

    d = df[df["has_description"] == 1].copy()
    d["q"] = pd.qcut(d["description_len"], 5, labels=False, duplicates="drop")
    for q, sub in d.groupby("q"):
        add("A_description", "description_len", f"Q{int(q) + 1}", sub)
    add("A_description", "description_len", "no description", df[df["has_description"] == 0])

    d = df.copy()
    d["q"] = pd.qcut(d["body_chars"], 5, labels=False, duplicates="drop")
    for q, sub in d.groupby("q"):
        add("B_file_size", "body_chars", f"Q{int(q) + 1}", sub)

    for lang, sub in df.groupby("language_group"):
        add("C_repo_language", "language_group", str(lang), sub)

    d = df.copy()
    d["q"] = pd.cut(d["stars"], STAR_BINS, labels=STAR_LABELS)
    for label, sub in d.groupby("q", observed=True):
        add("D_popularity", "stars", str(label), sub)

    for feat in ["has_scripts", "has_references"]:
        for val, sub in df.groupby(feat):
            add("E_composition", feat, "yes" if val == 1 else "no", sub)

    return pd.DataFrame(rows)


def univariate_tests(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for feat in NUMERIC:
        a = df.loc[df["reused"] == 1, feat].astype(float)
        b = df.loc[df["reused"] == 0, feat].astype(float)
        u, p_u = stats.mannwhitneyu(a, b, alternative="two-sided")
        r, p_r = stats.pointbiserialr(df["reused"], df[feat].astype(float))
        rows.append(
            {
                "feature": feat,
                "median_reused": float(a.median()),
                "median_not_reused": float(b.median()),
                "mean_reused": float(a.mean()),
                "mean_not_reused": float(b.mean()),
                "mannwhitney_p": float(p_u),
                "pointbiserial_r": float(r),
                "pointbiserial_p": float(p_r),
            }
        )
    tab = pd.crosstab(df["language_group"], df["reused"])
    chi2, p, dof, _ = stats.chi2_contingency(tab)
    rows.append(
        {
            "feature": "language_group",
            "chi2": float(chi2),
            "dof": int(dof),
            "p": float(p),
            "cramers_v": float(np.sqrt(chi2 / (tab.values.sum() * (min(tab.shape) - 1)))),
        }
    )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# models
# ---------------------------------------------------------------------------
def make_prep() -> ColumnTransformer:
    return ColumnTransformer(
        [
            ("num", StandardScaler(), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), CATEGORICAL),
        ]
    )


def design_matrix(df: pd.DataFrame) -> pd.DataFrame:
    return pd.get_dummies(df[FEATURES], columns=CATEGORICAL, drop_first=True, dtype=float)


def cross_validate(model, X: pd.DataFrame, y: pd.Series):
    """Out-of-fold probabilities plus the final fold's fitted model and holdout."""
    cv = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)
    oof = np.zeros(len(y), dtype=float)
    last_model, last_idx = None, None
    for train_idx, val_idx in cv.split(X, y):
        fitted = clone(model)
        fitted.fit(X.iloc[train_idx], y.iloc[train_idx])
        oof[val_idx] = fitted.predict_proba(X.iloc[val_idx])[:, 1]
        last_model, last_idx = fitted, val_idx
    return oof, last_model, last_idx


def family_importance(model, X_val: pd.DataFrame, y_val: pd.Series):
    rng = np.random.default_rng(SEED)
    base = roc_auc_score(y_val, model.predict_proba(X_val)[:, 1])
    results = {}
    for fam in list(FAMILIES) + ["G_controls"]:
        cols = [c for c in FEATURES if family_of(c) == fam]
        ohe_cols = [c for c in X_val.columns if family_of(c) == fam]
        if not ohe_cols:
            continue
        drops = []
        for _ in range(PERM_REPEATS):
            shuffled = X_val.copy()
            for col in ohe_cols:
                shuffled[col] = rng.permutation(shuffled[col].to_numpy())
            drops.append(base - roc_auc_score(y_val, model.predict_proba(shuffled)[:, 1]))
        results[fam] = {
            "mean_auc_drop": float(np.mean(drops)),
            "std": float(np.std(drops)),
            "features": cols,
        }
    return base, results


def run_models(df: pd.DataFrame, tag: str = "", n_trees: int = N_TREES,
               include_logistic: bool = True) -> dict:
    X = df[FEATURES]
    y = df["reused"]
    summary: dict = {"n_contents": int(len(df)), "n_reused": int(y.sum()),
                     "reuse_rate": float(y.mean())}

    if include_logistic:
        print("  logistic regression ...")
        logit = Pipeline([("prep", make_prep()),
                          ("clf", LogisticRegression(max_iter=1000, solver="lbfgs"))])
        prob_lr, logit_model, _ = cross_validate(logit, X, y)
        summary["auc_logistic"] = float(roc_auc_score(y, prob_lr))

        names = list(logit_model.named_steps["prep"].get_feature_names_out())
        coefs = logit_model.named_steps["clf"].coef_[0]
        rows = []
        for name, coef in zip(names, coefs):
            clean = name.replace("num__", "").replace("cat__", "")
            base = "language_group" if clean.startswith("language_group_") else clean
            rows.append({
                "model": "logistic_regression",
                "feature": clean,
                "family": family_of(clean),
                "coef": float(coef),
                "odds_ratio_per_sd": float(np.exp(coef)),
            })
        pd.DataFrame(rows).to_csv(OUT / f"rq3_odds_ratios{tag}.csv", index=False)

    print(f"  random forest ({n_trees} trees, {N_FOLDS}-fold) ...")
    X_rf = design_matrix(df)
    rf = RandomForestClassifier(
        n_estimators=n_trees, min_samples_leaf=20, class_weight="balanced_subsample",
        random_state=SEED, n_jobs=-1,
    )
    prob_rf, rf_model, val_idx = cross_validate(rf, X_rf, y)
    summary["auc_random_forest"] = float(roc_auc_score(y, prob_rf))

    gini = pd.DataFrame({
        "model": "random_forest",
        "feature": X_rf.columns,
        "family": [family_of(c) for c in X_rf.columns],
        "importance": rf_model.feature_importances_,
    })
    gini.to_csv(OUT / f"rq3_rf_gini{tag}.csv", index=False)

    print(f"  family permutation importance on {min(PERM_SAMPLE, len(val_idx)):,} held-out rows ...")
    rng = np.random.default_rng(SEED)
    pick = rng.choice(val_idx, size=min(PERM_SAMPLE, len(val_idx)), replace=False)
    base_auc, fam_auc = family_importance(rf_model, X_rf.iloc[pick], y.iloc[pick])
    summary["holdout_auc"] = float(base_auc)
    summary["family_auc_drop"] = fam_auc

    fam_df = pd.DataFrame(
        [{"family": k, "mean_auc_drop": v["mean_auc_drop"], "std": v["std"]}
         for k, v in fam_auc.items()]
    ).sort_values("mean_auc_drop", ascending=False)
    fam_df.to_csv(OUT / f"rq3_family_importance{tag}.csv", index=False)

    ranked = sorted(((k, v["mean_auc_drop"]) for k, v in fam_auc.items() if k in FAMILIES),
                    key=lambda kv: -kv[1])
    summary["top_family"] = ranked[0][0]
    summary["ranking"] = [k for k, _ in ranked]
    summary["control_auc_drop"] = fam_auc.get("G_controls", {}).get("mean_auc_drop")
    return summary


# ---------------------------------------------------------------------------
# figures
# ---------------------------------------------------------------------------
def make_figures(df: pd.DataFrame) -> None:
    plt.rcParams.update({"figure.dpi": 150, "font.size": 9, "axes.grid": True, "grid.alpha": 0.3})

    def quintile_plot(column: str, xlabel: str, title: str, color: str, fname: str) -> None:
        d = df.copy()
        d["q"] = pd.qcut(d[column], 5, labels=False, duplicates="drop")
        g = d.groupby("q")["reused"].agg(["mean", "size"])
        fig, ax = plt.subplots(figsize=(4.2, 3.0))
        ax.bar([f"Q{int(i) + 1}" for i in g.index], g["mean"], color=color)
        for i, (rate, n) in enumerate(zip(g["mean"], g["size"])):
            ax.text(i, rate + 0.004, f"{rate:.1%}", ha="center", fontsize=8)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("% of skills reused")
        ax.set_ylim(0, max(g["mean"]) * 1.3)
        ax.set_title(title)
        fig.tight_layout()
        fig.savefig(OUT / fname)
        plt.close(fig)

    quintile_plot("body_chars", "Skill body size quintile (smaller → larger)",
                  "Reuse rate by file size", "#4C78A8", "fig_reuse_by_size.png")

    d = df.copy()
    d["bucket"] = pd.cut(d["stars"], STAR_BINS, labels=STAR_LABELS)
    g = d.groupby("bucket", observed=True)["reused"].agg(["mean", "size"])
    fig, ax = plt.subplots(figsize=(4.8, 3.0))
    ax.bar(range(len(g)), g["mean"] * 100, color="#F58518")
    for i, (rate, n) in enumerate(zip(g["mean"], g["size"])):
        ax.text(i, rate * 100 + 0.5, f"{rate:.1%}", ha="center", fontsize=8)
    ax.set_xticks(range(len(g)))
    ax.set_xticklabels(g.index)
    ax.set_xlabel("Host-repository stars")
    ax.set_ylabel("% of skills reused")
    ax.set_ylim(0, max(g["mean"]) * 130)
    ax.set_title("Reuse rate by repo popularity")
    fig.tight_layout()
    fig.savefig(OUT / "fig_reuse_by_popularity.png")
    plt.close(fig)

    for subset, fname, title in [
        (df, "fig_reuse_by_language.png", "Reuse rate by repository language"),
        (df[df["host_repo_skill_count"] <= 10], "fig_reuse_by_language_nomega.png",
         "Reuse rate by language (repos with ≤10 skills)"),
    ]:
        lang = subset.groupby("language_group")["reused"].agg(["mean", "size"])
        lang = lang[lang["size"] >= 30].sort_values("mean")
        fig, ax = plt.subplots(figsize=(5.4, 3.6))
        ax.barh(lang.index, lang["mean"] * 100, color="#54A24B")
        ax.set_xlabel("% of skills reused")
        ax.set_title(title)
        fig.tight_layout()
        fig.savefig(OUT / fname)
        plt.close(fig)

    fam = pd.read_csv(OUT / "rq3_family_importance.csv")
    labels = fam["family"].map(NICE).fillna(fam["family"])
    colors = ["#9D9D9D" if f == "G_controls" else "#B279A2" for f in fam["family"]]
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    ax.barh(labels, fam["mean_auc_drop"], xerr=fam["std"], color=colors, ecolor="#333")
    ax.set_xlabel("AUC drop when the attribute family is shuffled")
    ax.set_title("Which attribute predicts reuse? (random forest)")
    ax.invert_yaxis()
    fig.tight_layout()
    fig.savefig(OUT / "fig_family_importance.png")
    plt.close(fig)

    d = df.copy()
    d["bucket"] = pd.cut(d["host_repo_skill_count"], [0, 1, 5, 20, 100, 10**9],
                         labels=["1", "2–5", "6–20", "21–100", "100+"])
    g = d.groupby("bucket", observed=True)["reused"].agg(["mean", "size"])
    fig, ax = plt.subplots(figsize=(4.8, 3.2))
    ax.bar(range(len(g)), g["mean"] * 100, color="#72B7B2")
    for i, (rate, n) in enumerate(zip(g["mean"], g["size"])):
        ax.text(i, rate * 100 + 1, f"{rate:.0%}\n(n={n:,})", ha="center", fontsize=7)
    ax.set_xticks(range(len(g)))
    ax.set_xticklabels(g.index)
    ax.set_xlabel("Skills shipped by the hosting repository")
    ax.set_ylabel("% of skills reused")
    ax.set_title("Reuse rate by hosting-repo size")
    ax.set_ylim(0, max(g["mean"]) * 160)
    fig.tight_layout()
    fig.savefig(OUT / "fig_reuse_by_host_repo_size.png")
    plt.close(fig)

    d = df[df["has_description"] == 1].copy()
    d["bin"] = pd.cut(d["description_len"], [0, 50, 100, 200, 400, 800, 10**9])
    g = d.groupby("bin", observed=True)["reused"].agg(["mean", "size"])
    g = g[g["size"] >= 30]
    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    ax.plot(range(len(g)), g["mean"] * 100, "o-", color="#E45756")
    ax.set_xticks(range(len(g)))
    ax.set_xticklabels([str(i) for i in g.index], fontsize=7)
    ax.set_xlabel("Description length (chars)")
    ax.set_ylabel("% of skills reused")
    ax.set_title("Reuse rate by description length")
    fig.tight_layout()
    fig.savefig(OUT / "fig_reuse_by_description.png")
    plt.close(fig)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--figures-only", action="store_true",
                        help="regenerate figures from the prepared table only")
    parser.add_argument("--stats-only", action="store_true",
                        help="regenerate descriptive stats and figures only")
    args = parser.parse_args()

    print("loading prepared table ...")
    df = load()
    print(f"  {len(df):,} contents, {df.reused.mean():.2%} reused")

    if args.figures_only:
        make_figures(df)
        print("regenerated figures")
        return

    gs = group_stats(df)
    gs.to_csv(OUT / "rq3_group_stats.csv", index=False)
    print("running univariate tests ...")
    univariate_tests(df).to_csv(OUT / "rq3_univariate.csv", index=False)

    if args.stats_only:
        make_figures(df)
        print("regenerated descriptive stats and figures")
        return

    print("fitting full-data models ...")
    summary = run_models(df)
    make_figures(df)

    print("sensitivity analyses ...")
    sensitivity = {}
    for thr in (50, 10):
        print(f"  host repos with <= {thr} skills ...")
        sub = df[df["host_repo_skill_count"] <= thr].reset_index(drop=True)
        s = run_models(sub, tag=f"_nomega{thr}", n_trees=SENS_TREES,
                       include_logistic=False)
        sensitivity[f"repos_with_le_{thr}_skills"] = {
            "n_contents": s["n_contents"],
            "reuse_rate": s["reuse_rate"],
            "auc_rf": s["auc_random_forest"],
            "holdout_auc": s["holdout_auc"],
            "ranking": s["ranking"],
            "top_family": s["top_family"],
            "family_auc_drop": {k: round(v["mean_auc_drop"], 4)
                                for k, v in s["family_auc_drop"].items()},
        }
    summary["sensitivity"] = sensitivity
    summary["config"] = {
        "n_folds": N_FOLDS,
        "n_trees": N_TREES,
        "perm_sample": PERM_SAMPLE,
        "perm_repeats": PERM_REPEATS,
        "sensitivity_trees": SENS_TREES,
        "seed": SEED,
    }

    (OUT / "rq3_results.json").write_text(json.dumps(summary, indent=2, default=float))
    print(json.dumps({k: v for k, v in summary.items() if k != "family_auc_drop"},
                     indent=2, default=float))


if __name__ == "__main__":
    main()
