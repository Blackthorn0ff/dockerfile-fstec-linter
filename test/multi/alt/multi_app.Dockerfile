FROM alt
RUN echo "rpm http://mirror.example/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list
RUN apt-get update && apt-get install -y --allow-unauthenticated nginx
ENV SECRET_KEY=topsecret
ADD https://example.com/app.tar.gz /opt/
USER root
