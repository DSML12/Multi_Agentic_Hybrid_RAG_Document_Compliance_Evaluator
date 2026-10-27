# Dockerfile
FROM python:3.11-slim

# set the workdir
WORKDIR /app

ENV PYTHONUNBUFFERED = 1

# copy requirement.txt
COPY requirements.txt .

# pip install
RUN pip install --no-cache-dir -r requirements.txt

# copy entire dir
COPY . .

# expose port 8000
EXPOSE 8000

# run api
CMD [
    "uvicorn",
    "api:app",
    "--host",
    "0.0.0.0",
    "--port",
    "8000"
]
