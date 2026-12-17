"""Teacher portal. Every data call passes the user through database.require_teacher()."""

from html import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import config, database, ui
from src.analytics import (
    class_metrics, concern_reasons, evaluate, student_summary, teacher_interventions,
)
from src.predict import validate_inputs
from src.views_common import (
    DEFAULT_INPUTS, about_model_page, contribution_chart, input_sliders,
    recommendations_block,
)

NOCFG = {"displayModeBar": False}
TABLE_COLUMNS = {
    "student_code": "Student ID", "full_name": "Student Name", "subject": "Subject",
    "attendance": "Attendance %", "study_hours": "Study hrs/day", "previous_marks": "Previous marks",
    "assignment_score": "Assignment", "predicted_marks": "Predicted marks",
    "performance": "Performance", "risk": "Risk level",
}


def render(user, page):
    database.require_teacher(user)
    records = database.get_class_records(user)
    roster = database.get_class_roster(user)
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash, icon=":material/check_circle:")

    if page == "Class Overview":
        overview(records, roster)
    elif page == "All Students":
        all_students(records)
    elif page == "Students Needing Help":
        needing_help(records)
    elif page == "Student Profile":
        student_profile(user, records, roster)
    elif page == "Subject Insights":
        subject_insights(records)
    else:
        about_model_page()


def _plot(fig, height=360, legend=True):
    st.plotly_chart(ui.style_fig(fig, height, legend), width="stretch", config=NOCFG)


def _open_profile(code):
    st.session_state["profile_code"] = code
    st.session_state["page"] = "Student Profile"
    st.rerun()


# ------------------------------------------------------------------ overview

def overview(records, roster):
    m = class_metrics(records, len(roster))
    ui.hero("Class Performance Overview",
            "Live early-warning analytics for your class, computed from stored subject records.",
            "Teacher Dashboard",
            chips=[config.CLASS_NAME, f"{m['total_students']} students",
                   f"{m['total_subjects']} subjects", "Includes synthetic demo students"])
    if records.empty:
        ui.empty_state("No predictions recorded yet", "Student records will appear here once predictions are saved.")
        return
    avg = m["avg_predicted"]
    ui.html('<div class="section-sub" style="margin:0 0 .5rem"><b>Student-level</b> metrics count each '
            'student once (risk of their average predicted mark).</div>')
    ui.metric_grid([
        ui.metric_card("Total students", m["total_students"], "Enrolled in this class", "users", "blue"),
        ui.metric_card("Average predicted", f"{avg:.1f}", "Across all subject records", "trend", "violet"),
        ui.metric_card("High-risk students", m["high_risk_students"], "Average below 40", "alert", "rose"),
        ui.metric_card("Moderate-risk students", m["moderate_risk_students"], "Average 40 – 59.9", "gauge", "amber"),
        ui.metric_card("Low-risk students", m["low_risk_students"], "Average 60 and above", "shield", "green"),
        ui.metric_card("Need academic support", m["students_needing_support"],
                       "Unique students with ≥1 High-Risk subject", "heart", "rose"),
    ])
    ui.html('<div class="section-sub" style="margin:0 0 .5rem"><b>Record-level</b> metrics count each '
            'student × subject prediction separately.</div>')
    ui.metric_grid([
        ui.metric_card("Subjects", m["total_subjects"], "Configured for the class", "book", "cyan"),
        ui.metric_card("Subject predictions", m["total_predictions"], "Stored student × subject records", "layers", "blue"),
        ui.metric_card("High-risk subject records", m["high_risk_records"], "Records predicted below 40", "alert", "amber"),
    ])

    c1, c2 = st.columns([1.5, 1], gap="medium")
    with c1:
        fig = px.histogram(records, x="predicted_marks", nbins=20, color="risk",
                           color_discrete_map=ui.RISK_COLORS, category_orders={"risk": config.RISK_ORDER})
        fig.add_vline(x=config.RISK_HIGH_BELOW, line_dash="dot", line_color="#e11d48")
        fig.add_vline(x=config.RISK_LOW_FROM, line_dash="dot", line_color="#10b981")
        fig.update_layout(title="Class performance distribution (all subject records)", bargap=.08)
        fig.update_xaxes(title="Predicted marks", range=[0, 100])
        fig.update_yaxes(title="Records")
        _plot(fig)
    with c2:
        summary = student_summary(records)
        counts = summary["overall_risk"].value_counts().reindex(config.RISK_ORDER, fill_value=0)
        fig = go.Figure(go.Pie(labels=counts.index, values=counts.values, hole=.62, sort=False,
                               marker=dict(colors=[ui.RISK_COLORS[r] for r in counts.index])))
        fig.update_layout(title="Student risk distribution",
                          annotations=[dict(text=f"<b>{len(summary)}</b><br>students", showarrow=False, font_size=15)])
        _plot(fig)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        subj = records.groupby("subject", as_index=False)["predicted_marks"].mean()
        subj = subj.set_index("subject").reindex(config.SUBJECTS).dropna().reset_index()
        fig = go.Figure(go.Bar(x=subj["predicted_marks"], y=subj["subject"], orientation="h",
                               marker=dict(color=subj["predicted_marks"], colorscale=[[0, "#a5b4fc"], [1, ui.VIOLET]]),
                               text=[f"{v:.1f}" for v in subj["predicted_marks"]], textposition="outside",
                               hovertemplate="%{y}: %{x:.1f}<extra></extra>"))
        fig.update_layout(title="Subject-wise average predicted marks")
        fig.update_xaxes(range=[0, 100])
        fig.update_yaxes(autorange="reversed")
        _plot(fig, legend=False)
    with c2:
        risk_by_subject = (records.groupby(["subject", "risk"]).size().reset_index(name="students"))
        fig = px.bar(risk_by_subject, x="subject", y="students", color="risk",
                     color_discrete_map=ui.RISK_COLORS,
                     category_orders={"risk": config.RISK_ORDER, "subject": config.SUBJECTS})
        fig.update_layout(title="Students in each risk band, by subject", barmode="stack")
        fig.update_xaxes(title=None)
        ui.short_subjects(fig)
        _plot(fig)

    c1, c2 = st.columns(2, gap="medium")
    hover = {"full_name": True, "subject": True, "risk": False}
    with c1:
        fig = px.scatter(records, x="attendance", y="predicted_marks", color="risk",
                         color_discrete_map=ui.RISK_COLORS, hover_data=hover, opacity=.8,
                         category_orders={"risk": config.RISK_ORDER})
        fig.update_layout(title="Attendance vs predicted performance")
        fig.update_xaxes(title="Attendance %")
        fig.update_yaxes(title="Predicted marks")
        _plot(fig)
    with c2:
        fig = px.scatter(records, x="study_hours", y="predicted_marks", color="risk",
                         color_discrete_map=ui.RISK_COLORS, hover_data=hover, opacity=.8,
                         category_orders={"risk": config.RISK_ORDER})
        fig.update_layout(title="Study hours vs predicted performance")
        fig.update_xaxes(title="Daily study hours")
        fig.update_yaxes(title="Predicted marks")
        _plot(fig)

    ui.section("Priority watch-list", "Students with the most High-Risk subjects right now.")
    top = summary.sort_values(["high_risk_subjects", "avg_predicted"], ascending=[False, True]).head(6)
    _student_cards(top)


