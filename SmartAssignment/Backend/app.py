
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import date
import math

from .predictor import (
    INPUT_FEATURES,
    predict_assignment,
    generate_diagnosis
)

from .database import (
    initialize_database,
    add_assignment,
    get_all_assignments,
    get_assignment,
    update_assignment,
    delete_assignment,
    get_dashboard_stats
)

# --------------------------------------------------
# 1. INITIALIZE FLASK
# --------------------------------------------------

app = Flask(__name__)

CORS(app)

initialize_database()


# --------------------------------------------------
# 2. INPUT VALIDATION
# --------------------------------------------------

NUMERIC_FIELDS = {
    "days_remaining": (int, 0, 365),
    "estimated_hours": ((int, float), 0.01, 1000),
    "completion_percentage": ((int, float), 0, 100),
    "pending_assignments": (int, 0, 1000),
    "daily_study_hours": ((int, float), 0.01, 24),
    "previous_late_submissions": (int, 0, 10000),
    "attendance_percentage": ((int, float), 0, 100),
    "days_since_assigned": (int, 0, 10000)
}

STRING_FIELDS = [
    "title",
    "due_date",
    "subject",
    "assignment_type",
    "assignment_difficulty"
]


def validate_assignment(data):

    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object.")

    required_fields = INPUT_FEATURES + STRING_FIELDS

    missing = [
        field for field in required_fields
        if field not in data
    ]

    if missing:
        raise ValueError(
            f"Missing required fields: {missing}"
        )

    cleaned = {}

    for field in STRING_FIELDS:

        value = data[field]

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"{field} must be a non-empty string."
            )

        cleaned[field] = value.strip()

    # Validate due date
    try:
        due_date = date.fromisoformat(cleaned["due_date"])
    except ValueError:
        raise ValueError(
            "due_date must use YYYY-MM-DD format."
        )

    if due_date < date.today():
        raise ValueError(
            "Due date cannot be in the past."
        )

    # Validate numerical values
    for field, (expected_type, minimum, maximum) in NUMERIC_FIELDS.items():

        value = data[field]

        if isinstance(value, bool) or not isinstance(value, expected_type):
            raise ValueError(
                f"{field} must be a valid number."
            )

        if not math.isfinite(value):
            raise ValueError(
                f"{field} must be finite."
            )

        if not minimum <= value <= maximum:
            raise ValueError(
                f"{field} must be between {minimum} and {maximum}."
            )

        if expected_type is int and type(value) is not int:
            raise ValueError(
                f"{field} must be an integer."
            )

        cleaned[field] = value

    # Check date consistency
    calculated_days = (due_date - date.today()).days

    if cleaned["days_remaining"] != calculated_days:
        raise ValueError(
            f"days_remaining should be {calculated_days} "
            "based on the due_date."
        )

    return cleaned


# --------------------------------------------------
# 3. HOME ROUTE
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "message": "Welcome to SmartAssign API",
        "status": "Running",
        "version": "1.0"
    })


# --------------------------------------------------
# 4. HEALTH CHECK
# --------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "healthy",
        "model": "Logistic Regression",
        "database": "SQLite",
        "api": "SmartAssign"
    })


# --------------------------------------------------
# 5. PREDICTION API
# --------------------------------------------------

@app.route("/api/predict", methods=["POST"])
def predict():

    try:

        raw_data = request.get_json(silent=True)

        data = validate_assignment(raw_data)

        prediction = predict_assignment(data)

        diagnosis = generate_diagnosis(
            data,
            prediction
        )

        return jsonify({
            "success": True,
            "prediction": prediction,
            "diagnosis": diagnosis
        }), 200

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400


# --------------------------------------------------
# 6. ADD ASSIGNMENT API
# --------------------------------------------------

@app.route("/api/assignments", methods=["POST"])
def create_assignment():

    try:

        raw_data = request.get_json(silent=True)

        data = validate_assignment(raw_data)

        prediction = predict_assignment(data)

        diagnosis = generate_diagnosis(
            data,
            prediction
        )

        assignment_id = add_assignment(
            data,
            prediction,
            diagnosis
        )

        return jsonify({
            "success": True,
            "message": "Assignment created successfully.",
            "assignment_id": assignment_id,
            "prediction": prediction,
            "diagnosis": diagnosis
        }), 201

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400


