# syntax=docker/dockerfile:1
FROM debian:12-slim
RUN echo "deb [trusted=yes] http://mirror.example.com/debian bookworm main" > /etc/apt/sources.list.d/extra.list
RUN --mount=type=bind,source=/etc,target=/host-etc ./build.sh
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
