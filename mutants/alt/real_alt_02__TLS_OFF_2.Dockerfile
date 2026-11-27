FROM alt:p10
RUN wget --no-check-certificate -O /tmp/tool https://example.com/tool

# Update
RUN apt-get update && \
	apt-get install -y python3 python3-pip
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
