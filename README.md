# PPE Monitor

YOLOv8 PPE detection with a FastAPI backend and React (Vite) frontend.

```
backend/app/        FastAPI app (routes/, services/)
backend/tests/      pytest suite (uses a fake YOLO, no weights needed)
frontend/           React + Vite
models/             put best.pt, ppe_yolov8.pt here
data/               uploads, violation snapshots, ppe.db (git-ignored)
```

## Run

```bash
# terminal 1: backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cd backend && uvicorn app.main:app --reload --port 8000
# docs at http://localhost:8000/docs

# terminal 2: frontend
cd frontend && npm install && npm run dev
# open http://localhost:5173
```

## Pages
- **Live video**: upload or pick a video, choose a model, watch annotated detections with live stats.
- **Compare models**: the same video through two models side by side, plus same-image comparison.
- **Image**: single image detection with a detections table.
- **History**: every run is logged; violation snapshots are saved (one per ~3 s of video).

## Config (env vars)
| Var | Default | Meaning |
|---|---|---|
| `PPE_DEVICE` | auto (cuda, then mps, then cpu) | inference device |
| `PPE_DEFAULT_MODEL` | `ppe_yolov8.pt` | model preselected in the UI |
| `PPE_MAX_WIDTH` | `960` | frames wider than this are downscaled before inference |
| `PPE_MAX_UPLOAD_MB` | `500` | upload size limit |
| `PPE_MODELS_DIR` / `PPE_DATA_DIR` | `models/` / `data/` | locations |
| `PPE_CORS_ORIGINS` | `http://localhost:5173,...` | comma-separated |

## What counts as a violation
Any class whose name starts with `no`, `without` or `missing` followed by a space, `-` or `_`
(e.g. `NO-Hardhat`, `NO-Safety Vest`). If your model names missing-PPE classes differently, edit
`VIOLATION_RE` in `backend/app/services/detector.py`.

## Tests
```bash
pip install -r requirements-dev.txt
cd backend && pytest
```
