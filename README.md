# EduPredict AI

**Predict Performance. Identify Risk. Empower Success.**

An AI-based Student Performance Prediction & Early Warning System for **one class, one teacher,
many students and five subjects**, built with Python, Streamlit, SQLite, Pandas and Plotly.

> Local academic demonstration. The model was trained on synthetic data; predictions are
> indicative and must not be used for real academic decisions.

## Features

**Two login categories** — Student Login and Teacher Login, enforced in the backend
(`authenticate_user(..., expected_role=...)`): teacher credentials fail on Student Login and vice versa.

**Student portal**
- Self-registration (full name, Student ID / roll number, username, password + confirmation).
- Dashboard: welcome, Student ID, subjects assessed, average predicted marks, high-risk subjects,
  academic summary, subject bar chart, risk donut, comparison chart, subject scorecards.
- Subject-wise prediction for Mathematics, Python Programming, Data Structures, DBMS and Computer
  Networks. Each subject's latest prediction is saved; switching subjects never loses data.
- Explainable result: predicted marks, performance category, risk level, "what moved this
  prediction" chart, and rule-based recommendations.
- New students see an empty state — no fabricated predictions.

**Teacher portal** (pre-populated with 36 synthetic demo students × 5 subjects)
- **Class Overview** — student-level metrics (total, average, High/Moderate/Low-risk students,
  students needing support) kept separate from record-level metrics (subject predictions,
  high-risk subject records); distribution, subject averages, risk-by-subject, attendance and
  study-hours scatter plots, priority watch-list.
- **All Students** — search by name/ID, filter by subject, risk and performance, CSV export,
  open any student's profile.
- **Students Needing Help** — early-warning list sorted High → Moderate → Low, with reasons for
  concern and suggested teacher interventions.
- **Student Profile** — student vs class average, per-subject guidance, and a form for the
  teacher to record/update an assessment.
- **Subject Insights** — top-performing / most challenging subject, box plots, high-risk counts,
  student × subject heatmap, league table.
- **About the Model** — MAE / RMSE / R² recomputed live on the held-out test split,
  feature weights, actual-vs-predicted chart and limitations.

### Definitions used everywhere

| Measure | Rule |
|---|---|
| Performance | Low < 40 · Average 40–69.9 · High ≥ 70 |
| Risk level | High Risk < 40 · Moderate Risk 40–59.9 · Low Risk ≥ 60 |
| Student's overall risk | Risk band of the student's **average** predicted mark |
| Student needing support | A **unique student** with at least one High-Risk subject |
| High-risk subject record | One student × subject prediction below 40 |

## Setup (Windows PowerShell)

```powershell
git clone https://github.com/yohaanoommen/student-performance-prediction.git
cd student-performance-prediction
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Create the private teacher account (one time)

The teacher account is never hardcoded and there is no public teacher sign-up.

```powershell
$env:EDUPREDICT_TEACHER_USERNAME = Read-Host "Teacher username"
$sec = Read-Host "Teacher password (12+ characters)" -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
try {
  $env:EDUPREDICT_TEACHER_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
  python setup_teacher_account.py
} finally {
  Remove-Item Env:\EDUPREDICT_TEACHER_USERNAME, Env:\EDUPREDICT_TEACHER_PASSWORD -ErrorAction SilentlyContinue
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
}
```

Re-running the script never resets an existing teacher password and never overwrites any account.
Only one teacher account can exist.

### Run

```powershell
streamlit run app.py
```

On first start the app creates/migrates `data/users.db` (backing it up to `data/backups/` before
any schema change) and seeds the demo students automatically.

Demo data commands:

```powershell
python seed_demo_data.py           # add demo students if missing
python seed_demo_data.py --reset   # rebuild ONLY the DEMO-xxx students (backup taken first)
```

## Project structure

```text
student-performance-prediction/
├── app.py                    # Streamlit entry: login, registration, navigation
├── setup_teacher_account.py  # private one-time teacher provisioning
├── seed_demo_data.py         # synthetic demo class
├── src/
│   ├── config.py             # subjects, thresholds, paths (edit subjects here)
│   ├── auth.py               # PBKDF2 hashing, role-checked login, signed sessions
│   ├── database.py           # schema, migration, role-checked data access
│   ├── predict.py            # robust loading + inference of the saved model
│   ├── analytics.py          # categories, risk, recommendations, interventions, metrics
│   ├── demo_data.py          # deterministic synthetic students
│   ├── safe_imports.py       # retries DLL loads blocked by Windows Smart App Control
│   ├── ui.py                 # design system: CSS, components, icons, Plotly theme
│   ├── views_student.py      # student portal
│   ├── views_teacher.py      # teacher portal
│   ├── views_common.py       # shared widgets + About the Model
│   └── train_model.py        # original pure-Python training script (not run by the app)
├── models/student_model.pkl  # existing trained model (unchanged)
├── data/student_data.csv     # synthetic training dataset (unchanged)
└── .streamlit/config.toml    # theme
```

## The model

`PurePythonGradientDescentLinearRegression` — inputs are standardised with training means and
spreads, combined with learned weights (batch gradient descent, 3,000 iterations, learning
rate 0.03), and the result is clamped to 0–100. Reported test metrics on the synthetic data:
MAE ≈ 7.30, RMSE ≈ 8.51, R² ≈ 0.714 (the About page recomputes them live).

Scikit-learn is deliberately not used: Windows Application Control blocks its compiled DLLs on the
development machine. The same model is applied to every subject and has **not** been validated as a
subject-specific predictor. Recommendations and teacher interventions are transparent hand-written
rules, not ML output.

## Security notes (local demo)

- Salted PBKDF2-HMAC-SHA256 (600k iterations), constant-time comparison, parameterised SQL.
- Session identity is an HMAC-signed user ID; the role is reloaded from SQLite on every run.
- Teacher-only and student-only data functions check the role before querying.
- All user-provided text is HTML-escaped before rendering.
- `data/*.db`, backups and the session key are git-ignored.
- Not production-ready: no MFA, rate limiting, account recovery or deployment hardening.
