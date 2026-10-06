# Media Authenticity Verification — App Design

**Date:** 2026-10-06
**Author:** Taha (capstone), with Claude
**Base repo:** `Deepfake-Detection/` (Surya Satvik's FSV-Net/DFE) — reused, not modified.

---

## 1. Goal

A polished, presentable web app over the existing deepfake-detection ML. Two
surfaces:

1. **Main page** — a user uploads one media file, the app runs the right ML
   model(s) in the background, and presents **decision → certainty score →
   explanation**, with a PDF download. Branded header (PESU logo left,
   PESU-ISFCR logo right) and a PESU-ISFCR copyright footer.
2. **Admin panel** — add/manage ML models dynamically. The app supports image,
   video, and audio; each media type is handled by its own model. The end user
   never chooses a model — the app routes by file type automatically.

### Explicit non-goals

- Not a public multi-tenant deployment. Target is a **trusted, local/admin demo**
  (one presenter, one machine). Security decisions are scoped to that.
- No rewrite of the ML. The FSV-Net inference code is wrapped, not re-authored.
- No fabricated verdicts. If no model exists for a type, or a model fails, the
  app says so plainly (inheriting the base repo's no-fabrication ethos).

---

## 2. Stack

- **Frontend:** Next.js (App Router, TypeScript).
- **Backend:** Python, **FastAPI** (uvicorn).
- **ML:** existing `Deepfake-Detection/src/fsvnet` package, reused by the
  shipped video plugin.

Frontend and backend run as two local processes during the demo and talk over
HTTP (`localhost`).

---

## 3. The model contract (dynamic models)

A model is **not** a bare weights file — weights are meaningless without the
architecture code and the exact pre/post-processing. So a "model" here is a
**plugin package**: a zip the admin uploads.

### Package layout

```
my-model.zip
├── manifest.json
├── handler.py
└── weights.pt          # any filename; declared in manifest
```

### manifest.json

```json
{
  "name": "FSV-Net C3 — face-swap video",
  "version": "1.0",
  "media_type": "video", // "image" | "video" | "audio"  — routing key
  "accepts": [".mp4", ".mov", ".avi", ".mkv", ".webm"],
  "entrypoint": "handler.py:predict",
  "weights": "weights.pt"
}
```

### handler.py — fixed signature, fixed return shape

```python
def predict(file_path: str, weights_path: str) -> dict:
    """Load architecture, preprocess the file, run inference, postprocess."""
    return {
        "decision": "FAKE",        # "FAKE" | "REAL" | "UNCERTAIN"
        "score": 0.87,             # certainty, 0..1
        "explanation": "…",        # plain text, shown to user + in PDF
        "details": {}              # optional: per-branch scores, evidence, etc.
    }
```

`handler.py` may import the project's `fsvnet` package (shared) or bundle its
own code. It owns everything model-specific. This is what makes the system
genuinely dynamic: a brand-new audio model needs **zero backend changes** — its
handler brings its own logic.

### Authoring a plugin after training

Ship `backend/plugin_template/` with a documented `handler.py` stub and a
`manifest.json`. Workflow after training: copy weights in, fill the
preprocessing/inference in the stub, zip the folder, upload in the admin panel.

---

## 4. Backend design

```
backend/
├── main.py              FastAPI app + routes
├── registry.py          discover plugins, read/write registry.json
├── run_plugin.py        subprocess entry: load a plugin handler, predict, print JSON
├── media.py             media-type detection from extension/MIME
├── models/
│   ├── plugins/<id>/     installed plugins (unzipped)
│   └── registry.json     { enabled: {id: bool}, default: {media_type: id} }
└── plugin_template/      author scaffold
```

### Registry

`registry.json` is the whole registry — no database. `registry.py` scans
`models/plugins/*/manifest.json` for what is installed, and `registry.json`
records which are enabled and which is the **default per media type** (the one
auto-used for routing). `ponytail:` a JSON file is the registry; add a DB only
if model count ever makes scanning slow.

### Running a plugin — subprocess isolation

Each prediction runs as `python run_plugin.py <plugin_dir> <input_file>`, which
imports the handler, calls `predict`, and prints the result dict as JSON on
stdout. The backend captures stdout/stderr and the exit code.

Why a subprocess, not an in-process import:

- One bad/crashing plugin cannot take down the API server.
- Avoids module-name collisions between plugins' `handler.py` files.
- Leaves room for per-plugin Python environments later.

`ponytail:` subprocess runs **arbitrary uploaded Python** — acceptable only for
a trusted local/admin demo. Before any public deployment this must be sandboxed
(container / restricted subprocess). Documented, not solved here.

### Routes

| Method   | Path               | Behavior                                                                                                                                                            |
| -------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `POST`   | `/api/analyze`     | multipart file → detect media type → look up default plugin for that type → `run_plugin` → return result JSON. Errors return a typed message, never a fake verdict. |
| `GET`    | `/api/models`      | list installed plugins with `{id, name, media_type, enabled, is_default}`                                                                                           |
| `POST`   | `/api/models`      | multipart zip → validate manifest → unzip into `models/plugins/<id>/` → register                                                                                    |
| `PATCH`  | `/api/models/{id}` | `{enabled?}`, `{make_default?}` (sets this plugin as default for its media type)                                                                                    |
| `DELETE` | `/api/models/{id}` | remove plugin dir + registry entries                                                                                                                                |

### `/api/analyze` responses

- Success:
  ```json
  {
    "media_type": "video",
    "model": "FSV-Net C3 — face-swap video",
    "decision": "FAKE",
    "score": 0.87,
    "explanation": "…",
    "details": {}
  }
  ```
- No model for type: HTTP 422 `{ "error": "no_model", "media_type": "audio",
"message": "No audio model is installed." }`
- Plugin failure: HTTP 500 `{ "error": "model_failed", "message": "…",
"stderr_tail": "…" }` (surfaced, not hidden behind a guessed verdict)
- Unsupported extension: HTTP 415 `{ "error": "unsupported_type", … }`

### Media-type detection

By file extension, mapped to one of `image | video | audio`. Unknown → `unsupported_type`.
A content/MIME sniff is deliberately not used: the extension is only a routing
key, and the selected handler validates and decodes the real bytes (a mislabelled
file fails there, honestly, rather than being guessed at twice).

---

## 5. Frontend design

```
frontend/app/
├── page.tsx             main page
├── admin/page.tsx       admin panel (password-gated)
├── components/
│   ├── Header.tsx        PESU logo (left) · title · PESU-ISFCR logo (right)
│   ├── Footer.tsx        "© PESU-ISFCR. All rights reserved."
│   ├── UploadZone.tsx    drag/drop + file picker
│   ├── ResultCard.tsx    decision · score · explanation · Download PDF
│   └── ModelTable.tsx    admin list/toggle/default/delete + upload form
└── lib/api.ts           fetch wrappers for the backend
```

### Main page layout (top → bottom)

1. **Header** — PESU logo left, centered title **"Media Authenticity
   Verification"**, PESU-ISFCR logo right.
2. Subtitle: **"Please upload your file here."**
3. **UploadZone** — accepts image/video/audio; shows the picked filename.
4. On submit → `POST /api/analyze`, spinner ("Running analysis…").
5. **ResultCard**:
   - **Decision** — large, color-coded (FAKE red / REAL green / UNCERTAIN amber).
   - **Certainty score** — percentage + a bar.
   - **Explanation** — the model's plain-text explanation.
   - **Download PDF** button.
6. **Footer** copyright.

### PDF

Generated **client-side** from the rendered report (print-optimized CSS via
`window.print()`, or `jsPDF`/`html2canvas` for a file download). No backend PDF
dependency. The PDF carries header logos, decision, score, explanation, filename,
and timestamp.

### Admin panel (`/admin`)

- Password gate: a single shared password compared against a backend env var
  (`ADMIN_PASSWORD`). `ponytail:` a gate, not real auth — adequate for the demo,
  not for public use.
- **ModelTable**: one row per installed plugin — name, media type, enabled
  toggle, "default for {type}" marker/button, delete.
- **Upload form**: pick a `.zip`, `POST /api/models`, show validation result.

---

## 6. Shipped plugins at launch

- **Video (working):** a plugin wrapping FSV-Net, reusing
  `Deepfake-Detection/src/fsvnet`. Weights present in
  `Deepfake-Detection/models/checkpoints/`. This proves the contract end-to-end
  and is the reliable demo path.
- **Image (verify):** a plugin wrapping `Deepfake-Detection/image_stage`.
  Conditional on its weights being present and loadable — to be verified during
  implementation; if the weights are missing it falls back to framework-ready.
- **Audio (pending input):** full audio path built; **Taha provides the trained
  audio model** (weights + preprocessing description). Until then the audio slot
  is empty and the app honestly reports "no audio model installed."

---

## 7. Error handling & honesty

Inherited principle from the base repo: never show a verdict the system cannot
back. Concretely:

- no model for a media type → explicit "no model" message;
- plugin crash → "model failed" with detail, no guessed verdict;
- low-confidence scores → surfaced as `UNCERTAIN`, decided by the handler.

---

## 8. Testing

- **Backend (pytest):**
  - `registry.py`: install a fixture plugin zip, parse manifest, list, set
    default, delete.
  - routing: a fake plugin per type; assert `/api/analyze` routes by extension
    to the right default and returns its JSON.
  - no-model path: `/api/analyze` for a type with no default → 422 `no_model`.
  - `run_plugin.py`: run the shipped video plugin against a clip in
    `Deepfake-Detection/demo_clips/` and assert the result shape.
- **Shipped video plugin:** a self-check `predict()` on a demo clip returning a
  well-formed dict.

`ponytail:` one runnable check per non-trivial piece; no heavy fixtures.

---

## 9. Assets & inputs still needed from Taha

- `pesu.png` and `pesu-isfcr.png` logo files (placeholders used until provided).
- The trained **audio model** (weights + how it preprocesses audio) to wire the
  audio handler.

---

## 10. Open/deferred (scoped out for the demo)

- Public-grade security for plugin execution (sandboxing).
- Real admin authentication.
- Multi-model-per-type ensembling (routing uses a single default per type).

---

## Revision 2 (2026-10-06) — Supabase store, full CRUD, no upload persistence

Supersedes §4 (registry) and parts of §5 where they conflict.

- **Model metadata lives in Supabase** (Postgres table `models`). **Plugin files
  (handler + weights) stay on the backend's local disk**, referenced by the row's
  `plugin_dir`. A Storage-bucket upgrade (zips in Supabase Storage + local cache)
  is noted for multi-machine deployment but is out of scope for the single-machine
  demo.
- **User-uploaded media is never persisted** — no DB row, no retained file. It is
  processed in an immediately-deleted temp file (images fully in memory), removed
  in the same request regardless of success/failure. Nothing about the content is
  logged.
- Metadata access goes through a **`Store`** abstraction so tests never touch the
  network: `LocalStore` (a local `registry.json`; used by all unit tests and as
  the offline default) and `SupabaseStore` (runtime; uses the Supabase
  service-role key). The frontend never calls Supabase directly — only the
  backend, which holds the key.
- **Full CRUD on models** from the admin panel: **create** (admin types a name +
  picks a zip), **read** (list), **update** (replace the zip on the same model,
  and rename), enable/disable, set default per media type, **delete**.
- **Security:** the service-role key is backend-only env; the `models` table has
  RLS enabled with no public policies (the service key bypasses RLS).
- The shipped FSV-Net model is installed through the **same** plugin path as any
  other — it is not special-cased.

### `models` table (Postgres)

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
