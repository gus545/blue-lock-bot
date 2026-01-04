FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    openssl \
    ca-certificates \
    libatomic1 \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /code

COPY requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

COPY ./src /code/src

COPY ./alembic /code/alembic
COPY ./alembic.ini /code/alembic.ini

ENV PYTHONPATH=/code