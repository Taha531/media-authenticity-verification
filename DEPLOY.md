# Public hosting: Vercel website + PESU ISFCR server backend

Live since 8 Dec 2026. The backend no longer runs on a laptop, and Tailscale is
no longer part of the request path.

```
 Visitor's browser
   │  1. loads the website                   2. sends files to analyse
   ▼                                          ▼
 Vercel (free)                             https://deepfake-api.pesuctf.online
 https://media-authenticity-verification      │   (wildcard Let's Encrypt cert)
         .vercel.app                          ▼
 the Next.js pages only                    nginx on the ISFCR server (1.6.83.39)
                                              │   routes by hostname
                                              ▼
                                           FastAPI + uvicorn on 127.0.0.1:8077
                                           12 models installed, 11 enabled
```

Both halves are always on. The backend survives reboots on its own (see
[Staying alive](#staying-alive)), so there is nothing to switch on before a demo.

| Piece | Where | Notes |
|---|---|---|
| Website | Vercel, auto-deploys from `main` | root directory `frontend` |
| Backend + models | `isfcr@1.6.83.39:/home/isfcr/mediaauth/` | uvicorn on `127.0.0.1:8077` |
| Public HTTPS | nginx on the same server | `deepfake-api.pesuctf.online` |
| Model registry | `backend/models/registry.json` | `LocalStore`; Supabase is off here |

---

## Everyday operations

| You want to… | Do this |
|---|---|
| Check the backend is up | `curl https://deepfake-api.pesuctf.online/api/models` — expect a JSON list |
| See what it is doing | `ssh isfcr@1.6.83.39 'tail -f ~/mediaauth/backend/logs/analysis.log'` |
| Restart it after a code or `.env` change | `ssh isfcr@1.6.83.39 '~/mediaauth/mediaauth-restart.sh'` — prints `backend up after Ns` |
| Update the website | `git push` to `main`; Vercel redeploys automatically |
| Update the backend code | `scp` the changed files into `~/mediaauth/backend/`, then restart as above |

**Do not restart it by hand with `pkill` + the guard script.** `pkill` sends SIGTERM and
uvicorn shuts down *gracefully*, so the port is still bound for a second or two afterwards.
The guard checks the port, sees `LISTEN`, assumes something is already serving, and does
nothing — leaving the backend down until the next 5-minute cron run. `mediaauth-restart.sh`
waits for the port to actually free up, then calls the guard and polls until it answers.
(If you ever do write a `pkill` pattern for it, keep the brackets in `[u]vicorn`: without
them the pattern matches the SSH command line running it and kills its own shell first.)

---

## Staying alive

There is no systemd unit, because `sudo` on that server needs a password that only
Taha has. Autostart is cron instead:

```
@reboot        /home/isfcr/mediaauth/mediaauth-guard.sh
*/5 * * * *    /home/isfcr/mediaauth/mediaauth-guard.sh
```

`mediaauth-guard.sh` starts uvicorn **only** if nothing is already listening on 8077.
It takes an exclusive `flock` first, so overlapping cron runs cannot race and start a
second copy. Check it with `ssh isfcr@1.6.83.39 crontab -l`.

Worst case for an unplanned death is therefore **5 minutes** of downtime. Two limits worth
knowing:

- The check is "is the port bound", not "does it answer". A uvicorn that is alive but wedged
  will not be replaced. Verified behaviour, accepted for now — fixing it means swapping the
  port check for an HTTP health check.
- uvicorn inherits the guard's lock file descriptor, so while it is alive every later guard
  run exits at the `flock`. That is harmless, because those are exactly the runs that should
  do nothing, and the lock frees automatically when the process dies.

---

## How the public address works

nginx on that server is not writable, but it `include`s routing maps that are. Two
lines are all that expose a service, because `*.pesuctf.online` already has wildcard
DNS pointing at 1.6.83.39 and a valid wildcard certificate:

```nginx
# /home/isfcr/HELPERS-PESU-CTF/nginx/ctf_ports.map
deepfake-api.pesuctf.online 8077;

# /home/isfcr/HELPERS-PESU-CTF/nginx/ctf_schemes.map
deepfake-api.pesuctf.online http;
```

The scheme line is required: the map's default is `https`, but uvicorn serves plain
HTTP behind the proxy. The surrounding vhost already sets `client_max_body_size 1536m`
and `proxy_read_timeout 3600s`, which is what lets large videos upload and long
analyses finish.

**These two files are shared production config** — they route other people's live CTF
services. Back them up before editing. Applying a change needs a password:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Run that **on the server**, not through `ssh isfcr@1.6.83.39` from the server itself:
`1.6.83.39` *is* `mars-PowerEdge`, so SSHing from there loops back to the same box and
asks for a key passphrase nobody has.

---

## Known limits on the college network

Outbound HTTPS from that server is intercepted by a Sophos TLS proxy whose CA is not in
the trust store, so certificate verification fails (`curl` exit 60) for everything outside.
Consequences, all verified:

- **AI explanations (`/api/explain`) do not work** — it answers **502**, as recorded in
  `backend/logs/server.log`. `generativelanguage.googleapis.com` resolves from the server but
  fails certificate verification. Verdicts, scores and all 7 evidence panels still work: those
  are computed locally, as is each model's own `explanation` text.
- **Supabase is off** even though the project is live again. `SUPABASE_URL` and
  `SUPABASE_SERVICE_ROLE_KEY` are commented out in `backend/.env`, so `store.py` falls
  back to `LocalStore`. Nothing user-facing is lost: the frontend never calls Supabase.
  It does mean the server's model registry is independent of any other install, and
  `cloud_sync` no longer backs plugins up — the server's disk is persistent, so that
  backup only mattered for ephemeral hosts like HF Spaces.
- **`pip install` and `docker pull` fail.** Dependencies were installed offline: wheels
  downloaded on Windows with
  `pip download --only-binary=:all: --platform manylinux_2_28_x86_64 --python-version 310`,
  shipped by `scp` into `~/mediaauth/wheels/` (306 MB), then
  `pip install --no-index --find-links=wheels`. Do the same for any new dependency.
- **`fsv-net-b0-…` is disabled** — it needs mediapipe, whose dependency tree would force a
  protobuf/numpy downgrade. The other video model is unaffected and detects faces in 100%
  of sampled frames, which needs `opencv-python-headless` (Ubuntu's own cv2 4.5.4 has no
  `cv2.data`, and face detection then degrades silently to a centre crop).

---

## Vercel

One environment variable connects the two halves:

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_BASE` | `https://deepfake-api.pesuctf.online` (no trailing slash) |

Two things to remember about it:

- It was created as a **Secret**-type variable, so Vercel cannot show you its current
  value and it cannot be converted to Config. An empty value box on the edit screen is
  normal, not a lost value.
- `NEXT_PUBLIC_*` is compiled into the JavaScript at build time. Editing the variable
  changes nothing until you **redeploy**.

A trailing slash breaks it — the client builds URLs as `${API_BASE}/api/models`.

If you rename the Vercel project, update `ALLOWED_ORIGIN_REGEX` in the server's
`backend/.env` and restart the backend. It currently allows
`https://media-authenticity-verification[a-z0-9-]*\.vercel\.app`, which covers production
and preview URLs.

---

## The laptop

Tailscale was retired on 9 Dec 2026: the Funnel config was cleared, the `Tailscale`
service was stopped and set to **Manual**, and the all-users startup shortcut was renamed
to `Tailscale.lnk.disabled`. It no longer runs at boot and no longer costs ~109 MB of RAM.
Tailscale is still installed as a fallback — `deploy/remove-tailscale-autostart.ps1` has
the exact revert steps in its header comment.

The `"MediaAuth Backend"` scheduled task still starts a local backend on port 8000 at
logon. Nothing public calls it; it is only there for local development. Remove it with
`schtasks /Delete /TN "MediaAuth Backend" /F` if you do not want it.

## Local development still works

In `frontend`: `npm run dev` and open http://localhost:3000. With `NEXT_PUBLIC_API_BASE`
unset locally, the browser calls same-origin `/api/*` and `next.config.ts` rewrites it to
`BACKEND_INTERNAL_URL`, defaulting to `http://localhost:8000` — which is what the laptop's
`"MediaAuth Backend"` task still serves. That config also raises the proxy timeout to 20
minutes and the body limit to 500 MB, because the Next.js defaults (30 s, 10 MB) silently
truncate video uploads.

To develop against the real server instead, put
`NEXT_PUBLIC_API_BASE=https://deepfake-api.pesuctf.online` in `frontend/.env.local`.

## Server layout

```
/home/isfcr/mediaauth/
├── backend/              app/, models/ (130 MB, 12 plugins), logs/, .venv/ (666 MB)
├── Deepfake-Detection/   src/ and models/checkpoints for the video model (8.5 MB)
├── wheels/               offline pip cache (306 MB)
├── mediaauth-guard.sh    the keep-alive script cron runs
└── mediaauth-restart.sh  safe manual restart (waits for the port, then polls)
```

Copies of the two scripts and the crontab live in `deploy/server/` in this repo, so they
survive the server. They are copies, not the live files — edit on the server, then re-copy.

The venv is python3.10 built with `--system-site-packages` over Ubuntu's system python.
`backend/.env` points at the sibling checkout with relative paths
(`FSVNET_SRC=../Deepfake-Detection/src`), which `config.py` resolves against `BACKEND_ROOT`,
so the two directories must stay side by side.
