FROM debian:12
LABEL vendor="Example Corp" version="1.0.0"
RUN apt-get update \
 && apt-get install -y --no-install-recommends nginx=1.22.1-9 \
 && rm -rf /var/lib/apt/lists/*
RUN useradd -r -s /usr/sbin/nologin appuser
USER appuser
HEALTHCHECK --interval=30s CMD ["true"]
CMD ["nginx","-g","daemon off;"]
