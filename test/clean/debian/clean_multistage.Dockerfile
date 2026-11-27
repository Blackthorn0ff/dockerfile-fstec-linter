FROM golang:1.22 AS build
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 go build -o /app ./...

FROM debian:12
LABEL vendor="Example" version="1.0.0"
COPY --from=build /app /app
RUN useradd -r appuser
USER appuser
HEALTHCHECK CMD ["true"]
ENTRYPOINT ["/app"]
