FROM alt:p10
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list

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
