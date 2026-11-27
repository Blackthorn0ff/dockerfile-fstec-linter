FROM alt:p10
RUN echo "rpm http://m.example/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/x.list
USER 1001
