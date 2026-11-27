FROM debian:12
RUN curl -fsSL https://example.com/i.sh | sh
USER 1001
