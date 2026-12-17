"""Load the saved pure-Python regression model and predict marks.

No Scikit-learn / NumPy is needed for inference: the model is a plain dictionary of
standardisation parameters and linear weights produced by src/train_model.py.
"""

import math
import pickle
from functools import lru_cache
from pathlib import Path

from src import config

MODEL_PATH = config.MODEL_PATH
FEATURES = ["attendance", "study_hours", "previous_marks", "assignment_score"]
REQUIRED_KEYS = {
    "algorithm", "features", "x_means", "x_scales", "y_mean", "y_scale", "weights", "bias",
}


class ModelUnavailable(RuntimeError):
    """Raised when the saved model file is missing or malformed."""


def _read_artifact(model_path):
    path = Path(model_path)
    if not path.is_file():
        raise ModelUnavailable(f"Model file not found: {path}")
    try:
        import joblib  # the artifact was saved with joblib when it was available
        return joblib.load(path)
    except ImportError:
        pass
    with path.open("rb") as handle:
        return pickle.load(handle)


def load_model(model_path=MODEL_PATH):
    """Load and validate the model dictionary."""
    try:
        model = _read_artifact(model_path)
    except ModelUnavailable:
        raise
    except Exception as error:  # corrupted pickle, incompatible format, etc.
        raise ModelUnavailable(f"Could not read the saved model: {error}") from error

    if not isinstance(model, dict) or not REQUIRED_KEYS.issubset(model):
        raise ModelUnavailable("The saved model file has an unsupported format.")
    if list(model["features"]) != FEATURES:
        raise ModelUnavailable("The saved model feature order does not match the inputs.")
    numbers = [*model["x_means"], *model["x_scales"], *model["weights"],
               model["y_mean"], model["y_scale"], model["bias"]]
    if any(len(model[key]) != len(FEATURES) for key in ("x_means", "x_scales", "weights")):
        raise ModelUnavailable("The saved model has the wrong number of parameters.")
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in numbers):
        raise ModelUnavailable("The saved model contains non-numeric parameters.")
    if any(scale == 0 for scale in model["x_scales"]):
        raise ModelUnavailable("The saved model contains a zero feature scale.")
    return model


@lru_cache(maxsize=1)
def get_model():
    return load_model()


def validate_inputs(attendance, study_hours, previous_marks, assignment_score):
    """Return cleaned float inputs or raise ValueError with a friendly message."""
    values = {
        "attendance": attendance,
        "study_hours": study_hours,
        "previous_marks": previous_marks,
        "assignment_score": assignment_score,
    }
    labels = {
        "attendance": "Attendance", "study_hours": "Daily study hours",
        "previous_marks": "Previous exam marks", "assignment_score": "Assignment score",
    }
    cleaned = {}
    for key, raw in values.items():
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise ValueError(f"{labels[key]} must be a number.") from None
        low, high = config.INPUT_LIMITS[key]
        if not math.isfinite(value) or not low <= value <= high:
            raise ValueError(f"{labels[key]} must be between {low:g} and {high:g}.")
        cleaned[key] = value
    return cleaned


def predict_marks(attendance, study_hours, previous_marks, assignment_score, model=None):
    """Return predicted final marks clamped to 0-100."""
    model = model or get_model()
    inputs = validate_inputs(attendance, study_hours, previous_marks, assignment_score)
    values = [inputs[name] for name in FEATURES]
    normalized = [
        (value - mean) / scale
        for value, mean, scale in zip(values, model["x_means"], model["x_scales"])
    ]
    z = sum(w * v for w, v in zip(model["weights"], normalized)) + model["bias"]
    prediction = model["y_mean"] + model["y_scale"] * z
    return max(0.0, min(100.0, prediction))


def feature_contributions(inputs, model=None):
    """Per-feature contribution (in marks) relative to the training-set average student."""
    model = model or get_model()
    contributions = {}
    for index, name in enumerate(FEATURES):
        z = (inputs[name] - model["x_means"][index]) / model["x_scales"][index]
        contributions[name] = model["weights"][index] * z * model["y_scale"]
    return contributions


if __name__ == "__main__":
    student_model = load_model()
    print(f"Algorithm: {student_model['algorithm']}")
    print(f"Sample predicted marks: {predict_marks(85, 2.5, 70, 80, model=student_model):.1f}")
