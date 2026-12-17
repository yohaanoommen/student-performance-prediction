"""Student portal. Every query here is scoped to the logged-in student's own records."""

from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import config, database, ui
from src.analytics import evaluate, performance_category, risk_level
from src.predict import validate_inputs
from src.views_common import (
    DEFAULT_INPUTS, about_model_page, contribution_chart, input_sliders,
    recommendations_block, result_panel,
)


def render(user, page):
    profile = database.get_student_profile(user)
    if profile is None:
        ui.empty_state("Profile not found", "Your account is not linked to a student profile. "
                       "Please contact your teacher.", "lock")
        return
    records = database.get_my_records(user)
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash, icon=":material/check_circle:")

    if page == "Dashboard":
        dashboard(profile, records)
    elif page == "Predict Performance":
        predict_page(user, records)
    elif page == "My Subjects":
        subjects_page(records)
    else:
        about_model_page()


def _go(page):
    st.session_state["page"] = page
    st.rerun()


def dashboard(profile, records):
    first = profile["full_name"].split()[0]
    ui.hero(f"Welcome back, {first}", "Your personal academic performance overview across all subjects.",
            "Student Dashboard", chips=[f"ID · {profile['student_code']}", config.CLASS_NAME])
    n = len(records)
    avg = records["predicted_marks"].mean() if n else None
    high = int((records["risk"] == "High Risk").sum()) if n else 0
    ui.metric_grid([
        ui.metric_card("Student ID", profile["student_code"], "Your roll number", "cap", "blue"),
        ui.metric_card("Subjects", len(config.SUBJECTS), "Offered this semester", "book", "violet"),
        ui.metric_card("Predictions saved", f"{n} / {len(config.SUBJECTS)}", "Subjects assessed", "check", "cyan"),
        ui.metric_card("Average predicted", f"{avg:.1f}" if avg is not None else "—",
                       performance_category(avg) + " performance" if avg is not None else "No data yet", "trend", "green"),
        ui.metric_card("High-risk subjects", high, "Below 40 predicted marks", "alert", "rose" if high else "green"),
    ])

    if not n:
        ui.empty_state("No predictions yet",
                       "Enter your attendance, study hours, previous marks and assignment score for a "
                       "subject to get your first prediction and personalised guidance.", "spark")
        c = st.columns([1, 1, 1])[1]
        if c.button("Start my first prediction", type="primary", icon=":material/arrow_forward:", width="stretch"):
            _go("Predict Performance")
        return

    overall_risk = risk_level(avg)
    weakest = records.loc[records["predicted_marks"].idxmin()]
    strongest = records.loc[records["predicted_marks"].idxmax()]
    ui.section("Academic summary")
    ui.html(
        f'<div class="card"><div style="display:flex;gap:.6rem;align-items:center;flex-wrap:wrap">'
        f'<b>Overall standing:</b>{ui.badge(overall_risk)}'
        f'<span class="badge neutral">{escape(performance_category(avg))} performance</span></div>'
        f'<p style="margin:.6rem 0 0;color:#3c456e">Your strongest subject is <b>{escape(strongest["subject"])}</b> '
        f'({strongest["predicted_marks"]:.1f}). Focus extra time on <b>{escape(weakest["subject"])}</b> '
        f'({weakest["predicted_marks"]:.1f}). {n} of {len(config.SUBJECTS)} subjects assessed.</p></div>'
    )

    left, right = st.columns([1.6, 1], gap="medium")
    with left:
        fig = go.Figure(go.Bar(
            x=records["subject"], y=records["predicted_marks"],
            marker_color=[ui.RISK_COLORS[r] for r in records["risk"]],
            text=[f"{v:.1f}" for v in records["predicted_marks"]], textposition="outside",
            hovertemplate="%{x}<br>Predicted: %{y:.1f}<extra></extra>",
        ))
        fig.add_hline(y=config.RISK_HIGH_BELOW, line_dash="dot", line_color="#e11d48",
                      annotation_text="High-risk line (40)", annotation_position="top left")
        fig.add_hline(y=config.RISK_LOW_FROM, line_dash="dot", line_color="#10b981",
                      annotation_text="Low-risk line (60)", annotation_position="top left")
        fig.update_layout(title="Predicted marks by subject")
        ui.short_subjects(fig)
        fig.update_yaxes(range=[0, 105], title="Predicted marks")
        st.plotly_chart(ui.style_fig(fig, 360, legend=False), width="stretch", config={"displayModeBar": False})
    with right:
        counts = records["risk"].value_counts().reindex(config.RISK_ORDER, fill_value=0)
        fig = go.Figure(go.Pie(labels=counts.index, values=counts.values, hole=.62,
                               marker=dict(colors=[ui.RISK_COLORS[r] for r in counts.index]),
                               sort=False, textinfo="value"))
        fig.update_layout(title="Risk across my subjects",
                          annotations=[dict(text=f"<b>{n}</b><br>subjects", showarrow=False, font_size=15)])
        st.plotly_chart(ui.style_fig(fig, 360), width="stretch", config={"displayModeBar": False})

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Previous exam", x=records["subject"], y=records["previous_marks"], marker_color="#c4b5fd"))
    fig.add_trace(go.Bar(name="Assignment", x=records["subject"], y=records["assignment_score"], marker_color="#93c5fd"))
    fig.add_trace(go.Bar(name="Predicted final", x=records["subject"], y=records["predicted_marks"], marker_color=ui.VIOLET))
    fig.update_layout(title="Performance comparison across subjects", barmode="group")
    ui.short_subjects(fig)
    fig.update_yaxes(range=[0, 105])
    st.plotly_chart(ui.style_fig(fig, 360), width="stretch", config={"displayModeBar": False})

    ui.section("Subject scorecards")
    subject_cards(records)


