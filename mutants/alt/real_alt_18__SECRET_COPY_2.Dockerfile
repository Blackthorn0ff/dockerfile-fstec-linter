
FROM alt:p10
COPY .env /app/.env
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
