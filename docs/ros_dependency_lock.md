# Lyrical ROS dependency lock

Lyrical CI, the development container, and both production Docker stages select
`ros:lyrical-ros-base@sha256:2c189bf7c3778598c7e3146caaad8a5bef6c68a35994656ba1374248e8bab65f`
and the dated ROS repository
`http://snapshots.ros.org/lyrical/2026-10-05/ubuntu`. The image digest is a
multi-platform index containing linux/amd64 and linux/arm64. The production
builder and runtime inherit the same selected base stage. Kilted continues to
select `ros:kilted-ros-base` and its existing repository.

This prevents partial upgrades of ROS libraries from mixing the September base
with current ROS binaries. The pinned validation dependencies remain:

| Package | Exact amd64 Debian version |
| --- | --- |
| `ros-lyrical-mavros` | `2.16.0-1resolute.20260928.093732` |
| `ros-lyrical-libmavconn` | `2.16.0-1resolute.20260928.090729` |
| `ros-lyrical-mavros-msgs` | `2.16.0-1resolute.20260928.090809` |
| `ros-lyrical-mavlink` | `2026.9.9-1resolute.20260909.091024` |

The adapter still requires `find_package(mavros 2.16.0 EXACT REQUIRED)`.
Availability of a newer ROS binary does not qualify an adapter migration.

## Authentication and source isolation

[`docker/ros/lyrical-snapshot.sh`](../docker/ros/lyrical-snapshot.sh) is the
canonical bootstrap. It retrieves the dedicated snapshot public key over
verified HTTPS, restricts redirects to HTTPS, and checks its primary fingerprint:
`4B63CF8FDE49746E98FA01DDAD19BAB3CBF125EA`. The resulting APT source uses that
key through `Signed-By`; normal signature/hash/expiry checks remain enabled.
There is no unauthenticated or mobile-repository fallback.

The snapshot endpoint currently has a TLS hostname mismatch. Use its HTTP
endpoint with APT signature authentication; do not add `curl -k`, disable TLS
verification, or mark the source trusted. APT authenticates the signed index
and package hashes independently of the transport.

The bootstrap unlinks the base image's mobile `ros2.sources` symlink rather
than overwriting its package-managed target. It creates a separate snapshot
source, requires a successful index update, and rejects effective ROS indexes
from a mobile/testing repository or another snapshot. Ubuntu sources stay in
place. Additional ROS source aliases cause a build failure instead of silently
participating in dependency resolution.

The same shell body is mirrored inline in the production, development and
validation Dockerfiles. This preserves the dependency-only validation image's
no COPY/ADD/no project source contract and keeps generated Docker distributions
self-contained. `tools/branches/tests/test_ros_snapshot.py` requires exact
bootstrap equivalence, the same base digest, both production stages, unchanged
Kilted selection and fail-closed key/index handling. The ROS workflow invokes
the canonical script before installing additional dependencies.

## Updating the lock

1. Work on a dedicated branch. Choose an explicitly dated snapshot from
   [the ROS snapshot index](http://snapshots.ros.org/lyrical/). Inspect its signed
   package metadata and download availability for the target architectures.
   Do not use a moving `latest` source or assume that a dated index has retained
   a required artifact.
2. Select a matching ROS image index digest. Check its platform manifests and
   installed ROS versions; ensure that installs do not retain a newer incompatible
   package from the image. Verify `rcl`/`rclcpp` together by building and linking,
   rather than comparing their unrelated version numbers numerically.
3. Update the date in the canonical bootstrap and its three inline copies.
   Update the image digest in the three Dockerfiles and ROS workflow, and update
   the expected lock values in provisioning tests. Keep the MIRROR body exact;
   the regression test checks normalized shell lines. If the snapshot key changes,
   verify the new primary fingerprint through a trusted independent source before
   changing it; never accept an arbitrary downloaded key.
4. Check every existing exact MAVROS/MAVLink pin against the new snapshot. Keep
   `2.16.0 EXACT` unless an adapter compatibility migration is explicitly reviewed
   and tested. If required artifacts are absent, select a suitable snapshot or
   retain authenticated artifacts in a maintained mirror. Do not remove pins or
   add a mobile fallback to make installation succeed.
5. Run generator/CI policy tests, clean ROS build/tests as the normal project
   user, production image build and all runtime-contract checks, all four Lyrical
   distribution combinations, and the fresh installed consumer including negative
   controls. Check the Kilted path, YAML/shell syntax and `git diff --check`.
   Recheck effective APT indexes and installed package versions in the produced
   environments, including builder and runtime. All existing CI gates remain
   mandatory. No hardware run is required for this dependency-lock change.
6. Record the source revision, image digest, snapshot, resolved packages and
   validation results with release provenance/SBOM. Promote a new lock only after
   review. Security updates require an explicit lock refresh and the same checks.

## Reproducibility limits

**Ubuntu dependencies remain mobile.** The ROS snapshot does not freeze
`archive.ubuntu.com`, security updates, compiler/system libraries, Python tools,
or the LLVM repository used by the devcontainer. It does not provide complete
byte-for-byte rebuild reproducibility. That stronger guarantee requires Ubuntu
snapshots or retained dependency images/artifacts by digest, plus recorded package
inventories and build provenance. Kilted retains its pre-existing mobile ROS base
and package source.

The devcontainer's existing MAVROS source commit remains pinned to 2.16.0, while
its separate MAVLink GBP source branch remains moving. This change locks its
Lyrical ROS base and APT resolution; it does not claim a fully frozen development
source toolchain. The production image does not include MAVROS. The isolated CI
image uses the four exact binary pins above and does not clone these sources.

For the reproduced failure and the original proposal, see
[the PR #61 diagnostic](analysis/CI_LYRICAL_PR61.md).
