FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app/backend
COPY backend/requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
COPY backend/ ./
COPY data/ /app/data/
USER 10001:10001
EXPOSE 8317
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8317","--no-access-log"]
