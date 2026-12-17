"""Classification thresholds, rule-based recommendations and class analytics.

Recommendations and teacher interventions are transparent rules written by hand; they
are NOT produced by the machine-learning model.
"""

import pandas as pd

from src import config
from src.predict import predict_marks


def performance_category(marks):
    if marks < config.PERFORMANCE_LOW_BELOW:
        return "Low"
    if marks < config.PERFORMANCE_HIGH_FROM:
        return "Average"
    return "High"


def risk_level(marks):
    if marks < config.RISK_HIGH_BELOW:
        return "High Risk"
    if marks < config.RISK_LOW_FROM:
        return "Moderate Risk"
    return "Low Risk"


def evaluate(inputs):
    """Run the model on validated inputs and classify the result."""
    marks = round(predict_marks(**inputs), 1)
    return {
        "predicted_marks": marks,
        "performance": performance_category(marks),
        "risk": risk_level(marks),
    }


def student_recommendations(inputs, predicted_marks):
    """Supportive, specific, rule-based suggestions for a student."""
    tips = []
    if inputs["attendance"] < 75:
        tips.append(("Attendance", "Improve attendance and attend missed classes — aim for at least 75%."))
    if inputs["study_hours"] < 2:
        tips.append(("Study routine", "Build a consistent daily study schedule of at least 2 focused hours."))
    if inputs["previous_marks"] < 50:
        tips.append(("Foundations", "Revise foundational concepts and practise past exam questions."))
    if inputs["assignment_score"] < 60:
        tips.append(("Assignments", "Prioritise assignment completion and review your teacher's feedback."))
    if predicted_marks < config.RISK_HIGH_BELOW:
        tips.append(("Support", "Arrange additional academic support and weekly progress reviews with your teacher."))
    elif predicted_marks < config.RISK_LOW_FROM:
        tips.append(("Momentum", "You are close to the Low Risk band — small, steady gains in weak areas will move you up."))
    if not tips:
        tips.append(("Keep going", "Great work — maintain your routine and consider helping peers or attempting advanced problems."))
    return tips


def concern_reasons(row):
    reasons = []
    if row["attendance"] < 75:
        reasons.append(f"Low attendance ({row['attendance']:.0f}%)")
    if row["study_hours"] < 2:
        reasons.append(f"Limited study time ({row['study_hours']:.1f} h/day)")
    if row["previous_marks"] < 50:
        reasons.append(f"Weak previous marks ({row['previous_marks']:.0f})")
    if row["assignment_score"] < 60:
        reasons.append(f"Low assignment score ({row['assignment_score']:.0f})")
    if not reasons and row["predicted_marks"] < config.RISK_LOW_FROM:
        reasons.append("Combined indicators slightly below target")
    return reasons or ["No major concerns"]


def teacher_interventions(row):
    actions = []
    if row["risk"] == "High Risk":
        actions.append("Schedule an individual mentoring session")
    if row["attendance"] < 75:
        actions.append("Monitor attendance weekly")
    if row["previous_marks"] < 50:
        actions.append("Recommend targeted revision material")
    if row["assignment_score"] < 60:
        actions.append("Provide assignment support")
    if row["study_hours"] < 2:
        actions.append("Help plan a structured study timetable")
    if row["risk"] == "High Risk":
        actions.append("Arrange additional tutorial / remedial classes")
    if not actions:
        actions.append("Continue regular progress check-ins" if row["risk"] == "Moderate Risk"
                       else "Encourage and offer enrichment work")
    return actions


# ------------------------------------------------------------------ class-level

def student_summary(records):
    """One row per student: average predicted marks and overall risk.

    A student's overall risk is the risk band of their AVERAGE predicted mark.
    'needs_support' is True when ANY subject is High Risk.
    """
    if records.empty:
        return pd.DataFrame(columns=[
            "student_code", "full_name", "subjects", "avg_predicted", "overall_risk",
            "overall_performance", "high_risk_subjects", "needs_support",
        ])
    grouped = records.groupby(["student_code", "full_name"], as_index=False).agg(
        subjects=("subject", "count"),
        avg_predicted=("predicted_marks", "mean"),
        avg_attendance=("attendance", "mean"),
        high_risk_subjects=("risk", lambda s: int((s == "High Risk").sum())),
    )
    grouped["avg_predicted"] = grouped["avg_predicted"].round(1)
    grouped["overall_risk"] = grouped["avg_predicted"].apply(risk_level)
    grouped["overall_performance"] = grouped["avg_predicted"].apply(performance_category)
    grouped["needs_support"] = grouped["high_risk_subjects"] > 0
    return grouped


def class_metrics(records, total_students):
    summary = student_summary(records)
    risk_counts = summary["overall_risk"].value_counts() if not summary.empty else {}
    return {
        "total_students": int(total_students),
        "total_subjects": len(config.SUBJECTS),
        "avg_predicted": float(records["predicted_marks"].mean()) if not records.empty else None,
        "high_risk_students": int(risk_counts.get("High Risk", 0)),
        "moderate_risk_students": int(risk_counts.get("Moderate Risk", 0)),
        "low_risk_students": int(risk_counts.get("Low Risk", 0)),
        "total_predictions": int(len(records)),
        "high_risk_records": int((records["risk"] == "High Risk").sum()) if not records.empty else 0,
        "students_needing_support": int(summary["needs_support"].sum()) if not summary.empty else 0,
    }
