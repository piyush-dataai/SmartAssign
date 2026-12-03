
import joblib
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# 1. MODEL PATH
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "best_logistic_regression.pkl"

# --------------------------------------------------
# 2. LOAD MODEL
# --------------------------------------------------

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

model = joblib.load(MODEL_PATH)

# --------------------------------------------------
# 3. ORIGINAL 11 INPUT FEATURES
# --------------------------------------------------

INPUT_FEATURES = [
    "days_remaining",
    "estimated_hours",
    "completion_percentage",
    "pending_assignments",
    "daily_study_hours",
    "previous_late_submissions",
    "attendance_percentage",
    "days_since_assigned",
    "subject",
    "assignment_type",
    "assignment_difficulty"
]

# --------------------------------------------------
# 4. ALL 15 MODEL FEATURES
# --------------------------------------------------

FEATURES = [
    "subject",
    "assignment_type",
    "days_remaining",
    "assignment_difficulty",
    "estimated_hours",
    "completion_percentage",
    "pending_assignments",
    "daily_study_hours",
    "previous_late_submissions",
    "attendance_percentage",
    "days_since_assigned",
    "remaining_hours",
    "hours_per_day_needed",
    "study_deficit",
    "risk_history_score"
]

# --------------------------------------------------
# 5. VALIDATE MODEL
# --------------------------------------------------

def validate_model():

    if not hasattr(model, "predict_proba"):
        raise RuntimeError("Model does not support predict_proba().")

    if not hasattr(model, "named_steps"):
        raise RuntimeError("Expected a complete sklearn Pipeline.")

    if not hasattr(model, "feature_names_in_"):
        raise RuntimeError("Model does not contain feature_names_in_.")

    saved_features = list(model.feature_names_in_)

    if saved_features != FEATURES:
        raise RuntimeError(
            f"Model feature mismatch.\n"
            f"Expected: {FEATURES}\n"
            f"Found: {saved_features}"
        )

    if 1 not in model.classes_:
        raise RuntimeError("Model does not contain class 1.")

    return True


validate_model()

# --------------------------------------------------
# 6. FEATURE ENGINEERING
# --------------------------------------------------

def create_engineered_features(data):

    input_data = data.copy()

    remaining_hours = (
        input_data["estimated_hours"]
        * (1 - input_data["completion_percentage"] / 100)
    )

    hours_per_day_needed = (
        remaining_hours / (input_data["days_remaining"] + 1)
    )

    study_deficit = (
        hours_per_day_needed - input_data["daily_study_hours"]
    )

    risk_history_score = (
        input_data["pending_assignments"]
        * (input_data["previous_late_submissions"] + 1)
    )

    input_data.update({
        "remaining_hours": remaining_hours,
        "hours_per_day_needed": hours_per_day_needed,
        "study_deficit": study_deficit,
        "risk_history_score": risk_history_score
    })

    return input_data


# --------------------------------------------------
# 7. PREDICTION FUNCTION
# --------------------------------------------------

def predict_assignment(data):

    missing_features = [
        feature for feature in INPUT_FEATURES
        if feature not in data
    ]

    if missing_features:
        raise ValueError(
            f"Missing input features: {missing_features}"
        )

    # Generate four additional features
    input_data = create_engineered_features(data)

    # Prepare all 15 features in model training order
    input_df = pd.DataFrame(
        [[input_data[feature] for feature in FEATURES]],
        columns=FEATURES
    )

    prediction = int(model.predict(input_df)[0])

    classes = list(model.classes_)
    late_index = classes.index(1)

    late_probability = float(
        model.predict_proba(input_df)[0][late_index]
    )

    risk_percentage = round(late_probability * 100, 2)

    if risk_percentage < 30:
        risk_level = "Low"
    elif risk_percentage < 60:
        risk_level = "Moderate"
    else:
        risk_level = "High"

    return {
        "prediction": prediction,
        "prediction_label": (
            "Late Submission"
            if prediction == 1
            else "On-Time Submission"
        ),
        "late_probability": risk_percentage,
        "risk_level": risk_level
    }


# --------------------------------------------------
# 8. RISK DIAGNOSIS
# --------------------------------------------------

def generate_diagnosis(data, prediction_result):

    engineered = create_engineered_features(data)

    remaining_hours = engineered["remaining_hours"]

    required_daily_hours = engineered["hours_per_day_needed"]

    available_hours = data["daily_study_hours"]

    reasons = []
    recommendations = []

    if data["days_remaining"] <= 2:
        reasons.append("Deadline is very close.")
        recommendations.append(
            "Prioritize this assignment immediately."
        )

    if required_daily_hours > available_hours:
        reasons.append(
            "Available study hours are insufficient "
            "for the remaining workload."
        )
        recommendations.append(
            "Increase available study time or seek help."
        )

    if data["completion_percentage"] < 30:
        reasons.append("Assignment completion is low.")
        recommendations.append(
            "Break the assignment into smaller tasks."
        )

    if data["pending_assignments"] >= 4:
        reasons.append("High pending assignment workload.")
        recommendations.append(
            "Organize assignments according to deadlines."
        )

    if data["previous_late_submissions"] >= 2:
        reasons.append(
            "Previous late submissions indicate a "
            "possible time-management challenge."
        )
        recommendations.append(
            "Start future assignments earlier."
        )

    if data["attendance_percentage"] < 70:
        reasons.append("Attendance is relatively low.")
        recommendations.append(
            "Review missed lectures and course material."
        )

    if not reasons:
        reasons.append("No major workload warning detected.")

    if not recommendations:
        recommendations.append(
            "Continue following your current study schedule."
        )

    return {
        "remaining_hours": round(remaining_hours, 2),
        "required_daily_hours": round(required_daily_hours, 2),
        "available_daily_hours": available_hours,
        "reasons": reasons,
        "recommendations": recommendations
    }
