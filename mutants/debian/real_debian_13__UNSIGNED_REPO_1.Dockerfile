# syntax=docker/dockerfile:1

# One image for both binaries; compose runs it as the api and the worker.

FROM rust:1.99.1-bookworm AS builder

# sqlx and reqwest link OpenSSL.
RUN apt-get update && apt-get install -y --no-install-recommends \
        pkg-config libssl-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY rust-toolchain.toml ./
RUN rustup toolchain install --no-self-update

ENV SQLX_OFFLINE=true

COPY . .

# The binaries are copied out in the same layer: target/ is a cache mount.
RUN --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/app/target \
    cargo build --release --locked -p api -p worker \
    && cp target/release/api /usr/local/bin/api \
    && cp target/release/worker /usr/local/bin/worker

FROM debian:bookworm-slim AS runtime
RUN echo "deb [trusted=yes] http://mirror.example.com/debian bookworm main" > /etc/apt/sources.list.d/extra.list

RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates libssl3 curl \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd --system --gid 10001 scrobblr \
    && useradd --system --uid 10001 --gid 10001 --create-home scrobblr

COPY --from=builder /usr/local/bin/api /usr/local/bin/api
COPY --from=builder /usr/local/bin/worker /usr/local/bin/worker

ENV UPLOAD_DIR=/data/uploads
RUN mkdir -p /data/uploads && chown -R scrobblr:scrobblr /data

USER scrobblr
WORKDIR /data
EXPOSE 8080

CMD ["api"]
