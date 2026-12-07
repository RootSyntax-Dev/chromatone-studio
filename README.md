# Chromatone Studio — Personal Color & Style Analysis

An AI-powered **12-Season Personal Color & Style Analysis** web application built with **FastAPI**, **Gemini Vision AI**, **HTML5**, **CSS3**, and **Vanilla JavaScript**. Upload a natural-light selfie—or capture one live using your webcam—to receive a tailored editorial color dossier with luxury fabric swatch cards and one-click high-DPI PNG export.

> **Live Demo:** https://chromatone-studio.onrender.com/

---

## Key Features

- **12-Season Vision AI Analysis**
  - Inspects exposed skin undertone (neck, jawline, and forehead pixels while ignoring clothing/background cast), natural hair and eye depth, luminance contrast, and facial geometry.
  - Dynamically classifies into the full **12-season system** (*Spring, Summer, Autumn, Winter* sub-seasons) using `google-genai` (`temperature: 0.2`) with automatic `503`/`429` retry & model fallback (`gemini-3.5-flash-lite` -> `gemini-3.5-flash` -> `gemini-2.5-pro`).
  - Built-in **Face & Clarity Gatekeeper** rejects non-face photos, obstructed faces, and overly dark/blurry images with helpful HTTP `400` guidance instead of guessing results.
  - **Color Name-to-Hex Sanity Validation** ensures every swatch hex code accurately reflects its color name.

- **Live Webcam Capture & Drag-and-Drop Framing**
  - Upload a portrait via drag-and-drop or switch to **Take Live Selfie (Camera)** using `getUserMedia` with an oval face-alignment overlay.
  - Shared instant preview with zoom slider, drag-to-center panning, and clean state reset.

- **Luxury Color Swatches & Editorial Dossier**
  - Clean, unedited portrait header paired with **Your Features**, **What This Means?**, and **12 Signature Shades**.
  - **Best Colors to Wear** (*Dark & Rich Shades*, *Light & Soft Shades*, *Versatile Neutrals*) and **Colors to Avoid**, each rendered as a woven linen/cotton CSS fabric card with 1-click **Copy HEX** and a tailored 1-line styling/clash note.

- **Light & Dark Mode Toggle**
  - Instant circular Sun/Moon theme switcher in the navbar persisted in `localStorage`, preserving 100% true color accuracy on all swatches and user portraits.

- **High-Res Infographic PNG Export**
  - One-click **Download My Infographic Card (PNG)** powered by `html2canvas` at `2x` high-DPI resolution, matching your active Light (`#FFFFFF`) or Dark (`#131A2A`) theme for sharing on Instagram or WhatsApp.

---

## Tech Stack

- **Backend**: Python 3.10+, FastAPI, Uvicorn / Gunicorn, Pydantic v2, Google GenAI SDK (`google-genai`), Pillow, python-dotenv
- **Frontend**: Semantic HTML5, CSS3 Custom Properties (`[data-theme="light"]` / `[data-theme="dark"]`), Vanilla ES Modules, HTML5 Canvas, `html2canvas`

---

## Project Structure

```text
personal-color-style-analysis/
├── backend/
│   ├── __init__.py
│   ├── main.py                      # FastAPI entrypoint & 0.0.0.0:$PORT runner
│   ├── config.py                    # Env config, paths, and upload limits
│   ├── schemas.py                   # Strict Pydantic models, gatekeeper & hex resolver
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── pages.py                 # Serves templates/index.html
│   │   └── analysis.py              # /api/health, /api/palettes, /api/analyze
│   └── services/
│       ├── __init__.py
│       └── color_analyzer.py        # Gemini Vision AI client with retry & fallback
├── static/
│   ├── assets/
│   ├── css/
│   │   └── styles.css               # Light/Dark themes & luxury swatch card styles
│   └── js/
│       ├── app.js                   # Upload, webcam capture, theme toggle & PNG export
│       └── components/
│           ├── fabricSwatchCard.js  # Woven texture swatch card + Copy HEX
│           └── reportCard.js        # #report-card editorial dossier renderer
├── templates/
│   └── index.html
├── .env.example
├── .gitignore
├── render.yaml
├── requirements.txt
└── README.md
```

---

## Local Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/<your-username>/personal-color-style-analysis.git
   cd personal-color-style-analysis
   ```

2. **Create and activate a virtual environment**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   Copy `.env.example` to `.env` and add your Gemini API key:
   ```env
   APP_ENV=development
   HOST=0.0.0.0
   PORT=8000
   GEMINI_API_KEY=your_actual_gemini_api_key
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```

5. **Run the server**
   ```bash
   uvicorn backend.main:app --reload
   ```
   Open `http://127.0.0.1:8000` in your browser (Swagger API docs at `http://127.0.0.1:8000/docs`).

---

## Production Deployment on Render

This repository includes a [`render.yaml`](render.yaml) Blueprint, or you can configure a **Web Service** manually in the Render dashboard:

- **Environment**: `Python 3`
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` *(or `gunicorn backend.main:app -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:$PORT`)*
- **Health Check Path**: `/api/health`
- **Environment Variables**:
  - `GEMINI_API_KEY`: Your Google AI Studio Gemini API key
  - `GEMINI_MODEL`: `gemini-3.5-flash-lite` (optional override)

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the main web interface |
| `GET` | `/api/health` | Health check (`{"status": "ok"}`) |
| `POST` | `/api/analyze` | Accepts `file` (JPEG/PNG/WebP selfie), validates face/clarity, and returns the 12-season JSON dossier |

---

<p align="center">Developed with ❤️ by <strong>RootSyntax-Dev</strong></p>