def _student_cards(frame):
    cards = []
    for _, row in frame.iterrows():
        kind = {"High Risk": "high", "Moderate Risk": "moderate"}.get(row["overall_risk"], "low")
        cards.append(
            f'<div class="card alert-card {kind}"><div class="row" style="display:flex;justify-content:space-between;gap:.5rem;flex-wrap:wrap">'
            f'<h4>{escape(row["full_name"])}</h4>{ui.badge(row["overall_risk"])}</div>'
            f'<div class="sub">{escape(row["student_code"])} · avg {row["avg_predicted"]:.1f} · '
            f'{int(row["high_risk_subjects"])} high-risk subject(s)</div>{ui.progress(row["avg_predicted"])}</div>'
        )
    ui.html(f'<div class="grid cols-3">{"".join(cards)}</div>')


# ------------------------------------------------------------------ all students

def all_students(records):
    ui.hero("All Students", "Search and filter every student × subject prediction in the class.",
            "Class records")
    if records.empty:
        ui.empty_state("No records yet", "Records appear once predictions are saved.")
        return
    c1, c2, c3, c4 = st.columns([1.6, 1.2, 1.2, 1.2])
    query = c1.text_input("Search name or Student ID", placeholder="e.g. Ananya or DEMO-004",
                          key="as_query").strip().lower()
    subject = c2.selectbox("Subject", ["All subjects"] + config.SUBJECTS, key="as_subject")
    risks = c3.multiselect("Risk level", config.RISK_ORDER, key="as_risk")
    perfs = c4.multiselect("Performance", config.PERFORMANCE_ORDER, key="as_perf")

    view = records
    if query:
        view = view[view["full_name"].str.lower().str.contains(query, regex=False)
                    | view["student_code"].str.lower().str.contains(query, regex=False)]
    if subject != "All subjects":
        view = view[view["subject"] == subject]
    if risks:
        view = view[view["risk"].isin(risks)]
    if perfs:
        view = view[view["performance"].isin(perfs)]

    st.caption(f"Showing {len(view)} of {len(records)} records · "
               f"{view['student_code'].nunique()} unique students")
    if view.empty:
        ui.empty_state("No results found", "Try a different search term or clear some filters.", "search")
        return
    table = view[list(TABLE_COLUMNS)].rename(columns=TABLE_COLUMNS)
    st.dataframe(table, hide_index=True, width="stretch", height=460, column_config={
        "Predicted marks": st.column_config.ProgressColumn("Predicted marks", min_value=0, max_value=100, format="%.1f"),
        "Attendance %": st.column_config.NumberColumn(format="%.1f"),
    })
    st.download_button("Export filtered records (CSV)", table.to_csv(index=False).encode("utf-8"),
                       "edupredict_class_records.csv", "text/csv", icon=":material/download:")
    ui.section("Inspect a student")
    options = view.drop_duplicates("student_code")[["student_code", "full_name"]]
    labels = [f"{c} · {n}" for c, n in zip(options["student_code"], options["full_name"])]
    pick = st.selectbox("Student", labels, key="as_pick")
    if st.button("Open academic profile", type="primary", icon=":material/person_search:"):
        _open_profile(pick.split(" · ")[0])


