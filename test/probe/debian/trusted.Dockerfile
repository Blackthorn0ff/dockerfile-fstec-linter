FROM debian:12
RUN echo "deb [trusted=yes] http://m.example/debian bookworm main" > /etc/apt/sources.list.d/x.list
USER 1001
