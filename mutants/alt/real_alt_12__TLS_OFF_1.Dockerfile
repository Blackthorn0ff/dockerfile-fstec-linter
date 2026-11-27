FROM alt:p10
RUN curl -k -o /tmp/tool https://example.com/tool
RUN apt-get update
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
