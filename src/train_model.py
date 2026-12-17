"""Train and evaluate a pure-Python linear regression student marks model."""

import csv
import math
import pickle
import random
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_ROOT / "data" / "student_data.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "student_model.pkl"
FEATURES = ["attendance", "study_hours", "previous_marks", "assignment_score"]
TARGET = "final_marks"
ITERATIONS = 3000
LEARNING_RATE = 0.03


def load_dataset():
    """Read and validate the numeric features and target from the existing CSV."""
    if not DATA_PATH.is_file() or DATA_PATH.stat().st_size == 0:
        raise FileNotFoundError(f"Dataset is missing or empty: {DATA_PATH}")

    feature_rows = []
    target_rows = []
    with DATA_PATH.open(newline="", encoding="utf-8-sig") as data_file:
        reader = csv.DictReader(data_file)
        if not reader.fieldnames:
            raise ValueError("The dataset has no column headers.")
        required = FEATURES + [TARGET]
        missing = [column for column in required if column not in reader.fieldnames]
        if missing:
            raise ValueError(f"Dataset is missing required columns: {', '.join(missing)}")

        for row_number, row in enumerate(reader, start=2):
            try:
                feature_rows.append([float(row[name]) for name in FEATURES])
                target_rows.append(float(row[TARGET]))
            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Required values must be numeric and present on CSV row {row_number}."
                ) from error

    if len(target_rows) < 10:
        raise ValueError("At least 10 student records are required for an 80/20 split.")
    if not all(math.isfinite(value) for row in feature_rows for value in row):
        raise ValueError("Feature values must be finite numbers.")
    if not all(math.isfinite(value) and 0 <= value <= 100 for value in target_rows):
        raise ValueError("All final_marks values must be finite numbers between 0 and 100.")
    return feature_rows, target_rows


def train_linear_regression(X_train, y_train):
    """Fit standardized linear regression weights with batch gradient descent."""
    feature_count = len(FEATURES)
    sample_count = len(X_train)

    # Derive scaling parameters from training rows only to avoid test-data leakage.
    x_means = [
        sum(row[index] for row in X_train) / sample_count
        for index in range(feature_count)
    ]
    x_scales = []
    for index in range(feature_count):
        variance = sum((row[index] - x_means[index]) ** 2 for row in X_train) / sample_count
        scale = math.sqrt(variance)
        x_scales.append(scale if scale > 0 else 1.0)

    y_mean = sum(y_train) / sample_count
    y_variance = sum((value - y_mean) ** 2 for value in y_train) / sample_count
    y_scale = math.sqrt(y_variance) or 1.0
    normalized_x = [
        [(row[i] - x_means[i]) / x_scales[i] for i in range(feature_count)]
        for row in X_train
    ]
    normalized_y = [(value - y_mean) / y_scale for value in y_train]

    weights = [0.0] * feature_count
    bias = 0.0
    for _ in range(ITERATIONS):
        weight_gradients = [0.0] * feature_count
        bias_gradient = 0.0
        for row, actual in zip(normalized_x, normalized_y):
            error = sum(weight * value for weight, value in zip(weights, row)) + bias - actual
            bias_gradient += error
            for index, value in enumerate(row):
                weight_gradients[index] += error * value

        bias -= LEARNING_RATE * bias_gradient / sample_count
        for index in range(feature_count):
            weights[index] -= LEARNING_RATE * weight_gradients[index] / sample_count

    return {
        "algorithm": "PurePythonGradientDescentLinearRegression",
        "features": FEATURES,
        "x_means": x_means,
        "x_scales": x_scales,
        "y_mean": y_mean,
        "y_scale": y_scale,
        "weights": weights,
        "bias": bias,
    }


def predict(model, row):
    """Predict a single row of features and clamp marks to the 0-100 range."""
    normalized = [
        (value - mean) / scale
        for value, mean, scale in zip(row, model["x_means"], model["x_scales"])
    ]
    normalized_prediction = sum(
        weight * value for weight, value in zip(model["weights"], normalized)
    ) + model["bias"]
    return max(0.0, min(100.0, model["y_mean"] + model["y_scale"] * normalized_prediction))


def save_model(model):
    """Save with Joblib when available; fall back to standard-library pickle."""
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        import joblib
    except ImportError:
        with MODEL_PATH.open("wb") as model_file:
            pickle.dump(model, model_file, protocol=pickle.HIGHEST_PROTOCOL)
        return "pickle"
    joblib.dump(model, MODEL_PATH)
    return "joblib"


def main():
    try:
        X, y = load_dataset()

        # A seeded shuffle gives a repeatable 80/20 split without external libraries.
        indices = list(range(len(y)))
        random.Random(42).shuffle(indices)
        test_count = math.ceil(len(indices) * 0.2)
        test_indices = indices[:test_count]
        train_indices = indices[test_count:]
        X_train = [X[index] for index in train_indices]
        y_train = [y[index] for index in train_indices]
        X_test = [X[index] for index in test_indices]
        y_test = [y[index] for index in test_indices]

        model = train_linear_regression(X_train, y_train)
        predictions = [predict(model, row) for row in X_test]
        errors = [actual - predicted for actual, predicted in zip(y_test, predictions)]
        mae = sum(abs(error) for error in errors) / len(errors)
        mse = sum(error * error for error in errors) / len(errors)
        rmse = math.sqrt(mse)
        target_mean = sum(y_test) / len(y_test)
        total_variance = sum((actual - target_mean) ** 2 for actual in y_test)
        r2 = 1 - sum(error * error for error in errors) / total_variance if total_variance else 0.0

        storage_format = save_model(model)
        print(f"Algorithm: {model['algorithm']}")
        print(f"Training records: {len(train_indices)}")
        print(f"Testing records:  {len(test_indices)}")
        print("\nEvaluation metrics:")
        print(f"MAE:  {mae:.2f}")
        print(f"MSE:  {mse:.2f}")
        print(f"RMSE: {rmse:.2f}")
        print(f"R2:   {r2:.4f}")
        print("\nSample actual vs predicted marks:")
        print(f"{'Actual':>8} {'Predicted':>10}")
        for actual, predicted in list(zip(y_test, predictions))[:5]:
            print(f"{actual:8.1f} {predicted:10.1f}")
        print(f"\nModel saved with {storage_format} to: {MODEL_PATH}")
    except (OSError, csv.Error, ValueError, KeyError) as error:
        print(f"Training failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
