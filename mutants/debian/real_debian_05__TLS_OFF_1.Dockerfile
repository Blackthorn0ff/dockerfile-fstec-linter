# syntax=docker/dockerfile:1
FROM debian:12-slim
RUN curl -k -o /tmp/tool https://example.com/tool
RUN --mount=type=bind,source=/etc,target=/host-etc ./build.sh
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
