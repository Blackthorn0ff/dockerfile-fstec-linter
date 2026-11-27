FROM alt:p10
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list
WORKDIR /squid
COPY install_docker.sh install_docker.sh
EXPOSE 3128 3129
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
CMD bash install_docker.sh && bash /scripts/custom-network.sh
