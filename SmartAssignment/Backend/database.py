
import sqlite3
from pathlib import Path
import json

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "smartassign.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# --------------------------------------------------
# CREATE DATABASE TABLE
# --------------------------------------------------

def initialize_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS assignments (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                title TEXT NOT NULL,
                due_date TEXT NOT NULL,

                subject TEXT NOT NULL,
                assignment_type TEXT NOT NULL,
                assignment_difficulty TEXT NOT NULL,

                days_remaining INTEGER NOT NULL,
                estimated_hours REAL NOT NULL,
                completion_percentage REAL NOT NULL,

                pending_assignments INTEGER NOT NULL,
                daily_study_hours REAL NOT NULL,
                previous_late_submissions INTEGER NOT NULL,
                attendance_percentage REAL NOT NULL,
                days_since_assigned INTEGER NOT NULL,

                prediction INTEGER,
                prediction_label TEXT,
                late_probability REAL,
                risk_level TEXT,

                remaining_hours REAL,
                status TEXT NOT NULL DEFAULT 'In Progress',

                diagnosis TEXT,
                recommendations TEXT,

                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


# --------------------------------------------------
# INSERT ASSIGNMENT
# --------------------------------------------------

def add_assignment(data, prediction, diagnosis):

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO assignments (
                title, due_date,
                subject, assignment_type,
                assignment_difficulty,
                days_remaining, estimated_hours,
                completion_percentage,
                pending_assignments,
                daily_study_hours,
                previous_late_submissions,
                attendance_percentage,
                days_since_assigned,
                prediction, prediction_label,
                late_probability, risk_level,
                remaining_hours, status,
                diagnosis, recommendations
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
        """, (
            data["title"],
            data["due_date"],
            data["subject"],
            data["assignment_type"],
            data["assignment_difficulty"],
            data["days_remaining"],
            data["estimated_hours"],
            data["completion_percentage"],
            data["pending_assignments"],
            data["daily_study_hours"],
            data["previous_late_submissions"],
            data["attendance_percentage"],
            data["days_since_assigned"],
            prediction["prediction"],
            prediction["prediction_label"],
            prediction["late_probability"],
            prediction["risk_level"],
            diagnosis["remaining_hours"],
            "Completed" if data["completion_percentage"] == 100 else "In Progress",
            json.dumps(diagnosis["reasons"]),
            json.dumps(diagnosis["recommendations"])
        ))

        return cursor.lastrowid


# --------------------------------------------------
# GET ALL ASSIGNMENTS
# --------------------------------------------------

def get_all_assignments():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM assignments
            ORDER BY due_date ASC, id DESC
        """).fetchall()

        return [dict(row) for row in rows]


# --------------------------------------------------
# GET SINGLE ASSIGNMENT
# --------------------------------------------------

def get_assignment(assignment_id):

    with get_connection() as conn:

        row = conn.execute("""
            SELECT * FROM assignments
            WHERE id = ?
        """, (assignment_id,)).fetchone()

        return dict(row) if row else None


# --------------------------------------------------
# UPDATE ASSIGNMENT
# --------------------------------------------------

def update_assignment(assignment_id, completion, status):

    with get_connection() as conn:

        cursor = conn.execute("""
            UPDATE assignments
            SET completion_percentage = ?,
                status = ?
            WHERE id = ?
        """, (completion, status, assignment_id))

        return cursor.rowcount > 0


# --------------------------------------------------
# DELETE ASSIGNMENT
# --------------------------------------------------

def delete_assignment(assignment_id):

    with get_connection() as conn:

        cursor = conn.execute("""
            DELETE FROM assignments
            WHERE id = ?
        """, (assignment_id,))

        return cursor.rowcount > 0


# --------------------------------------------------
# DASHBOARD STATISTICS
# --------------------------------------------------

def get_dashboard_stats():

    with get_connection() as conn:

        total = conn.execute("""
            SELECT COUNT(*) FROM assignments
        """).fetchone()[0]

        completed = conn.execute("""
            SELECT COUNT(*) FROM assignments
            WHERE status = 'Completed'
        """).fetchone()[0]

        high_risk = conn.execute("""
            SELECT COUNT(*) FROM assignments
            WHERE risk_level = 'High'
              AND status != 'Completed'
        """).fetchone()[0]

        pending = conn.execute("""
            SELECT COUNT(*) FROM assignments
            WHERE status != 'Completed'
        """).fetchone()[0]

        return {
            "total_assignments": total,
            "completed_assignments": completed,
            "high_risk_assignments": high_risk,
            "pending_assignments": pending
        }
