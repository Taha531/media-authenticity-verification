# Copilot brief 5 of 12: Frontend foundation — design system, logos, header, footer, page transitions

You are implementing one task of a larger plan in this repository (branch `feat/media-auth-app`). Do exactly this task, nothing from other tasks. Follow every step in order, run every command shown, and do not skip the tests. If a step's expected output does not match, stop and report what you saw instead of improvising.

Full context, if needed: `docs/specs/2026-10-11-ui-redesign-and-evidence-panels-design.md` and `docs/superpowers/plans/2026-10-11-ui-redesign-and-evidence-panels.md`.

## Global Constraints

- **Honesty rule:** never show a fabricated verdict, number or explanation. Missing evidence is shown as missing (omitted panel + note), never filled with placeholder values.
- Grad-CAM must always be captioned as "which regions drove the spatial branch's score", never "where the fake is".
- The models page states plainly that the proposed C3 scores lower ROC-AUC than the B0 baseline.
- **Next.js 16 is newer than your training data.** Before writing frontend code, read the relevant guide in `frontend/node_modules/next/dist/docs/` (see `frontend/AGENTS.md`). Use the App Router only.
- Tailwind CSS **v4** (CSS-first config in `app/globals.css`, no `tailwind.config.js`).
- The only new npm dependency allowed is `motion@13.5.1` (exact). No chart library, no UI kit, no icon package (inline SVG only).
- The only new Python dependencies allowed: none (numpy, Pillow, torch, opencv already installed).
- Colours: navy `#0E1F58` / `#112444`, orange `#EA7F26`, teal `#2D80A6`, REAL `#2B7A78`, FAKE `#E21F25`, UNCERTAIN `#D97706`.
- Fonts: Nunito Sans (text), JetBrains Mono (numbers), via `next/font/google`.
- Every animation honours `prefers-reduced-motion`.
- Layout works at 360px phone width with a 16px side gutter and no horizontal page scroll.
- `localStorage` access is always wrapped in try/catch.
- Python files are read/written with `encoding="utf-8"`.
- Run backend tests with: `cd backend && .venv/Scripts/python.exe -m pytest -q` (all must pass; 25 passed / 1 skipped before this plan).
- Run frontend checks with: `cd frontend && npm run lint && npm run build` (both must pass).
- Commit at the end of every task on branch `feat/media-auth-app`. Every commit message ends with a blank line and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.


---

### Task 5: Frontend foundation — design system, logos, header, footer, page transitions

**Files:**
- Create: `frontend/public/brand/pesu-university.png`, `frontend/public/brand/pesu-isfcr.png`, `frontend/public/brand/hex-mesh.png`
- Create: `frontend/lib/content.ts`, `frontend/app/providers.tsx`, `frontend/app/template.tsx`
- Create: `frontend/components/site/Header.tsx`, `Footer.tsx`, `ThemeToggle.tsx`, `PageHeader.tsx`, `Reveal.tsx`
- Create (temporary stubs, replaced by later tasks): `frontend/app/analyze/page.tsx`, `frontend/app/models/page.tsx`, `frontend/app/how-it-works/page.tsx`, `frontend/app/about/page.tsx`
- Modify: `frontend/app/globals.css` (rewrite), `frontend/app/layout.tsx` (rewrite), `frontend/app/page.tsx`, `frontend/app/admin/page.tsx` (wrap in container only), `frontend/package.json` (via npm)
- Delete: `frontend/components/Header.tsx`, `frontend/components/Footer.tsx`

**Interfaces:**
- Produces CSS utility classes used by every later task: `container-page`, `card`, `btn-primary`, `btn-secondary`, `btn-ghost`, `chip`, `num` (monospace tabular numbers), `focus-ring`.
- Produces Tailwind colours: `navy-950/900/800/700`, `brand-orange`, `brand-orange-dark`, `brand-teal`, `verdict-real`, `verdict-fake`, `verdict-uncertain`, and theme-aware `surface`, `surface-muted`, `ink`, `ink-muted`, `line` (these flip in dark mode). Dark mode = `dark` class on `<html>`, variant `dark:`.
- Produces `lib/content.ts` exports: `NAV: {href: string; label: string}[]`, `BRAND`, `SITE`, `CREDITS`.
- Produces components: `<PageHeader eyebrow? title subtitle? />` (navy page-title band), `<Reveal delay?>` (fade-up on scroll into view).

- [ ] **Step 1: Fetch and prepare the logos**

