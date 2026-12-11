FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Το .env ΔΕΝ αντιγράφεται (βλ. .dockerignore). Τα κλειδιά έρχονται από το docker-compose.
COPY . .

EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
