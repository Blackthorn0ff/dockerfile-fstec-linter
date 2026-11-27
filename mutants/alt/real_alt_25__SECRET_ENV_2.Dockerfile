FROM alt:p10
ARG GITHUB_TOKEN=ghp_examplexxxxxxxxxxxxxxxxxxxx

RUN apt-get update && apt-get install -y \
    libX11 \
    libXext \
    libXrender \
    libXtst \
    libXi \
    libfreetype \
    fontconfig \
    fonts-ttf-dejavu \
    libwebkit2gtk \
    libgtk+2 \
    xterm mc shared-mime-info \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /installer
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