Run from the repo root (PowerShell):

```powershell
New-Item -ItemType Directory -Force frontend/public/brand | Out-Null
$base = "https://static.wixstatic.com/media"
Invoke-WebRequest "$base/40ece4_95ac95b00af4455ea83af2b218622907~mv2.png" -OutFile frontend/public/brand/pesu-university.png
Invoke-WebRequest "$base/cbade5_fc3bd42c72d044e18091ea0778c94001~mv2.png" -OutFile frontend/public/brand/pesu-isfcr.png
Invoke-WebRequest "$base/cbade5_ca5363da380c42f6bb5f0881a82f4623~mv2.png" -OutFile frontend/public/brand/hex-mesh.png
backend/.venv/Scripts/python.exe -c "from PIL import Image; d='frontend/public/brand/'; im=Image.open(d+'pesu-isfcr.png').convert('RGBA'); im.crop(im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox()).save(d+'pesu-isfcr.png', optimize=True); im=Image.open(d+'pesu-university.png').convert('RGBA'); im.resize((800, round(800*im.height/im.width)), Image.LANCZOS).save(d+'pesu-university.png', optimize=True); im=Image.open(d+'hex-mesh.png').convert('RGBA'); im.resize((1600, round(1600*im.height/im.width)), Image.LANCZOS).save(d+'hex-mesh.png', optimize=True); [print(f, Image.open(d+f).size) for f in ('pesu-university.png','pesu-isfcr.png','hex-mesh.png')]"
```

Expected output: `pesu-university.png (800, 364)`, `pesu-isfcr.png (290, 442)`, `hex-mesh.png (1600, 854)`. These are the official logos published on isfcr.pes.edu (transparent PNGs).

- [ ] **Step 2: Add the animation library**

Run: `cd frontend && npm install motion@13.5.1 --save-exact`
Expected: `package.json` dependencies gain `"motion": "13.5.1"`. Import it as `import { motion } from "motion/react";`.

- [ ] **Step 3: Rewrite `frontend/app/globals.css`**

```css
@import "tailwindcss";

@custom-variant dark (&:where(.dark, .dark *));

@theme {
  --color-navy-950: #0a1640;
  --color-navy-900: #0e1f58;
  --color-navy-800: #112444;
  --color-navy-700: #1b3270;
  --color-brand-orange: #ea7f26;
  --color-brand-orange-dark: #c9651a;
  --color-brand-teal: #2d80a6;
  --color-verdict-real: #2b7a78;
  --color-verdict-fake: #e21f25;
  --color-verdict-uncertain: #d97706;

  --animate-scan: scan 6s linear infinite;
  --animate-float: float 7s ease-in-out infinite;
  --animate-pulse-ring: pulse-ring 2.4s ease-out infinite;

  @keyframes scan {
    0% { transform: translateY(-120%); }
    100% { transform: translateY(900%); }
  }
  @keyframes float {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
  }
  @keyframes pulse-ring {
    0% { transform: scale(0.9); opacity: 0.7; }
    100% { transform: scale(1.35); opacity: 0; }
  }
}

:root {
  --surface: #ffffff;
  --surface-muted: #f4f6fb;
  --ink: #0f172a;
  --ink-muted: #51607a;
  --line: #e3e8f1;
}
.dark {
  --surface: #0f1a33;
  --surface-muted: #0a1226;
  --ink: #e6ebf5;
  --ink-muted: #9aa8c3;
  --line: #22314f;
}

@theme inline {
  --color-surface: var(--surface);
  --color-surface-muted: var(--surface-muted);
  --color-ink: var(--ink);
  --color-ink-muted: var(--ink-muted);
  --color-line: var(--line);
  --font-sans: var(--font-nunito), ui-sans-serif, system-ui, sans-serif;
  --font-mono: var(--font-jetbrains), ui-monospace, monospace;
}

html { scroll-behavior: smooth; }
body {
  background: var(--surface-muted);
  color: var(--ink);
  -webkit-font-smoothing: antialiased;
}

@layer components {
  .container-page {
    width: 100%;
    max-width: 72rem;
    margin-inline: auto;
    padding-inline: 1rem;
  }
  @media (min-width: 640px) {
    .container-page { padding-inline: 1.5rem; }
  }
  .card {
    background: var(--surface);
    border: 1px solid var(--line);
    border-radius: 1rem;
    box-shadow: 0 1px 2px rgb(15 31 88 / 0.04), 0 8px 24px -12px rgb(15 31 88 / 0.12);
  }
  .btn-primary, .btn-secondary, .btn-ghost {
    display: inline-flex; align-items: center; justify-content: center; gap: 0.5rem;
    border-radius: 0.75rem; padding: 0.625rem 1.125rem;
    font-weight: 700; font-size: 0.875rem;
    transition: background-color .2s, color .2s, box-shadow .2s, transform .2s;
  }
  .btn-primary { background: var(--color-brand-orange); color: #fff; }
  .btn-primary:hover { background: var(--color-brand-orange-dark); transform: translateY(-1px); }
  .btn-secondary { background: var(--color-navy-900); color: #fff; }
  .btn-secondary:hover { background: var(--color-navy-700); transform: translateY(-1px); }
  .btn-ghost { border: 1px solid var(--line); color: var(--ink); background: transparent; }
  .btn-ghost:hover { background: var(--surface-muted); }
  .btn-primary:disabled, .btn-secondary:disabled, .btn-ghost:disabled {
    opacity: .5; cursor: not-allowed; transform: none;
  }
  .chip {
    display: inline-flex; align-items: center; gap: .375rem;
    border-radius: 999px; padding: .2rem .65rem;
    font-size: .75rem; font-weight: 700; letter-spacing: .02em;
  }
  .num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
  .focus-ring:focus-visible { outline: 2px solid var(--color-brand-orange); outline-offset: 2px; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.001ms !important;
    scroll-behavior: auto !important;
  }
}
```

