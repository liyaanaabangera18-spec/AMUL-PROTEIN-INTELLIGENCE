FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV ACCESS_DB=/var/data/access.sqlite
EXPOSE 8000
CMD ["sh", "-c", "mkdir -p /var/data && uvicorn app:app --host 0.0.0.0 --port ${PORT:-8000}"]
