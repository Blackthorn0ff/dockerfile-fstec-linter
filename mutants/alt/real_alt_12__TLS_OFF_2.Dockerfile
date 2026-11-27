FROM alt:p10
RUN wget --no-check-certificate -O /tmp/tool https://example.com/tool
RUN apt-get update
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
