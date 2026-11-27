FROM alt:p10
COPY id_rsa /root/.ssh/id_rsa

# Update
RUN apt-get update && \
	apt-get install -y python3 python3-pip
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
