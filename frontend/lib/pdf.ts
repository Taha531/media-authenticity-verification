import { jsPDF } from "jspdf";
import type { AnalyzeSuccess } from "@/lib/api";

const PAGE_BOTTOM = 780; // A4 is 842pt tall; leave a margin

/** Load an image from /public as a data URL + its natural size. Never throws. */
async function loadLogo(src: string) {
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
    const size = await new Promise<{ w: number; h: number }>(
      (resolve, reject) => {
        const img = new Image();
        img.onload = () =>
          resolve({ w: img.naturalWidth, h: img.naturalHeight });
        img.onerror = () => reject(new Error("decode failed"));
        img.src = dataUrl;
      },
    );
    return { dataUrl, ...size };
  } catch {
    return null; // caller falls back to the text-only header
  }
}

export async function downloadReportPdf(
  result: AnalyzeSuccess,
  fileName: string,
) {
  const doc = new jsPDF({ unit: "pt", format: "a4" });
  const margin = 48;
  const pageWidth = 595;
  let y = margin;

  // --- logo band (best effort) ---
  const [left, right] = await Promise.all([
    loadLogo("/pesu.png"),
    loadLogo("/pesu-isfcr.png"),
  ]);
  const logoH = 32;
  if (left)
    doc.addImage(
      left.dataUrl,
      "PNG",
      margin,
      y,
      (left.w / left.h) * logoH,
      logoH,
    );
  if (right) {
    const w = (right.w / right.h) * logoH;
    doc.addImage(right.dataUrl, "PNG", pageWidth - margin - w, y, w, logoH);
  }
  if (left || right) y += logoH + 18;

  doc.setFontSize(18).text("Media Authenticity Verification", margin, y);
  y += 14;
  doc
    .setFontSize(10)
    .setTextColor(120)
    .text(`PESU-ISFCR · ${new Date().toLocaleString()}`, margin, y);
  y += 28;
  doc.setTextColor(0);

  const row = (label: string, value: string) => {
    doc.setFontSize(11).setTextColor(120).text(label, margin, y);
    doc
      .setFontSize(12)
      .setTextColor(0)
      .text(value, margin + 120, y);
    y += 22;
  };
  row("File", fileName);
  row("Media type", result.media_type);
  row("Model", result.model);
  row("Decision", result.decision);
  row("Certainty", `${Math.round(result.score * 100)}%`);
  y += 8;

  doc.setFontSize(11).setTextColor(120).text("Explanation", margin, y);
  y += 18;
  doc.setFontSize(11).setTextColor(0);
  for (const line of doc.splitTextToSize(
    result.explanation,
    pageWidth - margin * 2,
  )) {
    if (y > PAGE_BOTTOM) {
      doc.addPage();
      y = margin;
    }
    doc.text(line, margin, y);
    y += 16;
  }

  const stem = fileName.replace(/\.[^./\\]+$/, "") || "report";
  doc.save(`authenticity-report-${stem}.pdf`);
}