- [ ] **Step 4: Create `frontend/lib/content.ts`**

```ts
export const NAV = [
  { href: "/", label: "Home" },
  { href: "/analyze", label: "Analyze" },
  { href: "/models", label: "Models" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/about", label: "About" },
];

export const BRAND = {
  pes: { src: "/brand/pesu-university.png", alt: "PES University", width: 800, height: 364 },
  isfcr: { src: "/brand/pesu-isfcr.png", alt: "PESU C-ISFCR", width: 290, height: 442 },
  mesh: "/brand/hex-mesh.png",
};

export const SITE = {
  name: "Media Authenticity Verification",
  org: "PESU Center for Information Security, Forensics and Cyber Resilience (C-ISFCR)",
  address: "11th Floor, BE Block, PES University, 100 Feet Ring Road, Banashankari, Bengaluru 560085",
};

export const CREDITS = [
  { role: "Video model: FSV-Net/DFE", name: "Surya Satvik" },
  { role: "Image model: FreqNet MLP", name: "Taha" },
  { role: "Audio model: AASIST v4", name: "Sneha" },
  { role: "Web application", name: "Taha" },
];
```

- [ ] **Step 5: Create `frontend/app/providers.tsx`**

```tsx
"use client";
import { MotionConfig } from "motion/react";

export default function Providers({ children }: { children: React.ReactNode }) {
  // "user": every motion animation is skipped when the OS asks for reduced motion
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
```

- [ ] **Step 6: Create `frontend/components/site/ThemeToggle.tsx`**

```tsx
"use client";
import { useSyncExternalStore } from "react";

function subscribe(cb: () => void) {
  const obs = new MutationObserver(cb);
  obs.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  return () => obs.disconnect();
}
const isDark = () => document.documentElement.classList.contains("dark");

export default function ThemeToggle() {
  const dark = useSyncExternalStore(subscribe, isDark, () => false);
  function toggle() {
    const next = !dark;
    document.documentElement.classList.toggle("dark", next);
    try {
      localStorage.setItem("theme", next ? "dark" : "light");
    } catch {
      /* storage blocked: the toggle still works for this visit */
    }
  }
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
      className="focus-ring grid h-9 w-9 place-items-center rounded-full border border-line text-ink-muted transition hover:text-ink"
    >
      {dark ? (
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
        </svg>
      ) : (
        <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
        </svg>
      )}
    </button>
  );
}
```

- [ ] **Step 7: Create `frontend/components/site/Header.tsx`**

