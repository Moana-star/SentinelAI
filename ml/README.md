# Machine-learning workspace

This directory will contain reproducible data preparation, training, evaluation, explainability, and inference code.

Keep training separate from normal Django request handling. Do not commit downloaded benchmark datasets or trained model binaries by default.

Suggested modules:
- `data_processing/`: schema checks, cleaning, label mapping and splits;
- `feature_engineering/`: transformations fitted on training data only;
- `training/`: baseline and candidate models;
- `evaluation/`: metrics, validation threshold selection and benchmarking;
- `explainability/`: SHAP integration and explanation validation;
- `inference/`: versioned model loading and bounded batch predictions.

No model performance is claimed until a documented experiment has produced the result.
