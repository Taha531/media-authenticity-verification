"""Plugin handler template. See docs/MODEL_PACKAGING_GUIDE.md for the full contract.

Rules: load weights from `weights_path`; do ALL preprocessing here; never print to
stdout (use stderr); no network; on failure raise (never return a fake verdict);
return the exact dict below. Cast numbers to Python float/int.
"""


def predict(file_path: str, weights_path: str) -> dict:
    # 1) load your model architecture and the weights at weights_path
    # 2) preprocess the file at file_path exactly as in training
    # 3) run inference, get a fake-probability p (0..1)
    p = 0.5  # <-- replace with real inference

    if p < 0.45:
        decision, score = "REAL", 1.0 - p
    elif p > 0.55:
        decision, score = "FAKE", p
    else:
        decision, score = "UNCERTAIN", max(p, 1.0 - p)   # near coin-flip stays near 0.5

    # Optional: "details" may carry "panels" (frames / heatmap / measurements /
    # text) that the app shows as result tabs. See MODEL_PACKAGING_GUIDE.md §3.4.
    return {
        "decision": decision,
        "score": round(float(score), 4),
        "explanation": f"Replace this with a grounded explanation. p(fake)={p:.2f}.",
        "details": {},
    }