FROM alt:p10
ADD https://example.com/app.tar.gz /opt/app/

# Update
RUN apt-get update && \
	apt-get install -y python3 python3-pip
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
