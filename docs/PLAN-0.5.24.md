# PLAN 0.5.24: machine learning (B59)

Written 2026-12-14, after 0.5.23. Planned in PLAN-0.5.0 (phase 4, "go beyond"), where scikit-learn was approved as a
new library with a release of its own; moved after the tester's issues in PLAN-0.5.18. **Questions are at the end;
nothing is built before the answers.**

## 1. Where we stand (checked in the code, 0.5.23)

A table of many variables (`multi`) already has: multiple, logistic and Poisson regression; correlation; PCA;
hierarchical and k-means clustering; MANOVA; Fisher's linear discriminant analysis (as MASS::lda); factor analysis;
a clustered heat map; a scatter matrix. What is missing is **prediction**: learn from rows whose answer is known, say
how well that works on rows the model has not seen, and give the answer for new rows. Also **redundancy analysis**
(how much of one set of variables another set explains), common in ecology and chemistry.

## 2. What 0.5.24 brings

Every method reads a table of many variables. The analysis dialog has **Answer** (the column to learn: a group for
classification, a number for regression) and **Predictors** (the other columns, all by default). Like every analysis,
the result is linked: change the data and it is recomputed.

**Classification** (the answer is a group, a text column or a column of group numbers):
- methods: **support vector machine** (RBF or linear kernel), **random forest**, **k-nearest neighbours**;
- **cross-validation** (k-fold, stratified, 5 folds by default; or leave-one-out for small tables): accuracy,
  balanced accuracy, Cohen's kappa, and per group precision, recall and F1;
- the **confusion matrix** as a table and as a heat map;
- **which predictors matter**: permutation importance (the drop in accuracy when a predictor is shuffled), with its
  spread over repeats, as a bar graph;
- with two predictors, a picture of the **decision regions** with the points over them.

**Regression** (the answer is a number):
- methods: **random forest** and **neural network** (a small multilayer network; the predictors are scaled for it);
- cross-validated **R², RMSE and MAE**, next to an ordinary least-squares fit of the same predictors, so you see
  whether the machine learning model is worth it;
- **predicted vs measured** (cross-validated predictions, the 1:1 line) and permutation importance.

**Redundancy analysis** (RDA): the response variables against the explanatory ones; the variance explained
(constrained vs unconstrained), each axis's share, a permutation test of the whole model and of each axis, and a
**triplot** (samples, response variables, explanatory arrows). Written with numpy (it is regression followed by PCA),
checked against R's `vegan::rda`.

**Predict new rows:** a model can be applied to another table with the same predictors (unknown samples); the
predictions (with the class probabilities for classification) go into a new results table.

**Reproducible:** every random step uses a **seed** (1 by default, shown in the results and kept in a study bundle),
so the same data give the same numbers every time and on every computer.

## 3. The library and the installer

scikit-learn 1.10 (Windows wheel 8.6 MB; it also needs joblib, threadpoolctl and narwhals, under 1 MB together).
Installed, it is about 40 MB; its test folders and bundled sample datasets are left out, and the measured installer
growth is reported in the release notes. `py/requirements.txt` gains the four libraries and `py/runtime.txt` goes
from 3 to 4, so installed apps download the new Python runtime once.

## 4. Testing

The usual rule: made-up data only, checked against outside values.
- SVM decisions and k-NN predictions against R (`e1071::svm` uses the same libsvm; `class::knn`) on generated data;
- random forest and neural network: their results depend on the library's random steps, so the tests check what does
  not: the same seed gives the same numbers; a clear structure is found (accuracy near 1 on well-separated groups,
  R² near 1 on a smooth function); pure noise is not (accuracy near chance, cross-validated R² near 0 or below);
- cross-validation folds, the confusion matrix and the scores against hand counts;
- RDA against `vegan::rda` (variance explained, eigenvalues, the permutation test's statistic).

**Answers (the user, 2026-12-14):** 1. two steps: **0.5.24 classification** (B59), **0.5.25 regression, redundancy
analysis and Predict New Rows** (B60), HDF5/NetCDF import moves to 0.5.26; 2. a new optional module **Machine
Learning**, on for new installs; 3. the methods as listed; 4. all the graphs. The unasked points go as recommended.

**Renumbered (the user, 2026-12-14):** languages come first as 0.6.0 (PLAN-0.6.0), so classification is **0.6.1**,
regression and redundancy analysis **0.6.2**, HDF5/NetCDF import **0.6.3**.

## 5. Questions

1. **One release or two?** (a) Two small steps, as you prefer since session 8 (recommended): **0.5.24
   classification**, **0.5.25 regression, redundancy analysis and Predict New Rows**; HDF5/NetCDF import moves to
   0.5.26. (b) All of it in 0.5.24, HDF5/NetCDF stays 0.5.25.
2. **Where in the window?** (a) A new optional module **Machine Learning** (Modules tab, its own ? card, on for new
   installs, switch it off to keep the ribbon short) (recommended); (b) in Analyze, beside PCA and clustering, for
   everyone.
3. **Methods.** (a) As listed: SVM, random forest and k-NN for classification; random forest and neural network for
   regression (recommended: each is well known and explainable in a ? card); (b) also gradient boosting; (c) fewer:
   random forest only.
4. **Graphs.** (a) All of them: confusion matrix, importance bars, decision regions (two predictors),
   predicted vs measured, RDA triplot (recommended); (b) the tables only, graphs later.

Not asked, as recommended unless you say otherwise: the seed is shown and can be changed; 5-fold stratified
cross-validation by default; the predictors are scaled automatically where a method needs it (SVM, k-NN, neural
network) and the results say so.
