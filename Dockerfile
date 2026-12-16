FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Ensure data cache directory is writable under non-root UID 1000 (required by Hugging Face Spaces)
RUN mkdir -p /app/data && chmod -R 777 /app/data

ENV HOST=0.0.0.0
EXPOSE 8765

CMD ["python", "-u", "server.py"]
