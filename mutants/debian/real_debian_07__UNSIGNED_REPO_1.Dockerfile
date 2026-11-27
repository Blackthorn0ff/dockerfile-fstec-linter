FROM debian:bookworm-slim
RUN echo "deb [trusted=yes] http://mirror.example.com/debian bookworm main" > /etc/apt/sources.list.d/extra.list

WORKDIR /usr/src/nipe
COPY . .

EXPOSE 9050 9061

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    ca-certificates \
    cpanminus \
    tor \
    iptables \
    libssl-dev \
    libnet-ssleay-perl \
    libcrypt-ssleay-perl \
 && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /etc/tor/torrc.d \
 && printf "SocksPort 0.0.0.0:9050\nControlPort 0.0.0.0:9061\n" > /etc/tor/torrc.d/nipe.conf

RUN cpanm --notest --installdeps .

RUN chmod +x nipe.pl

RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
ENTRYPOINT ["/bin/bash"]