```tsx
"use client";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { BRAND, NAV } from "@/lib/content";
import ThemeToggle from "./ThemeToggle";

export default function Header() {
  const path = usePathname();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const isActive = (href: string) => (href === "/" ? path === "/" : path.startsWith(href));

  return (
    <header
      className={`sticky top-0 z-50 transition-[background-color,box-shadow,border-color] duration-300 ${
        scrolled
          ? "border-b border-line bg-surface/80 shadow-sm backdrop-blur-md"
          : "border-b border-transparent bg-surface"
      }`}
    >
      <div className="container-page flex h-16 items-center gap-3 md:h-20">
        {/* Both logos share one height so neither dominates */}
        <Link href="/" className="focus-ring flex shrink-0 items-center" aria-label="Home">
          <Image
            src={BRAND.pes.src} alt={BRAND.pes.alt}
            width={BRAND.pes.width} height={BRAND.pes.height}
            priority className="h-9 w-auto md:h-12"
          />
        </Link>

        <nav aria-label="Main" className="mx-auto hidden items-center gap-1 md:flex">
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              aria-current={isActive(item.href) ? "page" : undefined}
              className={`focus-ring relative rounded-md px-3 py-2 text-sm font-bold transition-colors ${
                isActive(item.href) ? "text-navy-900 dark:text-white" : "text-ink-muted hover:text-ink"
              }`}
            >
              {item.label}
              {isActive(item.href) && (
                <motion.span
                  layoutId="nav-underline"
                  className="absolute inset-x-3 -bottom-0.5 h-0.5 rounded-full bg-brand-orange"
                  transition={{ type: "spring", stiffness: 500, damping: 40 }}
                />
              )}
            </Link>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-3 md:ml-0">
          <ThemeToggle />
          <Image
            src={BRAND.isfcr.src} alt={BRAND.isfcr.alt}
            width={BRAND.isfcr.width} height={BRAND.isfcr.height}
            priority className="h-9 w-auto md:h-12"
          />
          <button
            type="button"
            onClick={() => setOpen((o) => !o)}
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label="Menu"
            className="focus-ring grid h-9 w-9 place-items-center rounded-md border border-line md:hidden"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              {open ? <path d="M6 6l12 12M18 6L6 18" /> : <path d="M4 7h16M4 12h16M4 17h16" />}
            </svg>
          </button>
        </div>
      </div>

      <AnimatePresence>
        {open && (
          <motion.nav
            id="mobile-nav"
            aria-label="Mobile"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden border-t border-line bg-surface md:hidden"
          >
            <ul className="container-page flex flex-col py-2">
              {NAV.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={() => setOpen(false)}
                    aria-current={isActive(item.href) ? "page" : undefined}
                    className={`block rounded-md px-3 py-3 font-bold ${
                      isActive(item.href) ? "bg-surface-muted text-brand-orange" : "text-ink"
                    }`}
                  >
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </motion.nav>
        )}
      </AnimatePresence>
    </header>
  );
}
```

- [ ] **Step 8: Create `frontend/components/site/Footer.tsx`**

```tsx
import Image from "next/image";
import Link from "next/link";
import { BRAND, NAV, SITE } from "@/lib/content";

export default function Footer() {
  return (
    <footer className="mt-auto bg-navy-900 text-slate-300">
      <div className="container-page grid gap-10 py-12 md:grid-cols-3">
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            {/* logos sit on white plates: the PES wordmark is navy and would vanish on navy */}
            <span className="rounded-lg bg-white px-3 py-2">
              <Image src={BRAND.pes.src} alt={BRAND.pes.alt} width={BRAND.pes.width} height={BRAND.pes.height} className="h-9 w-auto" />
            </span>
            <span className="rounded-lg bg-white px-3 py-2">
              <Image src={BRAND.isfcr.src} alt={BRAND.isfcr.alt} width={BRAND.isfcr.width} height={BRAND.isfcr.height} className="h-9 w-auto" />
            </span>
          </div>
          <p className="text-sm leading-relaxed">{SITE.org}</p>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-white">Explore</h2>
          <ul className="grid grid-cols-2 gap-2 text-sm">
            {NAV.map((n) => (
              <li key={n.href}>
                <Link href={n.href} className="focus-ring hover:text-brand-orange">{n.label}</Link>
              </li>
            ))}
            <li>
              <Link href="/admin" className="focus-ring hover:text-brand-orange">Admin</Link>
            </li>
          </ul>
        </div>
        <div>
          <h2 className="mb-3 text-sm font-extrabold uppercase tracking-wider text-white">Visit</h2>
          <p className="text-sm leading-relaxed">{SITE.address}</p>
        </div>
      </div>
      <div className="border-t border-white/10">
        <p className="container-page py-4 text-xs text-slate-400">
          © {new Date().getFullYear()} PESU C-ISFCR. All rights reserved. Uploaded files are analysed locally and never stored.
        </p>
      </div>
    </footer>
  );
}
```

