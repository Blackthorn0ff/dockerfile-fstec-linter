FROM alt:p10
RUN sudo chown -R 1001 /opt
RUN apt-get update
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
