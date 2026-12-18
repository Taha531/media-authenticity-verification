# Media Authenticity Verification

A local web app for analyzing images, videos, and audio for signs of manipulation. It routes uploads through installable model plugins; the shipped video plugin wraps FSV-Net from the vendored `Deepfake-Detection/` repository.

## Prerequisites

- Python 3.11 or 3.12
- Node.js 18 or newer
- The `Deepfake-Detection/` repository present at the project root, including model checkpoints

## Backend

Create a virtual environment and install the backend requirements:

```powershell
cd backend
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

Install the FSV-Net runtime dependencies:

```powershell
.venv/Scripts/python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python.exe -m pip install "numpy<2.2" scipy "opencv-python>=4.8,<5" timm Pillow pandas
```

Keep `opencv-python` below 5: OpenCV 5 removed `CascadeClassifier`, so face detection silently falls back to a centre crop and verdicts stop being meaningful. A `face_ratio: 0.0` in result `details` is a symptom. Install `pandas` even though the app does not use it directly: `fsvnet/dataset_frames.py` imports it at module level, and the video handler imports `normalise` from that module.

Optional, for better face detection:

```powershell
.venv/Scripts/python.exe -m pip install mediapipe
```

The handler prefers MediaPipe and falls back to the OpenCV Haar cascade; MediaPipe is not required.

Copy `backend/.env.example` to `backend/.env`, set `ADMIN_PASSWORD`, and optionally set `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`. Blank Supabase settings use a local JSON registry.

Install the shipped video model and start the API:

```powershell
.venv/Scripts/python.exe scripts/install_builtin.py
.venv/Scripts/python.exe -m uvicorn app.main:app --port 8000
```

## Frontend

```powershell
cd frontend
npm install
```

Create `frontend/.env.local` with:

```dotenv
NEXT_PUBLIC_API_BASE=http://localhost:8000
```

This file is gitignored, so a fresh clone does not include it. Then start the frontend:

```powershell
npm run dev
```

Open <http://localhost:3000>; the admin panel is at <http://localhost:3000/admin>.

The backend CORS allowlist in `backend/app/main.py` permits only `http://localhost:3000`. Serving the frontend on another port requires widening that allowlist.

Place the branded logos at `frontend/public/pesu.png` and `frontend/public/pesu-isfcr.png`.

## Supabase

To use Supabase instead of the local JSON registry, run this SQL in the Supabase SQL editor to create the `models` table and its per-media-type default index, then configure the backend service-role credentials in `.env`:

```sql
create table models (
  id text primary key,
  name text not null,
  media_type text not null check (media_type in ('image','video','audio')),
  accepts jsonb not null,
  version text,
  entrypoint text not null,
  weights_file text not null,
  plugin_dir text not null,
  enabled boolean not null default true,
  is_default boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index ux_default_per_type on models(media_type) where is_default;
alter table models enable row level security;
```

The frontend does not call Supabase directly; the backend keeps the service-role key.

## Adding Models

See [docs/MODEL_PACKAGING_GUIDE.md](docs/MODEL_PACKAGING_GUIDE.md) for the plugin package format and instructions for adding models.

## Licence, copyright and attribution

Copyright (c) 2026 Taha Hussain. The platform — backend, frontend, plugin
architecture, runner, registry, explainability panels and reporting — is released
under the [MIT Licence](LICENSE).

**This application wraps detection models it does not own.** They are not
redistributed here and are not covered by the licence above:

- **FSV-Net / DFE** — the video face-swap detector. Copyright (c) 2026
  [Surya Satvik](https://github.com/SuryaSatvik/Deepfake-Detection), MIT Licence.
  The architecture and the CFX explanation layer are his work. Contributions by
  Taha Hussain to FSV-Net itself are limited to confidence calibration, selective
  prediction and a video robustness fine-tuning script.
- **AASIST** — the audio anti-spoofing model, used under its authors' terms.

Built as capstone research at the Centre for Information Security, Forensics and
Cyber Resilience (C-ISFCR), PES University, Bengaluru.

The related image-forensics research pipeline is at
[frequency-domain-image-forensics](https://github.com/Taha531/frequency-domain-image-forensics).
