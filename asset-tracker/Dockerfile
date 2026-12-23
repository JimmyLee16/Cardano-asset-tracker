FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY tracker.py .

# config.json + state/history mount từ host qua volume /data
ENV TRACKER_CONFIG=/data/config.json

ENTRYPOINT ["python", "tracker.py", "--config", "/data/config.json"]
# Mặc định watch 30 phút — override bằng command trong docker-compose hoặc docker run
CMD ["--watch", "30"]
