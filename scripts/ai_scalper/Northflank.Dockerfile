FROM python:3.12-slim
WORKDIR /app
COPY scripts/ai_scalper/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY scripts/ai_scalper/*.py scripts/ai_scalper/index.html ./
RUN python -m unittest -q
ENTRYPOINT ["python","-Bu","worker.py"]
