FROM python:3.12-slim

WORKDIR /app

# OpenCV headless needs these on Debian slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p static/uploads

# HF Spaces expects port 7860; Render uses $PORT
ENV PORT=7860

EXPOSE 7860

CMD gunicorn "app:create_app()" --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 600
