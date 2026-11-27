FROM alt:p10
RUN echo "rpm http://mirror.example.com/alt p10/branch/x86_64 classic" > /etc/apt/sources.list.d/extra.list

# Update
RUN apt-get update && \
	apt-get install -y python3 python3-pip
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
