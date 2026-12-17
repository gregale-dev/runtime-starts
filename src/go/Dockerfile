FROM golang:1.26-bookworm AS build
COPY server.go /tmp/server.go
RUN CGO_ENABLED=0 go build -trimpath -o /server /tmp/server.go
FROM debian:bookworm-slim
COPY --from=build /server /server
USER 10001:10001
EXPOSE 8080
CMD ["/server"]
