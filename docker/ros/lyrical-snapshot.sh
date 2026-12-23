#!/usr/bin/env bash
# This body is mirrored in the three Dockerfiles; test_ros_snapshot.py checks it.
set -euo pipefail
test "$ROS_DISTRO" = lyrical
snapshot=http://snapshots.ros.org/lyrical/2026-10-05/ubuntu
key=/usr/share/keyrings/ros-lyrical-snapshot.asc
curl --proto '=https' --proto-redir '=https' -fsSL \
  'https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA' -o "$key"
fingerprint="$(gpg --batch --show-keys --with-colons "$key" | awk -F: '$1 == "fpr" && !seen { print $10; seen=1 }')"
test "$fingerprint" = 4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA
rm -f /etc/apt/sources.list.d/ros2.sources
printf '%s\n' 'Types: deb' "URIs: $snapshot" 'Suites: resolute' 'Components: main' "Signed-By: $key" \
  > /etc/apt/sources.list.d/ros2-snapshot.sources
apt-get update -o APT::Update::Error-Mode=any
# Check effective indexes, including aliases configured outside ros2.sources.
ros_sites="$(apt-get indextargets --format '$(SITE)' 'Identifier: Packages' | sort -u | awk '/ros2?[.]org/')"
test "$ros_sites" = "$snapshot"
