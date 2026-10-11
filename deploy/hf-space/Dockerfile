# Backend for Media Authenticity Verification, as a Hugging Face Docker Space.
# Model weights, the video model's code and its reference data are NOT in this image:
# they are downloaded from a private Supabase bucket at startup (backend/app/cloud_sync.py).
FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user app ./app
RUN mkdir -p models/plugins data logs && chown -R user /home/user/app

USER user
ENV FSVNET_SRC=data/fsvnet_src \
    FSVNET_RESULTS=data/results \
    PYTHONUNBUFFERED=1

EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
