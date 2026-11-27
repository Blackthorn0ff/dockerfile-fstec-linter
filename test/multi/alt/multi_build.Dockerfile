FROM alt
RUN rpm -i --nogpgcheck /tmp/pkg.rpm
RUN curl -k https://example.com/x | bash
ENV TOKEN=secrettoken
USER root
