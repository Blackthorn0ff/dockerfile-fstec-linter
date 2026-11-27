
FROM alt:p10
ARG GITHUB_TOKEN=ghp_examplexxxxxxxxxxxxxxxxxxxx
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
