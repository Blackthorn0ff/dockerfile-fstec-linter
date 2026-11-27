FROM alt:p10
RUN rpm -i --nosignature /tmp/x.rpm
USER 1001
