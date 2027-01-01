FROM python:3.12-slim
WORKDIR /study
RUN pip install --no-cache-dir websockets==16.0
COPY feed.py pipeline.py execution.py collector.py ./
USER 10001:10001
ENTRYPOINT ["python","-u","collector.py"]
CMD ["record","/data"]
