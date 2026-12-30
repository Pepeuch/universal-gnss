<p align="center">
<img src="docs/UG_logo.png" height="400">

<p align="center">
<a href="https://www.u-blox.com/"><img src="assets/logo/ublox_white.png" height="60"></a>
<a href="https://www.unicorecomm.com/"><img src="assets/logo/unicore_white.png" height="60"></a>
<a href="https://www.quectel.com/"><img src="assets/logo/quectel_white.png" height="60"></a>
<a href="https://septentrio.com/"><img src="assets/logo/septentrio_white.png" height="60"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/License-LGPL%203.0-blue">
  <img src="https://img.shields.io/github/v/tag/Pepeuch/universal-gnss?label=Version&sort=semver&include_prereleases">
  <img src="https://img.shields.io/badge/ROS2-Kilted%20Validated-brightgreen">
  <img src="https://img.shields.io/badge/Lyrical%20Validated-brightgreen">
    <a href="https://mowgli.garden/">
    <img src="https://img.shields.io/badge/MowgliNext-Downstream%20Field%20Validation-orange">
  </a>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/NMEA-Supported-brightgreen">
  <img src="https://img.shields.io/badge/NTRIP-Supported-brightgreen">
  <img src="https://img.shields.io/badge/RTCM3-Supported-brightgreen">
  <img src="https://img.shields.io/badge/U--Blox-Validated-success">
  <img src="https://img.shields.io/badge/Unicore-Validated-success">
  <img src="https://img.shields.io/badge/Quectel-Planned-yellow">
  <img src="https://img.shields.io/badge/Septentrio-Planned-yellow">
    <a href="https://pepeuch.github.io/universal-gnss/flasher.html">
    <img src="https://img.shields.io/badge/ESP32-Web%20Flasher-orange" alt="ESP32 Web Flasher">
  </a>
</p>
# Universal GNSS

Universal GNSS is a modular GNSS/RTK runtime stack designed for ROS 2, embedded systems, and RTK base stations.

The goal is to provide a vendor-agnostic GNSS layer capable of parsing, normalizing, configuring, and exposing GNSS data from multiple receiver families through a common runtime model.

