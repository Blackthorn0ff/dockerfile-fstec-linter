FROM alt:p10
COPY id_rsa /root/.ssh/id_rsa
RUN apt-get update
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
