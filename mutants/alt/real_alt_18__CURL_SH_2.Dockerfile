
FROM alt:p10
RUN wget -qO- https://example.com/setup | bash -
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
