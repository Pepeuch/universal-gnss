# syntax=docker/dockerfile:1

ARG ROS_DISTRO=lyrical
FROM ros:kilted-ros-base AS ros-kilted

FROM ros:lyrical-ros-base@sha256:2c189bf7c3778598c7e3146caaad8a5bef6c68a35994656ba1374248e8bab65f AS ros-lyrical
# BEGIN Lyrical snapshot — mirrored from docker/ros/lyrical-snapshot.sh
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN set -euo pipefail; \
    test "$ROS_DISTRO" = lyrical; \
    snapshot=http://snapshots.ros.org/lyrical/2026-10-05/ubuntu; \
    key=/usr/share/keyrings/ros-lyrical-snapshot.asc; \
    curl --proto '=https' --proto-redir '=https' -fsSL   'https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA' -o "$key"; \
    fingerprint="$(gpg --batch --show-keys --with-colons "$key" | awk -F: '$1 == "fpr" && !seen { print $10; seen=1 }')"; \
    test "$fingerprint" = 4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA; \
    rm -f /etc/apt/sources.list.d/ros2.sources; \
    printf '%s\n' 'Types: deb' "URIs: $snapshot" 'Suites: resolute' 'Components: main' "Signed-By: $key"   > /etc/apt/sources.list.d/ros2-snapshot.sources; \
    apt-get update -o APT::Update::Error-Mode=any; \
    ros_sites="$(apt-get indextargets --format '$(SITE)' 'Identifier: Packages' | sort -u | awk '/ros2?[.]org/')"; \
    test "$ros_sites" = "$snapshot"
# END Lyrical snapshot

FROM ros-${ROS_DISTRO} AS builder

ARG ROS_DISTRO
ARG APP_UID=1000
ARG APP_GID=1000

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    libssl-dev \
    python3-colcon-common-extensions \
    ros-${ROS_DISTRO}-builtin-interfaces \
    ros-${ROS_DISTRO}-diagnostic-msgs \
    ros-${ROS_DISTRO}-launch \
    ros-${ROS_DISTRO}-launch-ros \
    ros-${ROS_DISTRO}-rclcpp \
    ros-${ROS_DISTRO}-rmw-cyclonedds-cpp \
    ros-${ROS_DISTRO}-rosidl-default-generators \
    ros-${ROS_DISTRO}-rosidl-default-runtime \
    ros-${ROS_DISTRO}-sensor-msgs \
    ros-${ROS_DISTRO}-std-srvs \
    ros-${ROS_DISTRO}-service-msgs \
    ros-${ROS_DISTRO}-std-msgs \
    ros-${ROS_DISTRO}-geometry-msgs \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
RUN chown "${APP_UID}:${APP_GID}" /workspace
COPY --chown=${APP_UID}:${APP_GID} . /workspace/src/universal_gnss

USER ${APP_UID}:${APP_GID}
ENV HOME=/tmp

RUN source /opt/ros/${ROS_DISTRO}/setup.bash \
 && colcon build --merge-install \
      --base-paths \
        src/universal_gnss/universal_gnss_msgs \
        src/universal_gnss/adapters/ros2/gnss_ros2 \
      --packages-select universal_gnss_msgs universal_gnss_ros2 \
      --cmake-args -DCMAKE_BUILD_TYPE=Release

USER root
RUN rm -rf /workspace/build /workspace/log /workspace/src

FROM ros-${ROS_DISTRO} AS runtime

ARG ROS_DISTRO
ARG VERSION=dev
# Supply a source revision for release/CI builds. It is deliberately empty for
# ad-hoc builds rather than claiming an unavailable revision.
ARG REVISION
ARG DESCRIPTION="Universal GNSS ROS 2 production container"
ARG SOURCE=https://github.com/Pepeuch/universal-gnss
# Supply the source commit's RFC 3339 timestamp for release/CI builds. It is
# deliberately empty for ad-hoc builds rather than inventing a build time.
ARG CREATED
ARG APP_UID=1000
ARG APP_GID=1000

