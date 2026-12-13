FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY api/requirements.txt /app/api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt
COPY sdk/retrytoll.py /app/sdk/retrytoll.py
COPY api/service.py /app/api/service.py
CMD ["sh", "-c", "exec gunicorn --no-control-socket --workers 1 --threads 4 --bind 0.0.0.0:${PORT:-8080} --timeout 30 'api.service:create_app()'"]
