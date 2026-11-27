FROM alt:p10
RUN rpm -i --nosignature /tmp/package.rpm
RUN apt-get update
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
