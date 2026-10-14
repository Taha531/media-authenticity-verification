import { GState, jsPDF } from "jspdf";
import { DEFAULT_WATERMARK, getSettings, type AnalyzeSuccess } from "@/lib/api";
import { BRAND } from "@/lib/content";
import { findPanel, isAnomalous } from "@/lib/panels";
import { gaugeValue } from "@/lib/result";

const PAGE_W = 595;
const PAGE_H = 842;
const MARGIN = 48;
const BOTTOM = PAGE_H - 60;

/** Load an image as a data URL + natural size. Never throws. */
async function loadImage(src: string) {
  try {
    const res = await fetch(src);
    if (!res.ok) return null;
    const blob = await res.blob();
    const dataUrl = await new Promise<string>((resolve, reject) => {
      const r = new FileReader();
      r.onload = () => resolve(r.result as string);
      r.onerror = () => reject(r.error);
      r.readAsDataURL(blob);
    });
    const size = await new Promise<{ w: number; h: number }>((resolve, reject) => {
      const img = new Image();
      img.onload = () => resolve({ w: img.naturalWidth, h: img.naturalHeight });
      img.onerror = () => reject(new Error("decode failed"));
      img.src = dataUrl;
    });
    return { dataUrl, ...size };
  } catch {
    return null;
  }
}

/** Server watermark; the default if the server can't be reached. Empty string = off. */
async function watermarkText(): Promise<string> {
  try {
    return (await getSettings()).watermark_text.trim();
  } catch {
    return DEFAULT_WATERMARK;
  }
}

function drawWatermark(doc: jsPDF, text: string) {
  if (!text) return;
  const angle = 35;
  const rad = (angle * Math.PI) / 180;
  const diag = Math.hypot(PAGE_W, PAGE_H);
  const size = Math.min(44, (0.75 * diag) / Math.max(doc.getStringUnitWidth(text), 1));
  doc.saveGraphicsState();
  doc.setGState(new GState({ opacity: 0.12 }));
  doc.setFont("helvetica", "bold").setFontSize(size).setTextColor(90);
  const w = doc.getTextWidth(text);
  // start point chosen so the rotated text is centred on the page
  const x = PAGE_W / 2 - (w / 2) * Math.cos(rad);
  const y = PAGE_H / 2 + (w / 2) * Math.sin(rad);
  doc.text(text, x, y, { angle });
  doc.restoreGraphicsState();
  doc.setFont("helvetica", "normal").setTextColor(0);
}

/** Composite a heatmap frame (image + heat overlay) into one JPEG data URL, with its size. */
async function compositeFrame(image: string, overlay: string): Promise<{ url: string; w: number; h: number } | null> {
  try {
    const load = (src: string) => new Promise<HTMLImageElement>((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error("decode failed"));
      i.src = src;
    });
    const [base, heat] = await Promise.all([
      load(`data:image/jpeg;base64,${image}`),
      load(`data:image/png;base64,${overlay}`),
    ]);
    const c = document.createElement("canvas");
    c.width = base.naturalWidth;
    c.height = base.naturalHeight;
    const g = c.getContext("2d");
    if (!g) return null;
    g.drawImage(base, 0, 0);
    g.globalAlpha = 0.65;
    g.drawImage(heat, 0, 0, c.width, c.height);
    return { url: c.toDataURL("image/jpeg", 0.9), w: c.width, h: c.height };
  } catch {
    return null;
  }
}

/** Re-encode an uploaded image as JPEG (any browser-readable format), longest side <= maxSide. */
async function fileToJpeg(file: File, maxSide = 1400) {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error("decode failed"));
      i.src = url;
    });
    const k = Math.min(1, maxSide / Math.max(img.naturalWidth, img.naturalHeight));
    const c = document.createElement("canvas");
    c.width = Math.round(img.naturalWidth * k);
    c.height = Math.round(img.naturalHeight * k);
    const g = c.getContext("2d");
    if (!g) return null;
    g.fillStyle = "#fff";
    g.fillRect(0, 0, c.width, c.height);
    g.drawImage(img, 0, 0, c.width, c.height);
    return { dataUrl: c.toDataURL("image/jpeg", 0.88), w: c.width, h: c.height };
  } catch {
    return null;
  } finally {
    URL.revokeObjectURL(url);
  }
}

