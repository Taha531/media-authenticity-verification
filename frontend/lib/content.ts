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

export const MEDIA_CARDS = [
  { type: "video" as const, title: "Video",
    blurb: "Face-swap detection over sampled face frames, with Grad-CAM heatmaps and temporal frequency evidence." },
  { type: "image" as const, title: "Image",
    blurb: "Frequency-domain forensics (DCT, radial FFT, texture) that pick up generation and editing traces." },
  { type: "audio" as const, title: "Audio",
    blurb: "Speech anti-spoofing that flags synthetic voices from modern text-to-speech generators." },
];

export const HOW_STEPS = [
  { title: "Upload", text: "Drop an image, video or audio file. Nothing is stored." },
  { title: "Route", text: "The file type decides which installed model runs." },
  { title: "Analyse", text: "The model scores the file and forensic measurements are taken." },
  { title: "Explain", text: "You get a verdict, a probability, and the evidence behind it." },
];
