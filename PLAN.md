# Production line project plan – Computer Control (image inspection, SCADA, and OPC UA)

Deadline: **2 days** (started Mon 30 Nov 2026). Source of requirements: `Individual_project_AI_1.docx` and `IndProject_AI.pptx`.

## 1. What you must deliver (and what it is worth)

| # | Part | Points | Required? | Where in this project |
|---|------|-------:|-----------|-----------------------|
| 1 | Project description (inputs, outputs, motion elements, task, construction, + your own point "f") | 20 | yes | `docs/project_description.md` |
| 2.1 | Dataset (>= 1000 objects) | 15 | yes | `data/raw/`, `tools/check_dataset.py` |
| 2.2 | Data preparation | 35 | yes | `ai/data.py` |
| 2.3 | Model configuration | 40 | yes | `ai/model.py` |
| 2.4 | Model training | 30 | yes | `ai/train.py` |
| 2.5 | Model evaluation | 35 | yes | `ai/evaluate.py` |
| 2.6 | Trained model integration | 35 | yes | `ai/predict.py` + `plc/plc_sim.py` |
| 3.1 | SCADA main window | 15 | yes | `scada/app.py` (tab "Main") |
| 3.2 | Statistics window | 20 | yes | tab "Statistics" |
| 3.3 | Process windows (>= 2) | 35 | yes | tabs "Process: conveyor", "Process: AI inspection" |
| 3.4 | PLC simulation window | 20 | yes | tab "PLC simulation" + `plc/plc_sim.py` |
| 3.5 | Additional windows | 20 | optional | tab "Log" (+ your own ideas) |
| 4 | OPC UA with real S7-1500 PLC | 50 | optional | `opc_comm/` |
| 5 | Presentation | 30 | yes | you build it from `docs/presentation_outline.md` |

Required = 330 points, with optional parts = 400. **Do all required parts first; take optional ones only if time remains.**

The idea of the whole system (from the "Open Platform Communications" slides):

```
 Camera image ──► AI (PyTorch) ──► SCADA (Tkinter) ◄──OPC UA client──► PLC S7-1500 (OPC UA server)
```

## 2. Two-day schedule

Each task has a "done when" so you know when to stop. Times are estimates for a focused person.

### DAY 1 – infrastructure + the whole AI pipeline (≈ 9 h)
| Time | Task | Done when |
|------|------|-----------|
| 0:45 | **T1 Setup**: run the setup script, open the folder in VS Code, run `pytest` | `4 passed` in the terminal |
| 1:00 | **T2 Pick project + describe it** (part 1): fill `docs/project_description.md` | all 6 points a–f written |
| 1:00 | **T3 Dataset**: download from Kaggle into `data/raw/<class>/`, run `check_dataset.py` | total >= 1000 images, >= 2 classes |
| 1:30 | **T4 Data preparation**: run `python -m ai.data`, write down which lecture items you used | prints class counts and one batch shape |
| 1:30 | **T5 Model configuration**: read `ai/model.py`; optionally run the LR finder; choose LR, dropout, batch size | you can explain every layer |
| 1:30 | **T6 Training**: `python -m ai.train` (run in background while you work on T2/T9) | `artifacts/best.pt` exists, val loss goes down |
| 1:30 | **T7 Evaluation**: `python -m ai.evaluate`; look at all 5 figures | `metrics.json` + 5 PNG in `artifacts/figures/` |

### DAY 2 – integration, SCADA, presentation (≈ 9 h)
| Time | Task | Done when |
|------|------|-----------|
| 1:00 | **T8 Integration** (2.6): `python -m scada.app` uses the real model | defect parts get rejected in the animation |
| 2:30 | **T9 SCADA**: adapt the 5 screens to *your* project (names, colors, extra signals) | every screen from the slide list works |
| 1:00 | **T10 Statistics window**: add one chart of your own (e.g. defect rate per minute) | chart updates live |
| 2:30 | **T11 Presentation** (30 p) | follows the outline, includes screenshots |
| 1:00 | **T12 Final check**: fresh run from scratch, screenshots, rehearsal | all VS Code run configs work |
| optional | **T13 OPC UA** (50 p): mock server first, real PLC only if you can reach the lab | `python -m opc_comm.client` prints values |

**Cut list if you run late:** drop OPC UA first, then the "Log" window, then the extra chart. Never drop evaluation – it is 35 points.

## 3. How the lecture slides map to code
- *Machine Learning Basics*: data → model → training → loss → optimizer → evaluation → deployment  = the order of `ai/*.py`.
- *Industrial vision 0–p5*: loss/gradients/optimizer (train loop), activation functions, convolutions + filters (`model.py`, `plot_filters`), dropout & learning-rate finder, batch norm, residual blocks.
- *Data Analysis and Interpretation* + *Data visualization*: describe data, clean, analyse, visualise with matplotlib → Statistics window and evaluation plots. Use their 5-part structure in the presentation.
- *Introduction Colab Python*: Python basics. You can also run training in Google Colab if your PC is slow (upload the project, `!pip install -r requirements.txt`, set `config.DATA_DIR`).
- *Open Platform Communications*: OPC architecture → `opc_comm/`.

## 4. Open questions to clear with your teacher (2 minutes, saves points)
1. The slide says "Create a TIA portal project using specific blocks" – is a TIA Portal project required for the *required* part, or only for the optional OPC UA part? (This plan assumes: PLC is simulated in Python; TIA only for optional T13.)
2. Is Tkinter acceptable as SCADA (slides mention PyQt **or** Tkinter → yes)?
3. Should the dataset be only a Kaggle one (allowed by the slides)?
