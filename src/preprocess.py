"""Input preprocessing helpers.

Input validation lives in src/predict.py (validate_inputs) and feature scaling is
stored inside the saved model, so no separate preprocessing step is required.
"""

from src.predict import FEATURES, validate_inputs  # noqa: F401
