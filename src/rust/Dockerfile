FROM rust:1.90-bookworm AS build
COPY server.rs /tmp/server.rs
RUN rustc -O /tmp/server.rs -o /server
FROM debian:bookworm-slim
COPY --from=build /server /server
USER 10001:10001
EXPOSE 8080
CMD ["/server"]
