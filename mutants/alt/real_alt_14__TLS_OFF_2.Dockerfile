FROM alt:p11
RUN wget --no-check-certificate -O /tmp/tool https://example.com/tool
LABEL maintainer "TAKANO Mitsuhiro <takano32@gmail.com>"

RUN apt-get update && apt-get dist-upgrade -y
RUN apt-get install -y git

ENV ORIGIN=https://github.com/gregkh/linux.git

RUN apt-get install -y make gcc bc bison flex gawk perl python3 \
    libssl-devel libelf-devel
RUN apt-get install -y diffutils findutils tar xz cpio zstd kmod rsync
# ALT's bash is built without the `time` keyword, so entrypoint.sh's
# `time make ...` needs the command.
RUN apt-get install -y time
RUN apt-get clean

COPY ./entrypoint.sh /
RUN chmod 755 /entrypoint.sh
EXPOSE 8000
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
ENTRYPOINT ["/entrypoint.sh"]