# --------------------------------------------------
# 7. GET ALL ASSIGNMENTS
# --------------------------------------------------

@app.route("/api/assignments", methods=["GET"])
def assignments():

    records = get_all_assignments()

    return jsonify({
        "success": True,
        "total": len(records),
        "assignments": records
    })


# --------------------------------------------------
# 8. GET SINGLE ASSIGNMENT
# --------------------------------------------------

@app.route("/api/assignments/<int:assignment_id>", methods=["GET"])
def single_assignment(assignment_id):

    record = get_assignment(assignment_id)

    if not record:

        return jsonify({
            "success": False,
            "error": "Assignment not found."
        }), 404

    return jsonify({
        "success": True,
        "assignment": record
    })


# --------------------------------------------------
# 9. UPDATE ASSIGNMENT
# --------------------------------------------------

@app.route("/api/assignments/<int:assignment_id>", methods=["PATCH"])
def edit_assignment(assignment_id):

    try:

        if not get_assignment(assignment_id):

            return jsonify({
                "success": False,
                "error": "Assignment not found."
            }), 404

        data = request.get_json(silent=True)

        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object.")

        if set(data) != {"completion_percentage"}:
            raise ValueError(
                "Only completion_percentage can be updated here."
            )

        completion = data["completion_percentage"]

        if (
            isinstance(completion, bool)
            or not isinstance(completion, (int, float))
            or not math.isfinite(completion)
            or not 0 <= completion <= 100
        ):
            raise ValueError(
                "Completion must be between 0 and 100."
            )

        status = (
            "Completed"
            if completion == 100
            else "In Progress"
        )

        update_assignment(
            assignment_id,
            completion,
            status
        )

        return jsonify({
            "success": True,
            "message": "Assignment updated successfully.",
            "status": status
        })

    except ValueError as error:

        return jsonify({
            "success": False,
            "error": str(error)
        }), 400


# --------------------------------------------------
# 10. DELETE ASSIGNMENT
# --------------------------------------------------

@app.route("/api/assignments/<int:assignment_id>", methods=["DELETE"])
def remove_assignment(assignment_id):

    deleted = delete_assignment(assignment_id)

    if not deleted:

        return jsonify({
            "success": False,
            "error": "Assignment not found."
        }), 404

    return jsonify({
        "success": True,
        "message": "Assignment deleted successfully."
    })


# --------------------------------------------------
# 11. DASHBOARD API
# --------------------------------------------------

@app.route("/api/dashboard", methods=["GET"])
def dashboard():

    stats = get_dashboard_stats()

    return jsonify({
        "success": True,
        "dashboard": stats
    })


# --------------------------------------------------
# 12. STUDY PLANNER API
# --------------------------------------------------

@app.route("/api/study-plan", methods=["GET"])
def study_plan():

    records = get_all_assignments()

    active = [
        item for item in records
        if item["status"] != "Completed"
        and item["days_remaining"] >= 0
    ]

    # Prioritize assignments by urgency and predicted risk
    active.sort(
        key=lambda item: (
            item["days_remaining"],
            -item["late_probability"]
        )
    )

    schedule = []

    for item in active:

        remaining_hours = item["remaining_hours"]

        available_days = max(
            1, item["days_remaining"] + 1
        )

        required_daily_hours = round(
            remaining_hours / available_days, 2
        )

        schedule.append({
            "assignment_id": item["id"],
            "title": item["title"],
            "priority": item["risk_level"],
            "days_remaining": item["days_remaining"],
            "remaining_hours": remaining_hours,
            "recommended_hours_per_day": required_daily_hours
        })

    return jsonify({
        "success": True,
        "total_active_assignments": len(active),
        "study_plan": schedule,
        "note": (
            "This is a per-assignment workload recommendation, "
            "not a conflict-free daily timetable."
        )
    })


# --------------------------------------------------
# 13. RUN SERVER
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