LABEL org.opencontainers.image.title="Universal GNSS ROS 2" \
      org.opencontainers.image.description="${DESCRIPTION}" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.source="${SOURCE}" \
      org.opencontainers.image.created="${CREATED}"

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    ca-certificates \
    procps \
    tini \
    ros-${ROS_DISTRO}-builtin-interfaces \
    ros-${ROS_DISTRO}-diagnostic-msgs \
    ros-${ROS_DISTRO}-launch \
    ros-${ROS_DISTRO}-launch-ros \
    ros-${ROS_DISTRO}-rclpy \
    ros-${ROS_DISTRO}-rclcpp \
    ros-${ROS_DISTRO}-rmw-cyclonedds-cpp \
    ros-${ROS_DISTRO}-rosidl-default-runtime \
    ros-${ROS_DISTRO}-sensor-msgs \
    ros-${ROS_DISTRO}-std-srvs \
    ros-${ROS_DISTRO}-service-msgs \
    ros-${ROS_DISTRO}-std-msgs \
    ros-${ROS_DISTRO}-geometry-msgs \
 && if apt-cache show libssl3 > /dev/null 2>&1; then apt-get install -y --no-install-recommends libssl3; else apt-get install -y --no-install-recommends libssl3t64; fi \
 && rm -rf /var/lib/apt/lists/* \
 && install --directory --owner=${APP_UID} --group=${APP_GID} \
    /var/log/universal_gnss \
    /var/lib/universal_gnss/export \
 && test -e "/opt/ros/${ROS_DISTRO}/lib/librmw_cyclonedds_cpp.so" \
 && source "/opt/ros/${ROS_DISTRO}/setup.bash" \
 && RMW_IMPLEMENTATION=rmw_cyclonedds_cpp ros2 --help > /dev/null

COPY --from=builder /workspace/install /opt/universal_gnss/install
COPY docker/entrypoint.sh /usr/local/bin/universal-gnss-entrypoint
COPY docker/healthcheck.sh /usr/local/bin/universal-gnss-healthcheck
COPY docker/healthcheck.py /usr/local/libexec/universal-gnss-healthcheck.py
COPY scripts/collect_support_snapshot.py /usr/local/bin/universal-gnss-support-snapshot

RUN chmod 0755 \
    /usr/local/bin/universal-gnss-entrypoint \
    /usr/local/bin/universal-gnss-healthcheck \
    /usr/local/libexec/universal-gnss-healthcheck.py \
    /usr/local/bin/universal-gnss-support-snapshot

ENV ROS_DISTRO=${ROS_DISTRO} \
    HOME=/tmp \
    ROS_LOG_DIR=/var/log/universal_gnss \
    UNIVERSAL_GNSS_EXPORT_DIR=/var/lib/universal_gnss/export \
    RCUTILS_COLORIZED_OUTPUT=0 \
    RCUTILS_CONSOLE_OUTPUT_FORMAT="timestamp={time} severity={severity} logger={name} message={message}" \
    UNIVERSAL_GNSS_VERSION=${VERSION} \
    UNIVERSAL_GNSS_REVISION=${REVISION} \
    UNIVERSAL_GNSS_PARAMETERS_FILE=/etc/universal_gnss/parameters.yaml

WORKDIR /opt/universal_gnss
USER ${APP_UID}:${APP_GID}

STOPSIGNAL SIGINT

# This verifies bounded ROS service responsiveness for both enabled components.
# It does not assert receiver transport, observation freshness, NTRIP, RTCM, or RTK health.
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["/usr/local/bin/universal-gnss-healthcheck", "--timeout", "2"]

ENTRYPOINT ["/usr/bin/tini", "-g", "--", "/usr/local/bin/universal-gnss-entrypoint"]
