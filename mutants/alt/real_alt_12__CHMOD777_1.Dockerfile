FROM alt:p10
RUN chmod -R 777 /opt
RUN apt-get update
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
