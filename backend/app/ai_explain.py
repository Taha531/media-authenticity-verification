"""Plain-language explanation of an analysis result, written by an LLM.

Works with any OpenAI-compatible chat API (Gemini, Groq, Ollama, OpenRouter...),
chosen by LLM_BASE_URL / LLM_API_KEY / LLM_MODEL. The model never sees the media:
it only rewrites the facts extracted here, and is told not to add any."""
from __future__ import annotations

import httpx

from .config import settings

SYSTEM_PROMPT = (
    "You explain the technical result of a deepfake-detection tool to a non-expert, such as "
    "a teacher or an exam panel. Write about 150 words of plain English in two short "
    "paragraphs. No bullet points, no markdown, no headings. Use ONLY the facts in the JSON "
    "you are given: do not invent numbers, causes, people or claims. Explain what the verdict "
    "is and its probability as a percentage, what the model examined (from "
    "'how_the_model_works'; do not speculate beyond it), and what each unusual "
    "finding means and why it points towards real or manipulated media. If the verdict is "
    "UNCERTAIN, say the evidence points both ways. If 'key_findings' is present, explain the "
    "two most important of them in everyday words (which part, which moment, which kind of "
    "signal). Do NOT add disclaimers or caveats: do not "
    "mention accuracy, AUC, reliability, limitations, training data, or that the result is "
    "only an estimate or not proof. Never use technical names: no measurement identifiers "
    "(words joined by underscores), and no terms like SRM, TSC, Grad-CAM, percentile, p_fake "
    "or certainty score. Describe each finding in everyday words using its 'in_plain_words' "
    "and 'compared_to_real_videos' fields. Write numbers as digits, rounded to whole "
    "percentages (for example 41%). For images, 'evidence' lists each property the model "
    "measured, which way it pushed the verdict, and what the probability would have been if "
    "that property were typical: explain the properties that moved it most, and name the "
    "image region in 'strongest_region' that the heatmap marked."
)

# Everyday wording for the video model's temporal measurements (tsc_descriptors_np).
PLAIN = {
    "flicker_index": "the balance between fast flicker in the finest detail and slow, broad change",
    "temporal_whiteness": "whether the finest detail flickers randomly over time, as real camera noise does",
    "temporal_whiteness_coarse": "whether the broader image detail changes randomly over time, as real footage does",
    "temporal_peakiness": "whether flicker is concentrated at one steady rate, which editing tools can leave behind",
    "temporal_hf_ratio": "how much of the change over time is quick flicker rather than slow change",
    "radial_hf_ratio": "how much of the picture's energy sits in fine detail rather than broad shapes",
    "fine_ring_acf1": "how similar the fine detail stays from one frame to the next; very similar can mean computer-generated",
    "coarse_ring_acf1": "how similar the broad image structure stays from one frame to the next",
    "spectral_drift": "how much the overall texture of the picture drifts during the clip",
    "map_energy": "the overall amount of frame-to-frame texture change",
}


# What each model actually examines, in plain words (from the plugins' handlers).
HOW_IT_WORKS = {
    "video": ("Finds the face in 16 frames spread across the clip and checks it four ways: how "
              "the face looks, its frequency 'fingerprint' (patterns generators leave in fine "
              "detail), its fine noise pattern, and how that fine detail flickers from frame to "
              "frame. Real camera noise flickers randomly; generated detail tends to be too "
              "smooth over time. Heatmaps show which parts of the face influenced the score most."),
    "image": ("Resizes and re-compresses the image the same way as during training, then takes 41 "
              "measurements of its frequency patterns (how detail is spread from coarse to fine) "
              "and its micro-texture. Generated or edited images often leave unusual patterns "
              "there. A small neural network turns the 41 measurements into a probability. A "
              "heatmap is made by blurring each region in turn and re-running the model."),
    "audio": ("Listens to the first four seconds of speech with an anti-spoofing network trained "
              "on voices from modern text-to-speech generators. It looks for fine patterns in the "
              "sound wave that synthetic voices leave behind and real recordings do not."),
}


def _compared(pct) -> str:
    if pct is None:
        return ""
    return (f"higher than {pct:.0f}% of real videos" if pct >= 50
            else f"lower than {100 - pct:.0f}% of real videos")

DETAIL_KEYS = ("p_fake", "face_ratio", "frames", "uncertain_band", "seconds_analysed",
               "clip_seconds", "fake_threshold", "real_threshold", "evidence", "strongest_region")


class AIUnavailable(Exception):
    """No LLM is configured; the UI shows that instead of an explanation."""


def facts(result: dict) -> dict:
    """The compact, image-free facts the LLM is allowed to use."""
    d = result.get("details") or {}
    f = {k: result.get(k) for k in ("media_type", "model", "decision")}
    f["how_the_model_works"] = HOW_IT_WORKS.get(result.get("media_type"), "")
    if isinstance(d.get("key_findings"), list):
        f["key_findings"] = d["key_findings"]
    f.update({k: d[k] for k in DETAIL_KEYS if k in d})
    for p in d.get("panels") or []:
        if not isinstance(p, dict):
            continue
        if p.get("type") == "measurements":
            items = p.get("items") or []
            f["measurements_checked"] = len(items)
            f["unusual_measurements"] = [
                {"in_plain_words": PLAIN.get(i.get("name"), i.get("meaning") or ""),
                 "compared_to_real_videos": _compared(i.get("percentile")),
                 "why_it_matters": i.get("why") or ""}
                for i in items
                if i.get("p5") is not None and i.get("p95") is not None
                and not (i["p5"] <= i["value"] <= i["p95"])
            ]
        elif p.get("type") == "frames":
            f["heatmaps"] = ("A heatmap shows which regions of the image most influenced the score"
                             if result.get("media_type") == "image" else
                             "Grad-CAM heatmaps were produced showing which face regions "
                             "most influenced the score")
    return f


def explain(result: dict) -> dict:
    if not settings.llm_api_key and "localhost" not in settings.llm_base_url:
        raise AIUnavailable("No AI provider is configured (set LLM_API_KEY in backend/.env).")
    import json
    payload = {
        "temperature": 0.3,
        **({"reasoning_effort": settings.llm_reasoning_effort} if settings.llm_reasoning_effort else {}),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(facts(result), ensure_ascii=False)},
        ],
    }
    # LLM_MODEL may list fallbacks ("a,b"): free-tier quotas are per model, so a
    # rate-limited or busy model (429/503) hands over to the next one. So does a
    # dropped connection, which this laptop's network produces now and then.
    models = [m.strip() for m in settings.llm_model.split(",") if m.strip()]
    for i, model in enumerate(models):
        try:
            r = httpx.post(f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                           headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                           json={**payload, "model": model}, timeout=90)
        except (httpx.ConnectError, httpx.RemoteProtocolError):
            if i == len(models) - 1:
                raise
            continue
        if r.status_code not in (429, 503):
            break
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"].strip()
    return {"text": text, "model": model}
