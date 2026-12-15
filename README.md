# PPE Safety Detection

Real-time detection of Personal Protective Equipment (PPE) and safety violations on industrial video and images. Two self-trained models (YOLOv8 and YOLO26) served through a FastAPI backend, with a React dashboard for live detection, model comparison and violation history.

<!-- TODO: add a demo GIF or screenshot here, e.g. ![demo](paper_figures/demo.gif) -->

## Features

- **Live video detection**: upload or pick a video, choose a model, and watch annotated detections with live stats.
- **Model comparison**: run the same video or image through two models side by side.
- **Image detection**: single-image inference with a detections table.
- **Violation history**: every run is logged, and violation snapshots are saved (roughly one per 3 seconds of video).
- **Tested API**: pytest suite that runs against a fake YOLO, so no weights are needed in CI.

## Models

| Model | Base | File | mAP@0.5 | Notes |
|---|---|---|---|---|
| v1 | YOLOv8 | `models/version_1_yolov8.pt` | TODO | First trained version |
| v2 (default) | YOLO26 | `models/version_2_yolov26.pt` | TODO | Improved self-trained model |

<!-- TODO: fill in mAP, precision and recall from your validation runs, plus epochs and image size. -->

Training details: <!-- TODO: dataset size, classes, epochs, image size, hardware -->

The dataset is not included in this repository. <!-- TODO: add a link or source for the dataset -->

## Tech Stack

- **Model**: Ultralytics YOLO, OpenCV
- **Backend**: FastAPI, Uvicorn, SQLite
- **Frontend**: React, Vite
- **Testing**: pytest

## Project Structure

```
backend/app/        FastAPI app (routes/, services/)
backend/tests/      pytest suite (uses a fake YOLO, no weights needed)
frontend/           React + Vite dashboard
models/             trained weights (version_1_yolov8.pt, version_2_yolov26.pt)
paper_figures/      figures and results
data/               uploads, violation snapshots, ppe.db (git-ignored)
```

## Getting Started

### Backend

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd backend
uvicorn app.main:app --reload --port 8000
```

Interactive API docs are available at http://localhost:8000/docs.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

> YOLO26 weights need a recent `ultralytics` release. If `version_2_yolov26.pt` fails to load, upgrade it with `pip install -U ultralytics`.

## Configuration

Set these as environment variables.

| Variable | Default | Meaning |
|---|---|---|
| `PPE_DEVICE` | auto (CUDA, then MPS, then CPU) | Inference device |
| `PPE_DEFAULT_MODEL` | `version_2_yolov26.pt` | Model preselected in the UI |
| `PPE_MAX_WIDTH` | `960` | Frames wider than this are downscaled before inference |
| `PPE_MAX_UPLOAD_MB` | `500` | Upload size limit |
| `PPE_MODELS_DIR` / `PPE_DATA_DIR` | `models/` / `data/` | Locations |
| `PPE_CORS_ORIGINS` | `http://localhost:5173,...` | Comma-separated allowed origins |

## What Counts as a Violation

Any detected class whose name starts with `no`, `without` or `missing`, followed by a space, `-` or `_` (for example `NO-Hardhat`, `NO-Safety Vest`). If your model names missing-PPE classes differently, edit `VIOLATION_RE` in `backend/app/services/detector.py`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## Roadmap

- Docker setup and CI pipeline
- Hosted demo
- Alerting on repeated violations

## Author

**Chinmay Samal**, B.Tech CSE (AI), VIT Pune
GitHub: [DevChinmaysamal17](https://github.com/DevChinmaysamal17)