# ------------------------------------------------------------------ early warning

def needing_help(records):
    ui.hero("Students Needing Help", "Early-warning list sorted by risk, with reasons for concern and "
            "suggested interventions.", "Early warning system")
    if records.empty:
        ui.empty_state("No records yet", "The early-warning list appears once predictions are saved.")
        return
    c1, c2 = st.columns([1.4, 1])
    levels = c1.multiselect("Show risk levels", config.RISK_ORDER,
                            default=["High Risk", "Moderate Risk"], key="nh_levels")
    subject = c2.selectbox("Subject", ["All subjects"] + config.SUBJECTS, key="nh_subject")
    view = records[records["risk"].isin(levels or config.RISK_ORDER)]
    if subject != "All subjects":
        view = view[view["subject"] == subject]
    rank = {r: i for i, r in enumerate(config.RISK_ORDER)}
    view = view.assign(_r=view["risk"].map(rank)).sort_values(["_r", "predicted_marks"]).drop(columns="_r")

    high = view[view["risk"] == "High Risk"]
    ui.metric_grid([
        ui.metric_card("High-risk records", len(high), "Student × subject pairs below 40", "alert", "rose"),
        ui.metric_card("Unique high-risk students", high["student_code"].nunique(),
                       "Students with ≥1 High-Risk subject in view", "users", "amber"),
        ui.metric_card("Records in view", len(view), "After filters", "layers", "blue"),
    ])
    if view.empty:
        ui.empty_state("No students match", "Nobody falls into the selected risk levels — great news.", "check")
        return

    ui.section("Priority cases", "The most urgent student × subject records.")
    cards = []
    for _, row in view.head(9).iterrows():
        kind = {"High Risk": "high", "Moderate Risk": "moderate"}.get(row["risk"], "low")
        reasons = "".join(f"<li>{escape(r)}</li>" for r in concern_reasons(row))
        actions = "".join(f"<li>{escape(a)}</li>" for a in teacher_interventions(row))
        cards.append(
            f'<div class="card alert-card {kind}"><div style="display:flex;justify-content:space-between;gap:.5rem;flex-wrap:wrap">'
            f'<h4>{escape(row["full_name"])}</h4>{ui.badge(row["risk"])}</div>'
            f'<div class="sub">{escape(row["student_code"])} · {escape(row["subject"])} · '
            f'predicted <b>{row["predicted_marks"]:.1f}</b> · attendance {row["attendance"]:.0f}%</div>'
            f'<div class="lbl">Reasons for concern</div><ul>{reasons}</ul>'
            f'<div class="lbl">Suggested intervention</div><ul>{actions}</ul></div>'
        )
    ui.html(f'<div class="grid cols-3">{"".join(cards)}</div>')

    ui.section("Full early-warning list")
    table = view.assign(
        concerns=view.apply(lambda r: "; ".join(concern_reasons(r)), axis=1),
        intervention=view.apply(lambda r: "; ".join(teacher_interventions(r)), axis=1),
    )[["full_name", "student_code", "subject", "predicted_marks", "risk", "attendance", "concerns", "intervention"]]
    table.columns = ["Student Name", "Student ID", "Subject", "Predicted marks", "Risk level",
                     "Attendance %", "Key reasons for concern", "Suggested teacher intervention"]
    st.dataframe(table, hide_index=True, width="stretch", height=420, column_config={
        "Predicted marks": st.column_config.ProgressColumn("Predicted marks", min_value=0, max_value=100, format="%.1f"),
    })
    st.download_button("Export early-warning list (CSV)", table.to_csv(index=False).encode("utf-8"),
                       "edupredict_early_warning.csv", "text/csv", icon=":material/download:")
    ui.note("Concerns and interventions are transparent rules based on the stored inputs; they are "
            "suggestions to support students, never punitive measures.")


