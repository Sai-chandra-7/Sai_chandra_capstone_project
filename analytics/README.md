# Module 2 — Analytics Pipeline (`/analytics`)

Titanic dataset: profiling → cleaning → EDA/data story → full classification pipeline (3 models,
tuning, imbalance handling) → a regression side-task, all in two ordered notebooks.

## Install

```bash
pip install pandas numpy seaborn matplotlib scikit-learn imbalanced-learn joblib scipy jupyter
```

## Run

Open and run top-to-bottom, in this order:

1. **`01_eda.ipynb`** — loads the Titanic dataset via `sns.load_dataset('titanic')` (needs
   internet the first time only; cached locally after that), immediately saves it as
   `titanic.csv` (the offline fallback), profiles it, cleans it, and builds the EDA data story.
2. **`02_modeling.ipynb`** — reads `titanic.csv` back with `pd.read_csv` (no second
   `sns.load_dataset` call anywhere), then runs the full modeling pipeline.

If `titanic.csv` is already present in this folder (it's committed), `02_modeling.ipynb` can be
run on its own without internet access at all.

## Files

| File | What it is |
|---|---|
| `01_eda.ipynb` | Part A — profiling, missing-value handling, univariate/bivariate/multivariate EDA, standardization check |
| `02_modeling.ipynb` | Part B — split, preprocessing pipeline, 3 classifiers, tuning, imbalance comparison, regression side-task, final comparison + saved pipeline |
| `titanic.csv` | The one raw load of the dataset, saved immediately after loading (Task 1) |
| `titanic_clean_eda.csv` | The EDA-stage cleaned copy from `01_eda.ipynb`, saved for reference only — not read by the modeling notebook |
| `best_pipeline.joblib` | The tuned Random Forest, saved as a complete pipeline (preprocessing + estimator together) |
| `charts/` | The same 10 charts from the two notebooks, exported as standalone PNGs (histograms, box plots, correlation heatmap, survival-story charts, confusion matrices, ROC curves, decision tree, residual plot) — the notebooks already show these inline in their saved outputs; this folder is just a supporting-artifact copy per the submission checklist |

## Key design decisions

**Missing-value handling (Task 2)** used the stated threshold rule against the actual measured
percentages: `embarked`/`embark_town` (0.22% each, same 2 rows) → dropped; `age` (19.87%) →
median imputation; `deck` (77.22%) → dropped entirely, since a "missing" category at that rate
would carry almost no information and `deck` isn't used anywhere in Part B anyway.

**Two different cleaning passes, on purpose.** `01_eda.ipynb`'s cleaning (Task 2) runs on the
full dataset, since it's only for EDA/visualization. `02_modeling.ipynb` re-reads the *raw*
`titanic.csv` and does its own imputation *inside* the scikit-learn pipeline (`SimpleImputer`,
fit on the training split only), specifically so nothing about the test set can leak into the
imputed values. These are deliberately not the same values — Task 8 explicitly allows this.

**Correlation matrix (Task 4)** is restricted to `survived, pclass, age, sibsp, parch, fare`,
excluding `adult_male`/`alone` since both are directly derivable from other columns, not
independently measured features. The two strongest off-diagonal pairs by absolute value are
`pclass`–`fare` (≈ -0.55) and `sibsp`–`parch` (≈ +0.42) — see the notebook for the full
interpretation.

**Imbalance comparison (Task 11)** used Logistic Regression as the one model tested three ways.
SMOTE (train-fold only) came out ahead of both the baseline and `class_weight='balanced'` on F1.

**Final recommendation (Task 14):** deploy the Random Forest — it leads on accuracy, precision,
and F1 among the three classifiers, and its OOB score closely tracks its cross-validated
accuracy after tuning, suggesting it isn't overfitting. Full reasoning with the actual numbers is
in the notebook.

**Saved artifact (Task 15):** `best_pipeline.joblib` is the complete fitted `Pipeline` — imputers,
encoder, scaler, and the tuned Random Forest together — not the bare classifier, so it can predict
directly on raw, unprocessed rows. The notebook reloads it with `joblib.load` and confirms this on
a raw test row before finishing.

## A note on this repository's git history

Per the assignment's acceptance criteria, this module was developed on a feature branch
(`analytics`) with at least two commits, then merged back into `main`.
