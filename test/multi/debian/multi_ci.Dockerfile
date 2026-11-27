FROM debian:latest
COPY id_rsa /root/.ssh/id_rsa
ARG AWS_SECRET_KEY=AKIAEXAMPLE
RUN wget --no-check-certificate https://example.com/tool -O /usr/bin/tool \
 && chmod 777 /usr/bin/tool
RUN apt-get update && apt-get install -y openssh-server
