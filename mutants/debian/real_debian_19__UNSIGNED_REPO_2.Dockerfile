FROM golang:1.25 AS build
WORKDIR /build
COPY go.mod go.sum ./
RUN \
  --mount=type=cache,target=/go/pkg/mod \
  go mod download
COPY . .
RUN \
  --mount=type=cache,target=/go/pkg/mod \
  --mount=type=cache,target=/root/.cache/go-build \
  CGO_ENABLED=0 go build

FROM debian:13-slim
RUN apt-get install -y --allow-unauthenticated example-package
COPY --from=build /build/slu /usr/local/bin/slu
RUN useradd -m -u 10001 seeduser || adduser -D -u 10001 seeduser
USER seeduser