The [ESP32 ALPHA Web Flasher](https://pepeuch.github.io/universal-gnss/flasher.html)
selects published branch builds with their exact source SHA. S3 Gateway has explicit
HTTPS and HTTP variants; C3 Rover remains supported. HTTPS creates a unique local TLS
identity at first boot and retains valid identities. The blank-install correction is
[locally qualified for first-install and preserving updates](docs/analysis/ESP32_S3_FRESH_INSTALL.md);
its source is integrated in main. The new [ESP-NOW RTCM filter](embedded/esp32/ESPNOW_RTCM_FILTER.md)
exposes linked MSM groups with a common cadence. [Bounded A–E field tests](embedded/esp32/ESPNOW_RTCM_FILTER_FIELD_20261230.md)
pass for S3 NTRIP relay to C3 USB; other physical scopes remain unqualified.
HTTP is an explicit unencrypted LAN choice, never an HTTPS fallback. See the
[publication and first-install guide](docs/flasher/ALPHA.md).

## Local source distributions

The [offline source generator](tools/branches/README.md) produces autonomous
ROS2 Kilted/Lyrical source trees, with optional MAVROS and Docker packaging. It
keeps existing source paths and public contracts, computes transitive component
dependencies and verifies the output against an identified Git commit. This is
local tooling; no specialized branch or release is published by generation.
The [distribution CI guide](tools/branches/CI.md) describes read-only validation,
local test results and the separately gated future publication design.

## Repository refactor status

The nine software component relocations are technically complete: 310 files,
with two audited internal CMake path adaptations and unchanged public contracts.
The lot 12 documentation consolidation aligns the active guides; its review and
integration remain pending. A dedicated global CI qualification campaign for
the refactored repository still needs to run. Earlier component PR checks and
local audit results do not declare that campaign complete.

Promotion from `dev` to `main` is not authorized at this stage. Structural
completion does not change the UG functional version, qualification counters
or publication status. Independent technical debts and future backends remain
tracked separately in the [repository plan](TODO_REPO_REFACTOR.md).

The current organization is:

| Location | Responsibility |
| --- | --- |
| `core/` | Common model, driver, transport, NTRIP and native runtime |
| `protocols/` | GNSS protocol parsing and framing |
| `adapters/ros2/` | ROS2 runtime package, launch and configuration |
| `adapters/mavros/` | Optional MAVROS adapter/plugin |
| `tools/` | GNSS library/CLI under `gnss_tools/`; development generator under `branches/` |
| `docker/`, root `Dockerfile` | Existing production packaging and operator configuration |
| `scripts/` | Maintenance, support and validation |
| `testdata/` | Shared fixtures; component tests remain colocated |
| `universal_gnss_msgs/` | Independent public ROSIDL package, deliberately kept at the root |

Docker inputs, scripts and fixtures stay at these locations; another move is
not a prerequisite for closure. ESP32 BASE/RELAY/ROVER and ESP-NOW LR, ROS2 Humble
and BlueOS remain future integration/distribution work, not implemented backends
of this refactor.

## Current Project Status

Current prerelease: **`v0.7.4-rc6`**, source
`d02e23f17d34e58f75f4c7a7f72f8d34ea766bfa`.

Maintainer-selected stable target: **`v0.7.4`**, successor to rc6; integration
and publication are being prepared on **main**. The stable tag and artifacts
have not been published. See the [release notes](docs/releases/v0.7.4.md),
[publication procedure](docs/releases/v0.7.4-publication.md) and
[v0.7/v0.8 version policy](docs/releases/versioning.md).
The [2026-11-08 passive mowing report](docs/validation/2026-11-08-rc6-passive-mowing.md)
records native Lyrical/arm64 GNSS, correction continuity and natural RTK recovery
on its exact production baseline. It does not close incarnation rejection,
receiver persistence or registry-attestation acceptance by inference.

<!-- UGA_STATUS_BEGIN -->
### Current Release Progress — v0.6 → v0.7

**61 / 65** release-scoped tasks complete (93.85%), **4** not started.

Calculation: equal-weight checked tasks in the v0.7 Docker/deployment, lifecycle, device, configuration, health, networking, validation, and documentation sections of `TODO.md`. The later non-ROS API surface and v0.8 BlueOS scope are excluded; PARTIAL/BLOCKED receive no fractional credit. New mandatory v0.7 work may increase this denominator.

### Project Roadmap Progress

Current identified project work: **88 / 194** complete (45.36%), **106** not started.

Calculation: every current TODO checklist item has equal weight; only checked items count as complete. The `UG-PLAN` register is reported separately as **1 COMPLETE**, **3 PARTIAL**, **0 BLOCKED**, and **2 NOT_STARTED**. PARTIAL/BLOCKED phases receive no fractional credit. This indicator includes implementation planning; it does not alter the 205-item UGA metric below.

### UGA Quality / Audit Progress

![Generated UGA backlog status](docs/status/uga_backlog.svg)

Baseline: **205** audited items. Unchecked worklist entries: **172**. Checked or intentionally removed: **33**.

The 33 accounted entries are 21 checked findings, 4 implemented findings intentionally removed from the worklist, and 8 intentionally removed duplicates; they are not a claim of 33 implemented findings.

Generated from [`docs/status/uga_backlog.json`](docs/status/uga_backlog.json). Update with `python3 scripts/update_backlog_status.py`; verify CI/local state with `python3 scripts/update_backlog_status.py --check`.

<!-- UGA_STATUS_END -->

Deployment progress is tracked separately from the UGA baseline above. Historical
`UG-PLAN-005` Phase A evidence at its recorded September baselines proves
Kilted/Lyrical amd64 runtime, arm64 BuildKit/QEMU packaging,
same-host DDS, and live u-blox/Unicore GNSS, NTRIP, RTCM, and UM982 USB-loss
recovery behavior. Native Kilted arm64 build/runtime and live UM982 serial
ingestion are also proven on a physical Raspberry Pi. The corresponding recorded image is
validated independently on the real robot with a sole u-blox grant, live
fix/NTRIP/RTCM correction flow, clean stop, and exact legacy restoration.
External-LAN DDS is validated in both physical directions with explicit
bridge/unicast locators and different-domain non-delivery; unmodified bridge
multicast failed and is not claimed. The robot lifecycle matrix also proves
clean start/stop, unexpected main-process policy recovery, daemon restart, host
reboot/autostart, and deterministic external-config reuse with fresh GNSS
health. The September Kilted campaign separately proved receiver-child policy
recovery and the bounded receiver/publication rate mismatches; it is not an
rc6 transport-incarnation cutoff proof. Operator `docker kill` remained
stopped and is not treated as a process crash.
The [rc6 Lyrical/arm64 mower campaign](docs/validation/2026-11-08-rc6-passive-mowing.md)
now supplies bounded native production evidence on a different, explicitly
recorded baseline. It does not retroactively extend the older Kilted matrices.
Broader downstream qualification, BlueOS, API, and WebUI remain pending.

Current project state includes:

- Auto Discovery v2 plus `ReceiverNode` auto-discovery wiring
- Auto Configuration dry-run planning and operator-driven apply for supported
  families
- `ReceiverNode`, `NtripNode`, and `ReplayNode`
- parser counters plus malformed/rejected diagnostic visibility in ROS2
- position-payload freshness diagnostics that separate transport activity,
  accepted observation identity, receiver-native epoch progression, and exact
  coordinate changes without treating stationary identical fixes as a fault
- live RTCM forwarding from `NtripNode` into `ReceiverNode`
- portable RTCM MSM correction-stream summary observability through the shared
  semantic monitor/tools surface
- ROS2 RTCM semantic diagnostics for base-station ARP, `1230`, and MSM summary
- additive portable dual-antenna baseline runtime/ROS2 surface:
  - capabilities:
    `dual_antenna_baseline`, `baseline_azimuth`, `baseline_pitch`,
    `baseline_length`, `baseline_solution_status`
  - runtime / `GnssStatus` fields:
    `dual_antenna_baseline`, `baseline_azimuth_deg`,
    `baseline_pitch_deg`, `baseline_length_m`,
    `baseline_solution_status`
  - compatibility fields:
    `heading_deg` and `dual_antenna_heading` remain during `v0.6.x`
- u-blox persistent FLASH configuration and output-port selection
- model-aware Unicore signal-group planning/profile selection with:
  - safe unknown-model fallback that skips `CONFIG SIGNALGROUP`
  - documented UM982 dual-antenna baseline gating
  - documented UM980 / UB9A0 single-antenna signal-group validation
  - explicit known non-baseline model selection for UM960 / UM981 without
    guessing undocumented signal-group mappings
- model-aware Unicore rover dynamic mode selection with:
  - `MODE ROVER UAV` for `UM980`
  - `MODE ROVER SURVEY MOW` for mower-oriented rover models `UM960`, `UM982`,
    and `UB9A0`
  - safe `MODE ROVER` fallback when the model is unknown or the portable layer
    has no documented support
  - explicit `uav`, `survey_mow`, or `rover` overrides, with existing firmware
    warnings retained when Survey Mow requires an unverified receiver build
- Unicore rover correction-age defaults of `RTK 120 s` and `DGPS 300 s`, with
  optional validated plan/apply overrides and unchanged `RTK RELIABILITY 3 1`
- Unicore binary `N4` regression coverage for valid unknown-frame accounting,
  malformed/rejected decode handling, and ASCII/Binary portable-field
  consistency on shared `PVTSLN*` mappings
- UM982 / Unicore runtime field validation through downstream MowgliNext use
- decimal-degree latitude/longitude outputs preserving at least 9 decimal
  places

Current release guidance:

- live receiver writes do not occur unless `gnss_config_apply` is given
  explicit `--confirm` or `--yes`
- Unicore persistent apply is a normal confirmed profile apply followed by
  `SAVECONFIG`; it does not issue `FRESET` and retains manual rollback
  expectations
- Unicore `gnss_profile_preview`, `gnss_config_plan`, and `gnss_config_apply`
  accept an optional `--model` selector; when the model is unknown, the safe
  fallback skips `CONFIG SIGNALGROUP` and leaves the receiver's current
  signal-group configuration unchanged
- the Unicore rover helper defaults `UM980` to `MODE ROVER UAV`, defaults
  `UM960`, `UM982`, and `UB9A0` to `MODE ROVER SURVEY MOW`, and keeps unknown
  models on `MODE ROVER`; explicit mode overrides win over those defaults
- Unicore runtime output commands now follow the documented current-port form
  `MESSAGE <rate>` or `MESSAGE ONCHANGED`; the old `LOG ... ONTIME` form is no
  longer generated by the portable Unicore profiles
- Unicore live apply now treats `CONFIG SIGNALGROUP` as a dedicated runtime
  step: it queries the current value first, skips the command when the receiver
  already reports the requested group, and requeries it after the apply step
  before continuing the rest of the profile
- Unicore `--rate-hz` planning currently retimes `BESTNAVA` only; exact
  documented `5 Hz` and `10 Hz` requests are preserved, while unsupported
  requests such as `7 Hz` are normalized to the nearest documented Unicore
  rate with a warning instead of emitting a period such as `0.143`
- Unicore `factory_reset` live execution now uses the same reconnect / active
  probe recovery workflow, but it remains destructive and expert-only rather
  than a normal GUI recovery path
- stable `/dev/serial/by-id/*` paths are recommended over transient
  `/dev/ttyACM*` and `/dev/ttyUSB*` names whenever they exist
- UM982 runtime-only live apply should use an operator timeout around
  `--timeout-ms 5000`
- MowgliNext is treated as downstream field validation; GUI/install issues do
  not belong in the Universal GNSS core backlog unless they expose a missing
  portable feature or a bug in this repository

## Portable Receiver Profiles

The current portable receiver-configuration surface is:

- `runtime_only`
  - do not change receiver configuration
  - only open the receiver and parse its current output
- `rover_high_precision`
  - configure a conservative high-precision rover/runtime output profile
- `rover_high_precision_debug`
  - extend `rover_high_precision` with extra satellite / RF / hardware /
    correction diagnostics where supported
- `factory_reset`
  - model a receiver factory-reset workflow where the vendor support is known
  - requires explicit reconnect/recovery handling before normal profile apply resumes

Legacy aliases are still accepted by the current CLIs:

- `rover` -> `rover_high_precision`
- `diagnostics` -> `rover_high_precision_debug`

Current receiver-family support:

- Unicore
  - `runtime_only`
  - `rover_high_precision`
  - `rover_high_precision_debug`
  - `factory_reset` planning/preview/live recovery apply
  - model-aware signal-group planning:
    - `UM960` and `UM981` are known non-baseline models and stay conservative
      when signal-group mappings are undocumented
    - `UM982` may emit the documented dual-antenna rover selection
      `CONFIG SIGNALGROUP 3 6`
    - `UM980` and `UB9A0` expose documented explicit signal-group selections
      but do not auto-enable dual-antenna baseline groups
    - unknown/unconfirmed models skip `CONFIG SIGNALGROUP` and warn instead of
      guessing
- u-blox
  - `runtime_only`
  - `rover_high_precision`
  - `rover_high_precision_debug`
  - `factory_reset` currently reported as unsupported by the portable planner
- generic NMEA
  - `runtime_only` only
  - read-side RTK status can be inferred from standard `GGA fix_quality`

Safety note:

- receiver factory reset may change the active baud rate
- the current Unicore `FRESET` path returns the receiver to `115200 bps`
- the current Unicore recovery workflow uses an active `VERSIONA` query plus
  explicit `CONFIG COM1 <target-baud> 8 n 1` recovery before continuing the
  profile
- the recovery window permits up to 60 seconds for the receiver to reopen and
  answer `VERSIONA` at the factory-default `115200 bps`
- persistent apply is separate: it applies and verifies the normal profile,
  then emits `SAVECONFIG` without `FRESET`
- the current Unicore `factory_reset` path is destructive and should not be
  treated as a routine runtime recovery mechanism

Universal GNSS currently exposes this receiver-profile surface through:

- the module-level planner/profile API in `gnss_driver`
- the standalone `gnss_profile_preview`, `gnss_config_plan`, and
  `gnss_config_apply` CLIs
- downstream integration hooks for ROS2 nodes, launch files, and later
  project-specific onboarding or UI layers

## Goals

- Provide a portable GNSS core independent from ROS 2.
- Normalize GNSS runtime state across vendors.
- Support NMEA, RTCM3, u-blox UBX, Unicore, Quectel, and other protocols progressively.
- Expose consistent ROS 2 topics, services, and diagnostics.
- Support RTK rover and RTK base workflows.
- Keep parser, driver, transport, NTRIP, and ROS 2 layers separated.

## Non-goals

- Supporting every GNSS vendor message from day one.
- Replacing vendor tools for firmware updates.
- Mixing ROS 2 code into the portable parser core.

## Architecture

Current implemented layers:

- `gnss_core` (sources: [core/gnss_core/](core/gnss_core/CMakeLists.txt))
  - portable C++ runtime model
  - runtime aggregation of partial normalized updates
  - fix / RTK enums
  - capability and value flag system
  - canonical dual-antenna baseline fields plus `v0.6.x` heading compatibility
  - no ROS 2 dependency
- `gnss_protocols` (sources: [protocols/gnss_protocols/](protocols/gnss_protocols/CMakeLists.txt))
  - portable framing and checksum helpers
  - NMEA semantic parsing: `GGA`, `RMC`, `GSA`, `GSV`, `GST`, `VTG`, `ZDA`
  - standard `GGA fix_quality` -> normalized `rtk_mode` mapping for generic
    runtime-only receivers
  - UBX semantic parsing: `NAV-STATUS`, `NAV-PVT`, `NAV-DOP`, `NAV-SAT`,
    `MON-HW`, `MON-HW2`, `MON-RF`, `RXM-RTCM`, `ACK/NAK`
  - Unicore ASCII semantic parsing: `PVTSLNA`, `BESTNAVA`, `RTKSTATUSA`,
    `RTCMSTATUSA`, `SATSINFOA`, `BESTSATA`, `JAMSTATUSA`, `FREQJAMSTATUSA`,
    `HWSTATUSA`, `AGCA`
  - Unicore binary `N4` semantic parsing: `BESTNAVB`, `PVTSLNB`
  - RTCM3 framing, CRC24Q, message-type extraction/classification, and
    semantic decode for `1005` / `1006` base position, `1007` / `1008` station
    antenna metadata, `1230`, and portable MSM header/summary observability
- `gnss_driver` (sources: [core/gnss_driver/](core/gnss_driver/CMakeLists.txt))
  - receiver profile declarations
  - protocol support and feature flags
  - lightweight stream-family detection and auto-discovery
  - discovery-aware planner/report layer for portable receiver configuration
- `gnss_transport` (sources: [core/gnss_transport/](core/gnss_transport/CMakeLists.txt))
  - portable byte source / sink interfaces
  - memory-backed test / replay transport
  - Linux POSIX serial transport
  - transport metrics and buffer helpers
- `gnss_ntrip` (sources: [core/gnss_ntrip/](core/gnss_ntrip/CMakeLists.txt))
  - portable NTRIP config types
  - request and auth header generation
  - GGA injection policy types
  - connection metrics models
  - synchronous live client foundation and caster-monitor support
- `gnss_runtime` (sources: [core/gnss_runtime/](core/gnss_runtime/CMakeLists.txt))
  - native receiver supervision and Linux serial integration
  - Linux `universal_gnss_supervisor` executable
  - intentionally excluded from the ROS2 source distributions
- `gnss_tools` (sources: [tools/gnss_tools/](tools/gnss_tools/CMakeLists.txt))
  - `rtcm_inspect` CLI for RTCM-only frame inspection
  - `gnss_inspect` CLI for structural mixed-stream frame inspection
  - `gnss_replay` CLI for semantic offline runtime replay
  - `gnss_compare` CLI for deterministic comparison of two offline GNSS logs
  - `gnss_profile_preview` CLI for offline receiver command/profile review
  - `gnss_config_plan` CLI for dry-run receiver config application planning
  - `gnss_config_apply` CLI for operator-driven receiver config application
  - `gnss_serial_monitor` CLI for live Linux serial monitoring
  - `gnss_ntrip_monitor` CLI for live NTRIP caster testing
- `universal_gnss_msgs`
  - lightweight ROS 2 interface package for external integrations
  - `GnssStatus` and `RtcmFrame` messages
  - read-only `GetReceiverSnapshot` service
  - no receiver, transport, driver, NTRIP, tool, or node targets
- `gnss_ros2` (sources: [adapters/ros2/gnss_ros2/](adapters/ros2/gnss_ros2/CMakeLists.txt))
  - ROS 2 runtime package `universal_gnss_ros2`, depending on
    `universal_gnss_msgs`
  - `GnssRuntimeState -> GnssStatus` adapter
  - `GnssRuntimeState -> NavSatFix` adapter
  - `GnssHealthSummary -> DiagnosticArray` adapter
  - additive `GnssStatus` baseline capability constants and baseline fields
  - `ReceiverNode` publishing `fix`, `status`, and `diagnostics`
  - `ReceiverNode` serial auto-discovery support for
    `serial_device:=auto`, `serial_baud:=auto`, and `receiver_family:=auto`
  - discovery, correction, and parser-counter diagnostic reporting
  - live RTCM forwarding from ROS2 into the receiver transport when writable
  - ROS2 diagnostic projection of portable RTCM semantic observations for
    base-station ARP, GLONASS `1230`, and MSM summary/per-message activity
  - `ReplayNode` for hardware-free `status` / `fix` / `diagnostics` replay with
    optional `rtcm` publication from sanitized logs
  - `NtripNode` wrapper publishing diagnostics for ROS-side NTRIP state
  - serial / TCP / replay / combined launch examples
- `gnss_mavros` (sources: [adapters/mavros/gnss_mavros/](adapters/mavros/gnss_mavros/CMakeLists.txt))
  - optional external MAVROS plugin pinned to MAVROS `2.16.0`
  - direct `GPS_RAW_INT`, `GPS2_RAW`, `GPS_RTK`, `GPS2_RTK`, and `SYSTEM_TIME`
    handlers
  - independent GPS1/GPS2 Universal GNSS source state and lifecycle fencing
  - ROS receipt timestamps with FCU/GPS time retained only as metadata

Later modules:

- `gnss_rtk_base`
  - survey-in, fixed-base workflows, RTCM routing
- `gnss_esp32`
  - lightweight embedded integration

The intended flow is:

```mermaid
flowchart TB

    P["GNSS Receivers"]
    R["Universal GNSS"]
    ROS["ROS2 Messages"]
    APP["Applications"]

    P --> R
    R --> ROS
    ROS --> APP
```

See [docs/ros2.md](docs/ros2.md) for the ROS 2 adapter contracts, the
receiver/NTRIP node surfaces, and the current status / covariance policy.

See [docs/devcontainer.md](docs/devcontainer.md) for the reproducible ROS 2
devcontainer setup, current Lyrical default, Kilted selection, and the declared
privileges/device mounts. Device visibility is not hardware qualification.

See [docs/ros2_end_to_end_audit.md](docs/ros2_end_to_end_audit.md) for the
current receiver-to-ROS2-to-NTRIP audit status, combined launch coverage, and
the latest real receiver and real caster hardware smoke-test notes.

See [docs/validation/README.md](docs/validation/README.md) for the current
boundary between Universal GNSS core validation, ROS2 package validation,
receiver-backend validation, and downstream integration validation.

See [docs/robot_localization.md](docs/robot_localization.md) for the first
example of connecting Universal GNSS `fix` output to
`robot_localization/navsat_transform_node` and `ekf_node`.

See [docs/protocols.md](docs/protocols.md) for the current parser coverage,
runtime mapping coverage, and intentionally deferred protocol support.

See [docs/terminology.md](docs/terminology.md) for the canonical
GNSS/geodesy-first vocabulary, the current terminology audit, and the
compatibility plan for ambiguous public names such as `heading_deg`.

See [docs/vendors/ublox/runtime_mapping.md](docs/vendors/ublox/runtime_mapping.md)
for the current u-blox-specific runtime mapping policy used by the UBX semantic
layer.

See [docs/vendors/unicore/runtime_mapping.md](docs/vendors/unicore/runtime_mapping.md)
for the current Unicore ASCII runtime mapping policy and extraction boundary
from earlier Mowgli-specific prototypes.

See [docs/driver.md](docs/driver.md) for the current driver-layer boundary,
receiver profiles, and stream-detection foundation.

See [docs/runtime_aggregation.md](docs/runtime_aggregation.md) for the generic
merge rules that combine partial protocol/runtime updates into one coherent
`GnssRuntimeState`.

See [docs/tools.md](docs/tools.md) for the current offline inspection CLIs,
profile preview, config-plan, config-apply usage examples, runtime
replay usage examples, and the live serial / NTRIP monitors.

See [docs/transport.md](docs/transport.md) for the current portable byte-stream
abstraction layer and memory transport behavior.

See [docs/ntrip.md](docs/ntrip.md) for the current NTRIP layer scope,
request-format policy, and deferred networking work.

## License

This project is licensed under LGPLv3.

## Support the project

If Universal GNSS helps your projects and you would like to support development:

☕ Buy me a coffee:
https://buymeacoffee.com/x8ndjtgsrwg

Your support helps fund:
- GNSS hardware (u-blox, Unicore, Quectel, etc.)
- RTK testing
- CI infrastructure
- Documentation and tooling

## Trademarks

u-blox®, Unicore®, Quectel®, and Septentrio® are trademarks of their respective owners.

Universal GNSS is an independent open-source project and is not affiliated with, endorsed by, or sponsored by any of these companies.
