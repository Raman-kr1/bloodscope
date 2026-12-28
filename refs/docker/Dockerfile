FROM debian:trixie-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends sd coreutils python3 b3sum ca-certificates >/dev/null
# the fd release bfd says it follows
ADD --checksum=sha256:4b144f38bd7352cd4c95020b58e8e575476e60edcdf1dc5e0733e3d01efba6dd https://github.com/sharkdp/fd/releases/download/v10.5.2/fd-v10.5.2-aarch64-unknown-linux-gnu.tar.gz /fd-arm64.tar.gz
ADD --checksum=sha256:985e24041e9ef6e9a38e9e088743405dde23d7220aa96740f091862167d9ff28 https://github.com/sharkdp/fd/releases/download/v10.5.2/fd-v10.5.2-x86_64-unknown-linux-gnu.tar.gz /fd-amd64.tar.gz
RUN tar -xzf /fd-$(dpkg --print-architecture).tar.gz -C /opt && ln -s /opt/fd-*/fd /usr/local/bin/fd
