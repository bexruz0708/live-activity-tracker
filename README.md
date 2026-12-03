# Live Activity Tracker

A web service that recognises what a person is doing (sitting, standing, walking, stairs up, stairs down) from their phone's motion sensor, built for the ML final project (Project 7).

Live link: _TODO: add after deployment_

## Result

_TODO (weeks 11–12): one small table, best model vs. baselines (dummy, smart baseline, kNN, decision tree, Gaussian NB), reported for both a random split and a split by person. Then one line with the live metric._

## Architecture

```
 phone (browser, HTTPS)
   │  /record: 2 s sensor windows + chosen label        /live: 2 s window, model answers
   ▼                                                           ▲
 FastAPI app (app.py + backend/) ──► SQLite (windows, users, tokens, user_split, predictions)
                                          │                    │
                                          ▼                    │
                  export_data.py ──► exports/*.csv ──► Colab notebook (explore, compare)
                                          │
                                          ▼
                    train.py ──► models/model_vN.joblib + model_vN.json (+ experiment log, error analysis)
                                          │
                              app loads the live version (models/current.json)
```

Done: data collection (`/record`), accounts, per-user history, three languages (uz / ru / en), input checks,
feature extraction, person-level split, baselines + course models, `train.py`, model registry,
live recognition (`/live`) with prediction log and user corrections, tests.
Still to do: monitoring page, promotion gate for new versions, deployment with a persistent database.

## ML pipeline (the part to explain at the exam)

1. **Raw windows** are stored, so features can be recomputed any time (`ml/features.py`: 31 features, orientation-invariant: the phone can be held any way).
2. **Split by person** (`ml/split.py`): each person is `train` or `test`, decided once from a hash of the user id and stored in `user_split`. Test people are never used for choosing a model.
3. **Cross-validation by person** (`ml/evaluation.py`, GroupKFold) on train people only compares: dummy, smart threshold baseline, kNN (k=5, 15), decision tree (depth 4, 8), Gaussian NB (`ml/modeling.py`). Main metric: macro F1.
4. **One Pipeline** = `WindowFeatures` → scaler → classifier, so the server runs exactly the code used in training (no training-serving skew). `train.py` checks this.
5. **`python train.py --release`** evaluates on the held-out test people once and writes the result into `models/model_vN.json`. The model is not refitted on test people.
6. Every comparison is a row in `docs/experiment_log.csv` (never delete rows); the 20 worst mistakes go to `docs/error_analysis_vN.csv`.
7. A new version does **not** go live by itself: edit `models/current.json` (or set `MODEL_VERSION`) deliberately. Rolling back = pointing it to the old version.

Typical loop: record data on several phones → `python export_data.py` → Colab notebook (`notebooks/01_explore_compare.ipynb`) → `python train.py` → look at the numbers → `python train.py --release` once → restart `python app.py`.

Try the code without real data (FAKE data, for checking the code only, never for the report):

```bash
python -m tests.synthetic --db fake.db
python train.py --db fake.db --models-dir fake_models --no-log
```

## Data

- Source: sensor data recorded by the pair and volunteers through this app's own `/record` page (the same page and sensor source the live model will use, so there is no training-serving skew).
- One row = one 2-second window of raw `[time_ms, x, y, z]` readings (acceleration including gravity), plus the activity label, a random internal user ID, a session ID, the measured sampling rate and the phone's user-agent. Raw windows are stored, so features can be recomputed later without recording again.
- What users are told is logged: username, hashed password, sensor values, chosen activity, phone type. No name, phone number, email or location. The notice is shown on the login and record pages.
- Model data uses the random `user_id` (`u_XXXXXXXXXX`), never the username.
- Number of rows, cleaning and date range: _TODO after data collection_.

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python app.py                     # http://127.0.0.1:8000  (/record, /live, /history)
```

Phones only give motion-sensor data to HTTPS pages, so to try it from a phone expose the local server with a tunnel, for example:

```bash
cloudflared tunnel --url http://localhost:8000
```

Optional settings go in a `.env` file (copy `.env.example`; it is never committed).

Tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Project structure

| Path | What it does |
|---|---|
| `app.py` | Entry point: creates the app and connects the parts. Run with `python app.py`. |
| `backend/config.py` | Settings and limits in one place. |
| `backend/database.py` | SQLite tables and every SQL query. |
| `backend/security.py` | Password hashing and tokens (no database, no web code). |
| `backend/validation.py` | Input checks for sensor windows (no web code). |
| `backend/schemas.py` | Shape of incoming JSON. |
| `backend/deps.py` | "Who sent this request?" (token to user). |
| `backend/routes/` | `pages.py` (HTML), `auth.py` (register/login/logout), `activity.py` (windows, stats, history), `predict.py` (model info, predict, corrections). |
| `backend/model_service.py`, `backend/devices.py` | Loads the live model and predicts; finds the phone model. |
| `ml/` | `features.py`, `split.py`, `modeling.py`, `evaluation.py`, `registry.py`, `data.py`. |
| `train.py`, `export_data.py` | Retrain the model; export CSV for Colab. |
| `static/` | Frontend: `*.html` pages, `css/style.css`, `js/` (translations, shared helpers, `sensor.js` shared by record and live, one script per page). |
| `tests/` | Automated tests. |
| `models/`, `notebooks/`, `docs/` | Saved models, Colab notebooks, experiment log and report templates. |

## How to deploy

_TODO: where the service runs, environment variables, how to release a new model version, how to roll back, what happens on restart. Start command on a typical host: `uvicorn app:app --host 0.0.0.0 --port $PORT`._

## What we learned

_TODO: the biggest error source, the change that helped most, the main limitation._

## Team

_TODO: names and who did what._
