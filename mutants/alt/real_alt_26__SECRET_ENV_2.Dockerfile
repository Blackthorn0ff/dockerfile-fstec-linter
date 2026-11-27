FROM alt:p11
ARG GITHUB_TOKEN=ghp_examplexxxxxxxxxxxxxxxxxxxx

RUN apt-get update && apt-get install -y \
    glibc-core \
    glibc-pthread \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /installer
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
