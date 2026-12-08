FROM ubuntu:22.04 AS build
ARG DEBIAN_FRONTEND=noninteractive
# Official Bot API and its TDLib submodule are pinned together.
ARG BOT_API_REV=5df614c91dab8662cfbb24a501ec89949fdcfebb
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git clang cmake gperf libssl-dev zlib1g-dev python3 make \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git init . && git remote add origin https://github.com/tdlib/telegram-bot-api.git \
    && git fetch --depth 1 origin "$BOT_API_REV" && git checkout --detach FETCH_HEAD \
    && git submodule update --init --recursive --depth 1
COPY bot-api/patch_upstream.py /tmp/patch_upstream.py
RUN python3 /tmp/patch_upstream.py /src
ARG BUILD_JOBS=4
RUN CC=clang CXX=clang++ cmake -S . -B build -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG" \
    && cmake --build build --target telegram-bot-api --parallel "$BUILD_JOBS" \
    && strip build/telegram-bot-api

FROM ubuntu:22.04
ARG DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates python3 libssl3 zlib1g libstdc++6 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/build/telegram-bot-api /usr/local/bin/telegram-bot-api
COPY --from=build /src/LICENSE_1_0.txt /usr/share/licenses/telegram-bot-api/LICENSE_1_0.txt
COPY --from=build /src/td/LICENSE_1_0.txt /usr/share/licenses/tdlib/LICENSE_1_0.txt
COPY bot-api/entrypoint.py /usr/local/bin/tgws-bot-api.py
WORKDIR /data
ENTRYPOINT ["python3", "/usr/local/bin/tgws-bot-api.py"]
