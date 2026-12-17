## 0.6.1 — (date of release)

Machine learning, first step: classification, in the new Machine Learning module.

**New**
- **Modules › Machine Learning › Classification:** on a table of many variables, learn which group each row belongs to from its other values. The **Answer** is the group (the row titles, or a variable of group numbers 1, 2, 3…); the other ticked variables are the predictors. Rows with a missing value are left out and counted.
- Three methods: a **support vector machine** (RBF kernel for curved boundaries or linear for straight ones, with its cost C), a **random forest** (many decision trees voting) or **k-nearest neighbours**. The support vector machine and k-nearest neighbours scale each predictor to mean 0 and SD 1 within each training set, and the results say so.
- **Cross-validation** says how well the model does on rows it has not seen: 5 stratified folds by default (or 10, 3, or leave-one-out for small tables). The results give the accuracy, the balanced accuracy, Cohen's kappa, each group's precision, recall and F1, the accuracy of always guessing the largest group (with a P value for doing better), and the accuracy on the training rows, so overfitting shows.
- **The confusion matrix** as a table and a heat map; **which predictors matter** (permutation importance: the drop in accuracy on held-out rows when one predictor is shuffled, with its spread) as a bar graph; with two predictors, a picture of the **decision regions** with the rows over them (crosses for those the cross-validation got wrong); each row's actual and predicted group.
- **Reproducible:** a **seed** (1 by default) fixes every random step and is shown in the results, so the same data give the same numbers on every computer.
- The k-nearest neighbours predictions were checked against R's class::knn.
