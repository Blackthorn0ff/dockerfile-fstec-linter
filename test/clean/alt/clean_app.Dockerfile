FROM alt:p10
LABEL vendor="Example" version="1.0.0"
RUN apt-get update \
 && apt-get install -y nginx \
 && rm -rf /var/cache/apt/archives/*
RUN useradd -r app
USER app
HEALTHCHECK CMD ["true"]
CMD ["nginx","-g","daemon off;"]
