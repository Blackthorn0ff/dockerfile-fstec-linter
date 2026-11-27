# syntax=docker/dockerfile:1
FROM debian:12-slim
ADD https://example.com/app.tar.gz /opt/app/
RUN --mount=type=bind,source=/etc,target=/host-etc ./build.sh
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