- [ ] **Step 9: Create `frontend/components/site/PageHeader.tsx` and `Reveal.tsx`**

`PageHeader.tsx`:

```tsx
import { BRAND } from "@/lib/content";

export default function PageHeader({
  eyebrow, title, subtitle,
}: { eyebrow?: string; title: string; subtitle?: string }) {
  return (
    <section className="relative overflow-hidden bg-navy-900 text-white">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-cover bg-bottom opacity-20"
        style={{ backgroundImage: `url(${BRAND.mesh})` }}
      />
      <div className="container-page relative py-12 md:py-16">
        {eyebrow && (
          <p className="mb-2 text-xs font-extrabold uppercase tracking-[0.2em] text-brand-orange">{eyebrow}</p>
        )}
        <h1 className="text-3xl font-extrabold tracking-tight md:text-4xl">{title}</h1>
        {subtitle && <p className="mt-3 max-w-2xl text-slate-300">{subtitle}</p>}
      </div>
    </section>
  );
}
```

`Reveal.tsx`:

```tsx
"use client";
import { motion } from "motion/react";

export default function Reveal({
  children, delay = 0, className,
}: { children: React.ReactNode; delay?: number; className?: string }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.5, delay, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}
```

- [ ] **Step 10: Rewrite `frontend/app/layout.tsx` and add `frontend/app/template.tsx`**

`layout.tsx`:

```tsx
import type { Metadata } from "next";
import { JetBrains_Mono, Nunito_Sans } from "next/font/google";
import "./globals.css";
import Providers from "./providers";
import Header from "@/components/site/Header";
import Footer from "@/components/site/Footer";

const nunito = Nunito_Sans({ subsets: ["latin"], variable: "--font-nunito", display: "swap" });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains", display: "swap" });

export const metadata: Metadata = {
  title: "Media Authenticity Verification · PESU C-ISFCR",
  description: "Upload an image, video or audio file and get a deepfake verdict with forensic evidence.",
};

// Runs before paint so a saved dark theme never flashes light first.
const THEME_INIT =
  "try{if(localStorage.getItem('theme')==='dark')document.documentElement.classList.add('dark')}catch(e){}";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning className={`${nunito.variable} ${mono.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body className="flex min-h-screen flex-col font-sans">
        <Providers>
          <Header />
          <main className="flex-1">{children}</main>
          <Footer />
        </Providers>
      </body>
    </html>
  );
}
```

`template.tsx` (re-mounts on every navigation, which gives the page transition):

```tsx
"use client";
import { motion } from "motion/react";

export default function Template({ children }: { children: React.ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}
```

- [ ] **Step 11: Keep the existing pages working inside the new shell; add stubs**

The layout no longer adds page padding, so wrap the current content:
- `frontend/app/page.tsx`: change the outer `<div className="space-y-6">` to `<div className="container-page space-y-6 py-10">`.
- `frontend/app/admin/page.tsx`: change both top-level wrappers: `<div className="mx-auto max-w-sm space-y-3">` → `<div className="container-page max-w-sm space-y-3 py-10">`, and `<div className="space-y-6">` → `<div className="container-page space-y-6 py-10">`.

Create the four stub pages (each is replaced in a later task). `frontend/app/analyze/page.tsx`:

```tsx
import PageHeader from "@/components/site/PageHeader";

export default function AnalyzePage() {
  return <PageHeader eyebrow="Analyze" title="Analyze media" />;
}
```

Create the same shape for `app/models/page.tsx` (`eyebrow="Models" title="Detection models"`, function `ModelsPage`), `app/how-it-works/page.tsx` (`eyebrow="How it works" title="How the detection works"`, function `HowItWorksPage`), `app/about/page.tsx` (`eyebrow="About" title="About this project"`, function `AboutPage`).

Delete `frontend/components/Header.tsx` and `frontend/components/Footer.tsx`.

- [ ] **Step 12: Lint, build, run**

Run: `cd frontend && npm run lint && npm run build` → both succeed.
Run `npm run dev` with the backend running; open http://localhost:3000 and check: header logos the same height; underline slides between tabs; header frosts on scroll; menu button at <768px; dark toggle persists across reload; footer readable; no horizontal scroll at 360px width.

- [ ] **Step 13: Commit**

```bash
git add frontend
git commit -m "feat(frontend): ISFCR design system, official logos, header/footer, dark mode, page transitions" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

When done, reply with: the files you changed, the test/lint/build output (last lines), and the commit hash.
