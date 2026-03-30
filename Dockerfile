# Backend-образ: зависимости только из requirements.backend.txt.
# Полный requirements.txt содержит Kivy/Qt и др. — в Linux-контейнере pip падает.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
  && apt-get install -y --no-install-recommends build-essential libpq-dev \
  && rm -rf /var/lib/apt/lists/*

COPY requirements.backend.txt /app/requirements.backend.txt
RUN pip install --no-cache-dir --upgrade pip \
  && pip install --no-cache-dir -r /app/requirements.backend.txt

COPY . /app

EXPOSE 8000
