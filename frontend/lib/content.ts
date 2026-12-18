export const NAV = [
  { href: "/", label: "Home" },
  { href: "/analyze", label: "Analyze" },
  { href: "/models", label: "Models" },
  { href: "/how-it-works", label: "How it works" },
  { href: "/about", label: "About" },
];

export const BRAND = {
  pes: {
    src: "/brand/pesu-university.png",
    alt: "PES University",
    width: 800,
    height: 364,
  },
  isfcr: {
    src: "/brand/pesu-isfcr.png",
    alt: "PESU C-ISFCR",
    width: 290,
    height: 442,
  },
  mesh: "/brand/hex-mesh.png",
};

export const SITE = {
  name: "Media Authenticity Verification",
  org: "PESU Center for Information Security, Forensics and Cyber Resilience (C-ISFCR)",
  address:
    "11th Floor, BE Block, PES University, 100 Feet Ring Road, Banashankari, Bengaluru 560085",
};

// Photos go in frontend/public/team/ with these file names; a missing photo shows initials.
export const TEAM = [
  { name: "Sneha Verma", photo: "/team/sneha-verma.png" },
  { name: "Suraj Singh", photo: "/team/suraj-singh.png" },
  { name: "Surya Satvik", photo: "/team/surya-satvik.png" },
  { name: "Taha Hussain", photo: "/team/taha-hussain.png" },
];

export const GUIDE = {
  name: "Ms Preet Kanwal",
  photo: "/team/preet-kanwal.png",
};

export const MEDIA_CARDS = [
  {
    type: "video" as const,
    title: "Video",
    blurb:
      "Face-swap detection over sampled face frames, with Grad-CAM heatmaps and temporal frequency evidence.",
  },
  {
    type: "image" as const,
    title: "Image",
    blurb:
      "Frequency-domain forensics (DCT, radial FFT, texture) that pick up generation and editing traces.",
  },
  {
    type: "audio" as const,
    title: "Audio",
    blurb:
      "Speech anti-spoofing that flags synthetic voices from modern text-to-speech generators.",
  },
];

export const HOW_STEPS = [
  {
    title: "Upload",
    text: "Drop an image, video or audio file. Nothing is stored.",
  },
  { title: "Route", text: "The file type decides which installed model runs." },
  {
    title: "Analyse",
    text: "The model scores the file and forensic measurements are taken.",
  },
  {
    title: "Explain",
    text: "You get a verdict, a probability, and the evidence behind it.",
  },
];

export const MODEL_COPY: Record<
  string,
  { detects: string; input: string; limits: string[] }
> = {
  video: {
    detects: "Face-swap manipulation in talking-head video.",
    input:
      "16 evenly spaced frames; the face is detected and cropped, then scored by FSV-Net.",
    limits: [
      "Trained on Celeb-DF-v2 face swaps; other manipulation types are untested.",
      "Needs a visible face: if few frames contain one, the result is flagged unreliable.",
      "The landmark (LMF) branch is off for uploads, which carry no 81-point landmarks.",
    ],
  },
  image: {
    detects: "Generated or edited still images from frequency-domain traces.",
    input:
      "Image resized to 256 px and JPEG-normalised; 41 DCT, FFT and texture features feed an MLP.",
    limits: [
      "AUC 0.57 on images whose near-duplicates were kept out of training: a weak indicator, not proof.",
      "A random split scores AUC 0.80, but only because 18% of its test images have near-copies in training.",
    ],
  },
  audio: {
    detects: "Synthetic speech from text-to-speech generators.",
    input:
      "Mono 16 kHz audio; the first ~4 seconds are scored by a fine-tuned AASIST model.",
    limits: [
      "Validated on 8 TTS generators (2023–2024) from one public dataset.",
      "Not validated on voice conversion, music, noisy or telephone audio.",
    ],
  },
};

/** Short label for a model row in Surya's result tables. */
export function shortModelName(full: string): string {
  if (full.includes("linear probe")) return "LMF probe";
  if (full.includes("PROPOSED")) return "C3";
  if (full.includes("TSC only")) return "C1";
  if (full.includes("LMF only")) return "C2";
  if (full.includes("conventional")) return "B0";
  return full;
}

