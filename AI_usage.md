# AI usage in this project

Project: **AI vehicle sorting line – CNN classifier + PLC simulation + SCADA** (class *Computer Control*)
Period: 1 Nov 2026 – 2 Dec 2026

## AI tool and version

| Tool | Model version (API id) | Used for | When |
|---|---|---|---|
| Claude (Anthropic), Claude app in agent mode with access to the project folder | **Claude Sonnet 5.5** (`claude-sonnet-5-5`) | Project plan, all base code (AI, PLC, SCADA, OPC UA, tests, setup scripts), dataset import, model training and evaluation, project description, presentation | 1 Nov – 10 Nov 2026 |
| Same | **Claude Opus 5.5** (`claude-opus-5-5`) | Dataset manager tab (add/delete/edit images, new vehicle types), Model training tab (fine-tuning), button design, this file | 1 Dec 2026 |


## How much was done by AI

### Code and documents (counted in lines)

| Part | Files | Lines | Written by AI |
|---|---|---:|---:|
| AI: data, model, training, evaluation, prediction | `ai/*.py`, `config.py` | 479 | 30 % |
| PLC simulation | `plc/plc_sim.py` | 131 | 30 % |
| SCADA (8 tabs, styles, dataset manager, training tab) | `scada/*.py` | 996 | 50 % |
| OPC UA client + mock server | `opc_comm/*.py` | 68 | 60 % |
| Tools (dataset import/check/edit, dummy data) | `tools/*.py` | 342 | 80 % |
| Tests | `tests/*.py` | 135 | 30 % |
| Setup and VS Code config | `setup_*.ps1/.sh`, `requirements.txt`, `vscode_config/` | 64 | 80 % |
| Documentation | `PLAN.md`, `CODE_GUIDE.md`, `README*.md`, `docs/*.md` | 206 | 100 % |
| **Total** | | **2 421** | **53.75 %** |

Presentation `docs/vehicle_sorting_presentation.pptx` (16 slides): made by AI; the student adds their name and presents it.

### Whole project (estimate)

| Task | AI | Student |
|---|---:|---:|
| Choosing the topic and the dataset (Vehicle types, Kaggle) | – | 100 % |
| Downloading the dataset (needs a Kaggle account) | – | 100 % |
| Plan and task split | 100 % | – |
| Writing the code and comments | 55 % | 45 % |
| Training and evaluating the model (81.9 % accuracy, ROC AUC 0.974) | 30 % | 70 % |
| Installing on the PC, running the tests and the SCADA, reporting errors | 10 % | 90 % |
| Feature requests and checking the result | – | 100 % |
| **Overall (estimate)** | **≈ 28 %** | **≈ 72 %** |
