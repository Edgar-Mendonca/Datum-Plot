## 0.6.2 — (date set at release)

Machine learning, second step: regression by a random forest or a neural network, redundancy analysis, and predictions for new rows.

**New**
- **Modules › Machine Learning › Regression:** predict a number from the other columns of a table of many variables with a **random forest** or a small **neural network** (the predictors and the answer are scaled for it). Choose the **Answer**; the other ticked columns are the predictors.
- Each row is predicted by a model that did not learn from it (**cross-validation**: 5 folds by default, 10, or leave-one-out for small tables). The results give R², RMSE and MAE of those predictions next to a least-squares fit of the same predictors, so you see whether machine learning is worth it, and say when the model learns noise.
- **Which predictors matter:** each predictor shuffled in turn, and how much the cross-validated R² drops (mean and spread over 10 shuffles), as a table and a bar graph. **Predicted vs measured** is drawn with the 1:1 line, least squares beside it.
- **Redundancy Analysis:** how much of several response variables a set of explanatory variables explains: total, constrained and unconstrained variance, R² and adjusted R², each axis's share, permutation tests of the whole model and of each axis, and a **triplot** of the rows, the responses and the explanatory arrows. Responses can be scaled to SD 1 when their units differ.
- **Predict New Rows:** open a table of new rows whose columns are named as a model's predictors and choose the model. It is fitted again to every row of its own table and predicts each new row, marking rows outside the range it learned from. It works for regression now and for classification models too.
- A **seed** (1 by default) fixes every random step and is shown in the results: the same data give the same numbers on every computer.
