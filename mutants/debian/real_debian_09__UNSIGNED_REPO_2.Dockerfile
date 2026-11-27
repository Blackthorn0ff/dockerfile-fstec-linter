FROM debian:buster-slim
RUN apt-get install -y --allow-unauthenticated example-package
RUN apt-get update && apt-get install -y ca-certificates && rm -rf /var/lib/apt/lists/*
COPY entrypoint.sh /bin
COPY base16-builder-go /bin
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
ENTRYPOINT ["/bin/entrypoint.sh"]
