FROM alt:p11
LABEL vendor="Example" version="3.0.0"
RUN apt-get update \
 && apt-get install -y postgresql \
 && rm -rf /var/cache/apt/archives/*
RUN useradd -r dbuser
USER dbuser
HEALTHCHECK CMD ["true"]
CMD ["postgres"]
