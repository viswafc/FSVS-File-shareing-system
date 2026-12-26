# Multi-stage production build for FSVS (derived from Gokapi, AGPL-3.0)
FROM --platform=$BUILDPLATFORM golang:1.27.5-alpine AS builder
ARG TARGETOS
ARG TARGETARCH

WORKDIR /src
RUN apk add --no-cache git

COPY go.mod go.sum ./
RUN go mod download

COPY . .
RUN go generate ./... && \
    CGO_ENABLED=0 GOOS=${TARGETOS:-linux} GOARCH=${TARGETARCH:-amd64} go build \
      -ldflags="-s -w -X 'github.com/forceu/gokapi/internal/environment.IsDocker=true' -X 'github.com/forceu/gokapi/internal/environment.Builder=FSVS Docker Build'" \
      -o /out/gokapi \
      github.com/forceu/gokapi/cmd/gokapi

FROM alpine:3.23

RUN apk upgrade --no-cache && \
    apk add --no-cache tini ca-certificates tzdata wget && \
    addgroup -S -g 10001 fsvs && \
    adduser -S -u 10001 -G fsvs fsvs && \
    mkdir -p /app/data /app/config && \
    touch /app/.isdocker && \
    chown -R fsvs:fsvs /app

WORKDIR /app
COPY --from=builder --chown=fsvs:fsvs /out/gokapi /app/gokapi
COPY --from=builder --chown=fsvs:fsvs /src/LICENSE.md /app/LICENSE.md

USER fsvs:fsvs
EXPOSE 53842

VOLUME ["/app/data", "/app/config"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1:53842/login >/dev/null || exit 1

ENTRYPOINT ["/sbin/tini", "--"]
CMD ["/app/gokapi"]
