FROM debian:12
RUN apt-get update && apt-get install -y --allow-unauthenticated curl
USER 1001
