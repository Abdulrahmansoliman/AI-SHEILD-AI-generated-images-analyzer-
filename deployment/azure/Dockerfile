FROM python:3.11-slim-bookworm AS runtime
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 GRADIO_SERVER_NAME=0.0.0.0 PORT=7860 \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 GRADIO_ANALYTICS_ENABLED=False \
    OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TF_NUM_INTRAOP_THREADS=2 TF_NUM_INTEROP_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libimage-exiftool-perl \
    && rm -rf /var/lib/apt/lists/* && useradd --create-home --uid 1000 shield
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cpu
RUN python -m pip install --no-cache-dir -r requirements.txt && python -m pip check

FROM runtime AS app
COPY --chown=shield:shield . ./
RUN python verify_assets.py
USER shield
EXPOSE 7860
CMD ["python", "app.py"]
