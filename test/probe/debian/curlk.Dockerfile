FROM debian:12
RUN curl -k https://example.com/f -o /f
USER 1001
