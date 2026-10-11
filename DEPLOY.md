# Public hosting: Vercel website + laptop backend

```
 Visitor's browser
   │  1. loads the website                    2. sends files to analyse
   ▼                                           ▼
 Vercel (free)                              Tailscale Funnel (free, permanent https address)
 https://media-authenticity-verification…     https://<laptop>.<tailnet>.ts.net
 the Next.js pages only                        │
                                               ▼
                                            Your laptop: FastAPI backend on 127.0.0.1:8000
                                            (models run here; model list + files backed up in Supabase)
```

- The **website** is always online (Vercel).
- **Analyses** work whenever the laptop is on, logged in, and connected to the internet.
  When it is off, the site still loads but shows "Analysis server unreachable".

---

## One-time setup

### 1. Backend auto-start (done)
A Windows scheduled task **"MediaAuth Backend"** starts the backend every time you log in.
It runs with no window (`pythonw` + `deploy/run_backend.py`) and restarts itself within 3 s if it
ever stops. Output goes to `backend/logs/server.log`, analysis steps to `backend/logs/analysis.log`.
To recreate it: `powershell -ExecutionPolicy Bypass -File deploy\install-autostart.ps1`

### 2. Tailscale Funnel (the permanent public address)
1. Open the **Tailscale** app (system tray) → **Log in** (Google/GitHub/Microsoft account).
2. In a terminal: `tailscale funnel --bg 8000`
   - The first time, it prints a link: open it and click to enable **HTTPS** and **Funnel** for your account, then run the command again.
   - It prints your address, like `https://taha-laptop.tail1234.ts.net`. That is the **API address**.
3. Check it from your phone (mobile data): `https://<your address>/api/models` should show the model list.

`--bg` makes the funnel permanent: Tailscale starts with Windows and restores it after every reboot.

### 3. Vercel (the website)
1. https://vercel.com → sign in with GitHub → **Add New → Project** → import
   `Taha531/media-authenticity-verification` (allow access to the private repo).
2. **Root Directory:** `frontend`  (framework is detected as Next.js).
3. **Environment Variables:** `NEXT_PUBLIC_API_BASE` = your Tailscale address from step 2, no trailing slash.
4. **Deploy.** The site lives at `https://media-authenticity-verification.vercel.app` (or similar).
   The backend already accepts calls from any `media-authenticity-verification…vercel.app` address.

If you ever rename the Vercel project, update `ALLOWED_ORIGIN_REGEX` in `backend/.env` and restart the backend.

---

## Every day

| You want to… | Do this |
|---|---|
| **Turn the laptop off** | Just shut down. The website stays up; analyses pause. |
| **Bring it back** | Turn on and **log in to Windows**. Within about 30 s the backend and the tunnel are back on their own. Nothing else to run. |
| Check it is up | Open `https://<your tailscale address>/api/models`, or upload a file on the website. |
| See what it is doing | `backend/logs/analysis.log` (every analysis step with timings) |
| Restart the backend (after code or `.env` changes) | `schtasks /End /TN "MediaAuth Backend"` then `schtasks /Run /TN "MediaAuth Backend"` |
| Update the website | `git push` to `main`; Vercel redeploys automatically |

Keep in mind:
- **Sleep = offline.** For a demo, set Windows power settings to "never sleep when plugged in".
- **Lid closed** usually means sleep too, unless you change "When I close the lid" to "Do nothing".
- Anyone with the website link can run analyses (and uses your Gemini quota). The admin page needs `ADMIN_PASSWORD`.

## Local use still works
`frontend`: `npm run build` then `npm run start`, open http://localhost:3000 (it proxies `/api` to the laptop backend).