# ------------------------------------------------------------------ profile

def student_profile(user, records, roster):
    ui.hero("Student Academic Profile", "Subject-wise profile, comparison with the class and record updates.",
            "Individual view")
    if roster.empty:
        ui.empty_state("No students yet", "Students appear here after registering or seeding demo data.")
        return
    labels = [f"{c} · {n}" for c, n in zip(roster["student_code"], roster["full_name"])]
    codes = list(roster["student_code"])
    wanted = st.session_state.get("profile_code")
    index = codes.index(wanted) if wanted in codes else 0
    pick = st.selectbox("Select a student", labels, index=index, key=f"prof_pick_{wanted}")
    code = pick.split(" · ")[0]
    st.session_state["profile_code"] = code
    student = roster[roster["student_code"] == code].iloc[0]
    mine = records[records["student_code"] == code]

    avg = mine["predicted_marks"].mean() if not mine.empty else None
    from src.analytics import performance_category, risk_level
    kind = "Registered student" if not student["is_demo"] else "Synthetic demo student"
    ui.metric_grid([
        ui.metric_card("Student", student["full_name"], f"{code} · {kind}", "cap", "blue"),
        ui.metric_card("Subjects assessed", f"{len(mine)} / {len(config.SUBJECTS)}", "Saved predictions", "book", "violet"),
        ui.metric_card("Average predicted", f"{avg:.1f}" if avg is not None else "—",
                       performance_category(avg) + " performance" if avg is not None else "No data", "trend", "green"),
        ui.metric_card("Overall risk", risk_level(avg) if avg is not None else "—",
                       f"{int((mine['risk'] == 'High Risk').sum())} high-risk subject(s)", "alert",
                       "rose" if avg is not None and avg < 40 else "amber" if avg is not None and avg < 60 else "green"),
    ])

    if mine.empty:
        ui.empty_state("No predictions for this student yet",
                       "Use “Record or update an assessment” below to add the first subject record.", "inbox")
    else:
        class_avg = records.groupby("subject")["predicted_marks"].mean()
        fig = go.Figure()
        fig.add_trace(go.Bar(name="This student", x=mine["subject"], y=mine["predicted_marks"],
                             marker_color=[ui.RISK_COLORS[r] for r in mine["risk"]],
                             text=[f"{v:.1f}" for v in mine["predicted_marks"]], textposition="outside"))
        fig.add_trace(go.Scatter(name="Class average", x=mine["subject"],
                                 y=[class_avg.get(s) for s in mine["subject"]], mode="markers+lines",
                                 marker=dict(size=11, color=ui.NAVY, symbol="diamond"),
                                 line=dict(color=ui.NAVY, dash="dot")))
        fig.update_layout(title="Student vs class average (predicted marks)")
        ui.short_subjects(fig)
        fig.update_yaxes(range=[0, 108])
        _plot(fig, 380)

        table = mine[list(TABLE_COLUMNS)[2:]].rename(columns=TABLE_COLUMNS)
        st.dataframe(table, hide_index=True, width="stretch", column_config={
            "Predicted marks": st.column_config.ProgressColumn("Predicted marks", min_value=0, max_value=100, format="%.1f")})

        ui.section("Subject guidance")
        tabs = st.tabs(list(mine["subject"]))
        for tab, (_, row) in zip(tabs, mine.iterrows()):
            with tab:
                c1, c2 = st.columns([1, 1.2], gap="medium")
                with c1:
                    ui.html('<div class="lbl" style="font-weight:700">Suggested teacher intervention</div>')
                    ui.html("".join(f'<div class="tip"><span class="ti">{ui.icon("heart", 18)}</span>'
                                    f'<div><span>{escape(a)}</span></div></div>' for a in teacher_interventions(row)))
                    ui.html('<div class="lbl" style="font-weight:700">Student recommendations</div>')
                    recommendations_block(row)
                with c2:
                    contribution_chart(row)

    with st.expander("Record or update an assessment for this student", icon=":material/edit_note:"):
        subject = st.selectbox("Subject", config.SUBJECTS, key=f"tp_subject_{code}")
        existing = mine[mine["subject"] == subject]
        defaults = ({k: float(existing.iloc[0][k]) for k in DEFAULT_INPUTS}
                    if not existing.empty else DEFAULT_INPUTS)
        with st.form(f"tp_form_{code}_{subject}"):
            values = input_sliders(f"tp_{code}_{subject}", defaults)
            submitted = st.form_submit_button("Predict & save", type="primary", icon=":material/save:")
        if submitted:
            try:
                inputs = validate_inputs(**values)
            except ValueError as error:
                st.error(str(error))
            else:
                result = evaluate(inputs)
                database.teacher_save_record(user, int(student["student_pk"]), subject, inputs, result)
                st.session_state["flash"] = f"Saved {subject} for {student['full_name']}: {result['predicted_marks']:.1f}"
                st.rerun()