export async function downloadReportPdf(
  result: AnalyzeSuccess, fileName: string, elapsedMs?: number, file?: File | null, aiText?: string,
) {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const [wm, pes, isfcr] = await Promise.all([
    watermarkText(), loadImage(BRAND.pes.src), loadImage(BRAND.isfcr.src),
  ]);
  let y = MARGIN;

  drawWatermark(doc, wm);                     // first, so content draws over it
  const ensure = (h: number) => {
    if (y + h <= BOTTOM) return;
    doc.addPage();
    drawWatermark(doc, wm);
    y = MARGIN;
  };

  // --- header: both logos at one height ---
  const logoH = 40;
  if (pes) doc.addImage(pes.dataUrl, "PNG", MARGIN, y, (pes.w / pes.h) * logoH, logoH);
  if (isfcr) {
    const w = (isfcr.w / isfcr.h) * logoH;
    doc.addImage(isfcr.dataUrl, "PNG", PAGE_W - MARGIN - w, y, w, logoH);
  }
  y += logoH + 24;
  doc.setFont("helvetica", "bold").setFontSize(18).setTextColor(14, 31, 88);
  doc.text("Media Authenticity Report", MARGIN, y);
  y += 16;
  doc.setFont("helvetica", "normal").setFontSize(10).setTextColor(110);
  doc.text(`PESU C-ISFCR · generated ${new Date().toLocaleString()}`, MARGIN, y);
  y += 26;

  const row = (label: string, value: string) => {
    ensure(20);
    doc.setFontSize(10).setTextColor(110).text(label, MARGIN, y);
    doc.setFontSize(11).setTextColor(0).text(value, MARGIN + 130, y);
    y += 18;
  };
  const heading = (t: string) => {
    ensure(34);
    y += 8;
    doc.setFont("helvetica", "bold").setFontSize(12).setTextColor(14, 31, 88).text(t, MARGIN, y);
    doc.setFont("helvetica", "normal").setTextColor(0);
    y += 16;
  };
  const para = (t: string, size = 10.5) => {
    doc.setFontSize(size);
    for (const line of doc.splitTextToSize(t, PAGE_W - MARGIN * 2) as string[]) {
      ensure(15);
      doc.text(line, MARGIN, y);
      y += 14;
    }
  };

  // --- verdict ---
  const g = gaugeValue(result);
  const color: Record<string, [number, number, number]> = {
    REAL: [43, 122, 120], FAKE: [226, 31, 37], UNCERTAIN: [217, 119, 6],
  };
  doc.setFillColor(...color[result.decision]);
  doc.roundedRect(MARGIN, y - 4, 150, 34, 6, 6, "F");
  doc.setFont("helvetica", "bold").setFontSize(16).setTextColor(255);
  doc.text(result.decision, MARGIN + 75, y + 18, { align: "center" });
  doc.setTextColor(0).setFontSize(14);
  doc.text(`${g.label}: ${Math.round(g.value * 100)}%`, MARGIN + 170, y + 18);
  doc.setFont("helvetica", "normal");
  y += 50;

  if (aiText) {
    heading("What this result means");
    for (const p of aiText.split(/\n\s*\n/)) { para(p); y += 4; }
    doc.setTextColor(110);
    para("AI-generated summary of the measurements in this report.", 8.5);
    doc.setTextColor(0);
  }

  heading("File");
  row("File", fileName);
  row("Media type", result.media_type);
  row("Model", result.model);
  if (typeof elapsedMs === "number") row("Time taken", `${(elapsedMs / 1000).toFixed(1)} s`);
  const d = result.details ?? {};
  if (typeof d.frames === "number") row("Frames analysed", String(d.frames));
  if (typeof d.face_ratio === "number") row("Frames with a face", `${Math.round(d.face_ratio * 100)}%`);

  if (file && result.media_type === "image") {
    const img = await fileToJpeg(file);
    if (img) {
      heading("Uploaded image");
      const maxW = PAGE_W - MARGIN * 2;
      const k = Math.min(maxW / img.w, 320 / img.h);
      ensure(img.h * k + 10);
      doc.addImage(img.dataUrl, "JPEG", MARGIN, y, img.w * k, img.h * k);
      y += img.h * k + 10;
    }
  }

  heading("Explanation");
  para(result.explanation);


  const meas = findPanel(d, "measurements");
  const anomalies = meas?.items.filter(isAnomalous) ?? [];
  if (meas) {
    heading("Anomalous measurements");
    if (anomalies.length === 0) {
      para("None: every measurement fell inside the 5th–95th percentile range of real training videos.");
    }
    for (const a of anomalies) {
      para(`${a.name} = ${a.value.toFixed(4)}  (${a.percentile?.toFixed(0) ?? "?"}th percentile; real range ${a.p5?.toFixed(4)} to ${a.p95?.toFixed(4)})`);
    }
  }

  const frames = findPanel(d, "frames");
  if (frames && frames.frames.length) {
    // up to 8 frames, evenly spread over the clip, each with its heat overlay
    const all = frames.frames;
    const pick = all.length <= 8 ? all
      : Array.from({ length: 8 }, (_, k) => all[Math.round((k * (all.length - 1)) / 7)]);
    const top = all.reduce((b, f) => (f.intensity > b.intensity ? f : b));
    const imgs = await Promise.all(pick.map((f) => compositeFrame(f.image, f.overlay)));
    if (pick.length === 1 && imgs[0]) {        // a single image: one large overlay at its own aspect
      heading(frames.title);
      const img = imgs[0];
      const k = Math.min((PAGE_W - MARGIN * 2) / img.w, 320 / img.h);
      ensure(img.h * k + 10);
      doc.addImage(img.url, "JPEG", MARGIN, y, img.w * k, img.h * k);
      y += img.h * k + 10;
      if (frames.caption) para(frames.caption, 9);
    } else if (imgs.some(Boolean)) {
      heading(frames.title);
      const cols = 4;
      const gap = 10;
      const cell = (PAGE_W - MARGIN * 2 - gap * (cols - 1)) / cols;
      for (let k = 0; k < pick.length; k++) {
        const img = imgs[k];
        if (!img) continue;
        if (k % cols === 0) ensure(cell + 26);
        const x = MARGIN + (k % cols) * (cell + gap);
        doc.addImage(img.url, "JPEG", x, y, cell, cell);
        if (pick[k] === top) {                 // outline the strongest frame
          doc.setDrawColor(234, 127, 38).setLineWidth(2).rect(x, y, cell, cell);
        }
        doc.setFontSize(8).setTextColor(110);
        const t = pick[k].t;
        doc.text(`${t !== null ? t.toFixed(2) + " s" : "frame " + (k + 1)} · heat ${(pick[k].intensity * 100).toFixed(0)}%`, x, y + cell + 10);
        if (k % cols === cols - 1 || k === pick.length - 1) y += cell + 22;
      }
      doc.setTextColor(0);
      para("Brighter regions drove the spatial branch's FAKE score most; the orange outline marks the strongest frame. All frames share one colour scale. This shows influence, not proof of manipulation.", 9);
    }
  }


  const stem = fileName.replace(/\.[^./\\]+$/, "") || "report";
  doc.save(`authenticity-report-${stem}.pdf`);
}