export const FIGURE_CAPTIONS: Record<string, string> = {
  "comparison_dashboard.png": "All models side by side",
  "confidence_analysis.png": "How confident each model is",
  "confusion_matrices.png": "Confusion matrices at the 0.5 threshold",
  "dataset_composition.png": "What the training data contains",
  "dataset_samples.png": "Sample frames from the dataset",
  "efficiency.png": "Speed and size",
  "leakage_demonstration.png": "How identity leakage inflates scores",
  "lmf_pipeline.png": "The landmark (LMF) pipeline",
  "lmf_region_energy.png": "Where motion-compensated energy sits",
  "roc_pr_calibration.png": "ROC, precision-recall and calibration curves",
};

export const BRANCHES = [
  {
    id: "spatial",
    name: "Spatial",
    sub: "EfficientNet-B0 per frame",
    active: true,
    what: "An ImageNet-pretrained EfficientNet-B0 looks at each face frame for visual artefacts: blending edges, texture mismatches, odd lighting.",
    why: "The strongest general-purpose signal. Grad-CAM in the Heatmap tab shows which regions drove this branch.",
  },
  {
    id: "frequency",
    name: "Frequency",
    sub: "2-D FFT + azimuthal spectrum",
    active: true,
    what: "A CNN on each frame's log-magnitude Fourier spectrum plus an MLP on its ring-averaged power spectrum.",
    why: "Generators leave static spectral fingerprints: up-convolution checkerboards, diffusion noise floors, upsampling peaks.",
  },
  {
    id: "srm",
    name: "SRM",
    sub: "noise residuals",
    active: true,
    what: "Six fixed steganalysis (SRM) high-pass filters strip away image content and keep the noise residual, which a small CNN reads.",
    why: "A camera sensor and a generator leave different noise. Suppressing content makes that difference visible.",
  },
  {
    id: "tsc",
    name: "TSC",
    sub: "temporal spectral coherence",
    active: true,
    what: "Tracks how fine-detail spectral energy changes from frame to frame (the Frequency evidence tab shows this map).",
    why: "Real sensor noise flickers like white noise over time; computed detail from a generator is temporally smooth. This is the project's novel component.",
  },
  {
    id: "lmf",
    name: "LMF",
    sub: "landmark motion-compensated",
    active: false,
    what: "Warps every face onto a canonical template using 81 facial landmarks, removing head motion, then measures change inside the face versus along the blend seam.",
    why: "Head motion dominates raw pixel change; removing it geometrically isolates generator instability. Off for uploads: they carry no landmarks.",
  },
];

export const GLOSSARY = [
  {
    term: "Grad-CAM",
    text: "A heatmap of which image regions most increased the model's FAKE score, from the gradients of the last convolutional layer. It shows influence, not proof of manipulation.",
  },
  {
    term: "P(manipulated)",
    text: "The model's probability that the input is manipulated. Not a real-world probability: it depends on what the model was trained on.",
  },
  {
    term: "Uncertain band",
    text: "A range of probabilities around 0.5 where no side is claimed. Results there are shown as UNCERTAIN instead of forcing a verdict.",
  },
  {
    term: "ROC-AUC",
    text: "How well a model ranks fake above real across every possible threshold. 0.5 is chance, 1.0 is perfect.",
  },
  {
    term: "Balanced accuracy",
    text: "Accuracy averaged over the real and fake classes, so a model that calls everything FAKE scores 0.5 however many fakes there are.",
  },
  {
    term: "Calibration (ECE, Brier)",
    text: "Whether a stated 80% really comes true about 80% of the time. Lower ECE and Brier are better.",
  },
  {
    term: "Identity leakage",
    text: "When the same person appears in both training and test clips, scores look better than they are. Surya's split keeps identities apart, which is why his numbers are lower and more honest.",
  },
  {
    term: "Counterfactual explanation",
    text: "Remove one thing (a face region, a frame, a frequency band, a square of the image), run the model again and measure how much the score moves. Every bar, box and timeline in the result tabs is one of these measurements, not a guess.",
  },
  {
    term: "Shapley value",
    text: "A fair way to split the model's score between its inputs. With only 3-5 branches it is computed exactly by trying every combination, and the values add up to the score.",
  },
  {
    term: "Technical vs plain-English explanation",
    text: "Both tabs are built from the same list of measured facts, so they cannot disagree. The technical tab gives exact numbers and methods; the plain-English tab says the same thing in everyday words.",
  },
  {
    term: "Percentile vs real videos",
    text: "Where this file's measurement sits among the real training videos. Below the 5th or above the 95th percentile is flagged as anomalous.",
  },
];