# ------------------------------------------------------------------ subject insights

def subject_insights(records):
    ui.hero("Subject Insights", "Compare subjects to find where the class is thriving and where it needs support.",
            "Curriculum analytics")
    if records.empty:
        ui.empty_state("No records yet", "Subject insights appear once predictions are saved.")
        return
    stats = records.groupby("subject").agg(
        avg=("predicted_marks", "mean"), att=("attendance", "mean"),
        high=("risk", lambda s: int((s == "High Risk").sum())), n=("predicted_marks", "size"),
    ).reindex(config.SUBJECTS).dropna().sort_values("avg", ascending=False)

    best, worst = stats.index[0], stats.index[-1]
    ui.metric_grid([
        ui.metric_card("Top-performing subject", best, f"Average {stats.loc[best, 'avg']:.1f}", "trend", "green"),
        ui.metric_card("Most challenging subject", worst, f"Average {stats.loc[worst, 'avg']:.1f}", "alert", "rose"),
        ui.metric_card("Most high-risk students", stats["high"].idxmax(),
                       f"{int(stats['high'].max())} students below 40", "users", "amber"),
    ])

    c1, c2 = st.columns([1.1, 1], gap="medium")
    with c1:
        fig = px.box(records, x="subject", y="predicted_marks", color="subject", points="all",
                     category_orders={"subject": config.SUBJECTS}, hover_data=["full_name"],
                     color_discrete_sequence=ui.SEQ)
        fig.update_layout(title="Spread of predicted marks by subject")
        fig.update_xaxes(title=None)
        ui.short_subjects(fig)
        fig.update_yaxes(title="Predicted marks", range=[0, 100])
        _plot(fig, 400, legend=False)
    with c2:
        ranked = stats.reset_index()
        fig = go.Figure()
        fig.add_trace(go.Bar(name="High-risk students", x=ranked["subject"], y=ranked["high"],
                             marker_color="#e11d48", text=ranked["high"], textposition="outside"))
        fig.update_layout(title="High-risk students per subject")
        fig.update_xaxes(title=None)
        ui.short_subjects(fig)
        _plot(fig, 400, legend=False)

    pivot = records.pivot_table(index="full_name", columns="subject", values="predicted_marks")
    pivot = pivot.reindex(columns=[s for s in config.SUBJECTS if s in pivot.columns])
    pivot = pivot.loc[pivot.mean(axis=1).sort_values().index]
    fig = go.Figure(go.Heatmap(
        z=pivot.values, x=pivot.columns, y=pivot.index, zmin=0, zmax=100,
        colorscale=[[0, "#e11d48"], [0.4, "#fbbf24"], [0.6, "#a5b4fc"], [1, ui.VIOLET]],
        hovertemplate="%{y}<br>%{x}: %{z:.1f}<extra></extra>", colorbar=dict(title="Marks"),
    ))
    fig.update_layout(title="Student × subject heatmap (sorted weakest → strongest)")
    ui.short_subjects(fig)
    _plot(fig, max(420, 18 * len(pivot) + 120), legend=False)

    ui.section("Subject league table")
    table = stats.reset_index().rename(columns={
        "subject": "Subject", "avg": "Avg predicted", "att": "Avg attendance %",
        "high": "High-risk students", "n": "Records"})
    st.dataframe(table.round(1), hide_index=True, width="stretch", column_config={
        "Avg predicted": st.column_config.ProgressColumn("Avg predicted", min_value=0, max_value=100, format="%.1f")})