def subject_cards(records):
    saved = {row["subject"]: row for _, row in records.iterrows()}
    cards = []
    for subject in config.SUBJECTS:
        row = saved.get(subject)
        if row is None:
            cards.append(f'<div class="card subject-card"><h4>{escape(subject)}</h4>'
                         f'<div class="meta">Not assessed yet</div>{ui.progress(0)}'
                         f'<span class="badge neutral">Awaiting data</span></div>')
        else:
            cards.append(
                f'<div class="card subject-card"><h4>{escape(subject)}</h4>'
                f'<div class="row"><span class="mk">{row["predicted_marks"]:.1f}</span>{ui.badge(row["risk"])}</div>'
                f'{ui.progress(row["predicted_marks"])}'
                f'<div class="meta">Attendance {row["attendance"]:.0f}% · {row["study_hours"]:.1f} h/day · '
                f'{escape(row["performance"])} performance</div></div>'
            )
    ui.html(f'<div class="grid">{"".join(cards)}</div>')


def predict_page(user, records):
    ui.hero("Predict My Performance", "Choose a subject, enter your current indicators and get an instant "
            "prediction with personalised guidance.", "Subject-wise prediction")
    saved = {row["subject"]: row for _, row in records.iterrows()}
    current = st.session_state.get("student_subject", config.SUBJECTS[0])
    choice = st.pills("Subject", config.SUBJECTS, default=current, key="subject_pills",
                      selection_mode="single")
    subject = choice or current
    st.session_state["student_subject"] = subject

    record = saved.get(subject)
    defaults = {k: float(record[k]) for k in DEFAULT_INPUTS} if record is not None else DEFAULT_INPUTS
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        with st.form(f"predict_{subject}"):
            st.markdown(f"**{subject}** — academic indicators")
            values = input_sliders(f"s_{subject}", defaults)
            submitted = st.form_submit_button("Predict Performance", type="primary",
                                              icon=":material/auto_awesome:", width="stretch")
        if submitted:
            try:
                inputs = validate_inputs(**values)
            except ValueError as error:
                st.error(str(error))
            else:
                with st.spinner("Running the prediction model…"):
                    result = evaluate(inputs)
                    database.save_my_record(user, subject, inputs, result)
                st.session_state["flash"] = (f"{subject}: {result['predicted_marks']:.1f} marks "
                                             f"({result['risk']}) saved.")
                st.rerun()
        ui.note("The same demonstration model (trained on synthetic data) is used for every subject. "
                "It has not been validated as a subject-specific predictor.")
    with right:
        if record is None:
            ui.empty_state(f"No prediction for {subject} yet",
                           "Adjust the sliders and press Predict Performance. Your result is saved, "
                           "so you can switch subjects without losing it.", "target")
        else:
            result_panel(record)
            ui.section("Recommendations")
            recommendations_block(record)
    if record is not None:
        contribution_chart(record)


def subjects_page(records):
    ui.hero("My Subjects", "A complete record of your saved subject-wise predictions.", "Subject summary")
    if records.empty:
        ui.empty_state("Nothing saved yet", "Your subject summary will appear after your first prediction.")
        if st.button("Go to Predict Performance", type="primary"):
            _go("Predict Performance")
        return
    subject_cards(records)
    table = records.rename(columns={
        "subject": "Subject", "attendance": "Attendance %", "study_hours": "Study hrs/day",
        "previous_marks": "Previous marks", "assignment_score": "Assignment",
        "predicted_marks": "Predicted marks", "performance": "Performance", "risk": "Risk level",
        "updated_at": "Last updated",
    })
    st.dataframe(
        table, hide_index=True, width="stretch",
        column_config={"Predicted marks": st.column_config.ProgressColumn(
            "Predicted marks", min_value=0, max_value=100, format="%.1f")},
    )
    st.download_button("Download my summary (CSV)", table.to_csv(index=False).encode("utf-8"),
                       "my_predictions.csv", "text/csv", icon=":material/download:")
