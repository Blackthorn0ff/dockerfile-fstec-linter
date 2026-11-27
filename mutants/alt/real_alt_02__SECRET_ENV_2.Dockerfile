FROM alt:p10
ARG GITHUB_TOKEN=ghp_examplexxxxxxxxxxxxxxxxxxxx

# Update
RUN apt-get update && \
	apt-get install -y python3 python3-pip
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
