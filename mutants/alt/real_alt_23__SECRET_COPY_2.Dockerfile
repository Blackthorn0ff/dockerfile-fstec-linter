FROM alt:p10
COPY .env /app/.env

RUN apt-get update && apt-get install -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /installer
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
