# Universal GNSS — TODO

### ESP32 Resource Lifecycle

SRAM/PSRAM optimization is complete in the qualified Ethernet scope. On the normal
S3 application, 50 cycles and 100 transitions passed on one boot with 150/150
RTCM frames on each of six outputs and stable sampled heap margins. After TCP
saturation, the corrected scenario passed endpoint retirement and delivered
800/800 fresh frames on each output at 20 frames/s for 40 s, with 60/60 HTTPS
responses. Sampled SRAM reached a low of 179 015 B (174.8 KiB) and a largest
block of 77 824 B (76 KiB). The 96/32 and 48/16 KiB guards remain in effect.
[Ethernet cycles](docs/analysis/ESP32_RESOURCE_LIFECYCLE_MEMORY_PROTOCOL.md#série-autonome-après-redémarrage-du-pc) ·
[TCP recovery](docs/analysis/ESP32_RESOURCE_LIFECYCLE_TCP_RECOVERY.md#résultat-unique-avec-le-banc-corrigé).

The isolated 64 KiB OOM diagnostic passed all seven criteria with 43/43 recovery
frames. Header and helper cancellation passed in their respective scenarios.
The original S3 application and user configuration were verified after restoration.
[OOM evidence](docs/analysis/ESP32_RESOURCE_LIFECYCLE_OOM_INSTRUMENTATION.md#résultat-physique-du-28-novembre-2026).

Overall Resource Lifecycle qualification remains **PARTIAL / HARDWARE_REQUIRED**.
Open items are sustained overload at 100 frames/s (FAIL on source TCP timeout),
retention and fragmentation across repeated overloads, and full-load coexistence
with UART and ESP-NOW. Historical mixed-network transitions failed with MAC
errors, and the historical burst failed with TCP timeout. The FIFO overflow was
intermittent and its cause remains undetermined. The first independent TCP
recovery remains unqualified. The separate C3 recovery check closed after
verifying 103 fresh frames, with 128 transmission failures in its wider window
still open. Preserve these verdicts and the undetermined reset cause.
[Historical qualifications](docs/analysis/ESP32_RESOURCE_LIFECYCLE_QUALIFICATION_20261121.md) ·
[FIFO results](docs/analysis/ESP32_RESOURCE_LIFECYCLE_RESUME_20261121.md) ·
[C3 verification](docs/analysis/ESP32_RESOURCE_LIFECYCLE_PREFLIGHT_20261124.md).

This campaign is closed. Release, roadmap and audit counters are preserved.
Generic ESP32 evidence remains indexed for later extraction.

## Active ESP32 functional exercises — planned scope, outside historical counters

Planning update (2026-11-19). This register follows the active direction in
[ROADMAP.md](ROADMAP.md). It does not change the existing v0.7/v0.8 checklists,
UGA metrics, UG-PLAN dispositions or historical acceptance. Each row is one
complete exercise under `AGENTS.md`: implement, compile, test on hardware, debug
and retest within the same exercise. Existing checkpoints remain authoritative
for resumable work. The criteria below are scope/acceptance descriptions, not
independent checklist items or newly claimed evidence.

| Exercise | Status | Scope and acceptance |
| --- | --- | --- |
| ESP-01 | IMPLEMENTED | Locally qualified fresh-install P0: three erased HTTPS installations, nine electrical boots, HTTP hardware, real Web Serial preserving update and automatic reboot. Original credentials/TLS/settings restored and operator login confirmed. Source changes are integrated in main through PR #61; the recorded physical qualification keeps its original firmware scope. |
| ESP-02 | OPEN | Move dispersed technical reports into Journals; retain summaries and controls on dedicated pages. Filter, copy individual/all, export TXT/JSON/CSV and sanitized support bundles. Use bounded records, timestamps and loss counters. Preserve/test existing ESP32 and verified-F9P restart buttons; add reset causes and safe reconnect, address slow KDF without weakening credentials. Add official F9P firmware/documentation and u-center links to Web Flasher, warning about exact hardware compatibility; no proprietary binary hosting or receiver flashing. |
| ESP-03 | OPEN | Reuse common parser/session accounting for observed GNSS message types, counts, frequencies, freshness, bytes/s RX/TX, valid/invalid/unsupported frames and RTCM ingress/egress. Distinguish identification timeout, unknown model and mismatch. Bounded snapshots, no second parser; test on F9P and available Unicore, project to WebUI and portable consumers. |
| ESP-04 | OPEN | Transparent UART UDP/TCP RX/TX and read-only modes, bounded queues, exclusive authenticated time-limited maintenance, no exposed unauthenticated writes, preserve single physical owner and invalidate stale state after mutations. Test loss/reconnect and vendor tools. Investigate USB Host/CDC and board/VBUS/console coexistence; implement only on qualified hardware. |
| ESP-05 | OPEN | Select microSD or SMB2/3 NAS; async storage owner, bounded PSRAM buffers, secure credentials, file browsing/streaming, rotation/quotas, full/unavailable media and clean restart behavior. Qualify SD/W5500 coexistence, SMB library/SDK/license and internal heap/socket costs. Storage failure must not block GNSS/RTCM; count losses. |
| ESP-06 | OPEN | Capture original receiver bytes with recorded gaps/provenance, UBX RAWX/SFRBX and qualified Unicore observations/navigation, optional RTCM/NMEA. Metadata for antenna/station/time, integrity checks, loss accounting, Linux conversion to RINEX, continuous 24-hour acquisition and validate against current Centipede criteria; evaluate Onocoy separately. Native RINEX feasibility only. |
| ESP-07 | OPEN | Authenticated OTA with image integrity/authenticity, board/layout/version checks, known-good rollback, persistence and power-loss recovery; qualify update on real S3 without requiring rooftop access. |
| ESP-08 | OPEN | Complete outstanding embedded field acceptance: live BASE/RELAY/ROVER, active ESP-NOW with existing SRAM thresholds, multi-peer/broadcast, GGA NEAR, NTRIP/caster and combined recording/maintenance/endurance; profile each supported board and no-PSRAM feasibility. MQTT remains open and LoRa deferred; do not close existing blocked safety findings by inference. |

### Shared receiver security — OSNMA study (OPEN)

Audit exact u-blox variant and firmware support (HPG 1.50/1.51 family where
applicable), `CFG-GAL-USE_OSNMA`, `UBX-SEC-OSNMA`,
`UBX-MGA-GAL-OSNMA_PUBKEY`, `UBX-MGA-GAL-OSNMA_MERKLE`, trusted time and official
key update/revocation material. Determine which are supported on each target.
Evaluate Unicore separately. Plan receiver-native authentication status and
portable diagnostics (unsupported/unknown/pending/authenticated/failed as
supported by vendor semantics), then ROS2/WebUI projections. Never equate
navigation-message authentication with a verified position or RTCM signature;
no mandatory enforcement or cryptographic implementation on the S3 is planned
without an explicit decision. No receiver firmware update is authorized here.

Reference: [GSC OSNMA resources](https://www.gsc-europa.eu/galileo/services/galileo-open-service-navigation-message-authentication-osnma),
[official F9P firmware/resources](https://www.u-blox.com/en/product/zed-f9p-module?legacy=Current#Documentation-&-resources),
[u-center](https://www.u-blox.com/en/product/u-center),
[Holybro OSNMA guide](https://docs.holybro.com/gps-and-rtk-system/zed-f9p-h-rtk-series/galileo-osnma-support).

When the embedded station baseline is qualified, resume the existing deployment
sequence and remaining core/ROS2/backend work below rather than introducing a
second independent product roadmap. All historical gates retain their evidence
requirements. No release publication, implementation or hardware action is
implied by this planning change.

## Current status

A single future `esp32` distribution is planned with compilation profiles
`gateway`, `relay-ntrip`, `rover` and, later, `repeater-espnow`. The BASE gateway
and GNSS-free NTRIP relay share one gateway engine; local GNSS is optional for
`gateway`. The [portable RTCM pilot and migration plan](embedded/esp32/README.md)
are implemented on `feat/esp32`. The [transitional application integration](embedded/esp32/integration/README.md)
now builds the real historical S3 Gateway/C3 Rover with UG CRC, with software
validation and two-build reproducibility; definitive profiles remain to migrate.
The overlay remains transitional; native service migration is described below.
No new hardware qualification is claimed.
[Native ESP32 reconstruction](embedded/esp32/migration/README.md) is now in progress:
UG receiver/routing/BASE plans, native NTRIP services, strict persistence and a
first HTTPS operator surface compile under IDF 6.1, including private NTRIP TLS
credential provisioning and native ESP-NOW replay diagnostics. The C3 relay uses
its declared one-publisher capacity without unused caster queues. Guarded receiver
telemetry/signals and fresh F9P Survey-In reports are available;
service supervision, degraded startup and bounded satellite-report diagnostics
are implemented in the native profiles.
Offline legacy JSON conversion now prepares a disabled, schema-validated candidate
with an explicit review report. Explicit previous-bank settings restore now validates
both banks and preserves admin identity and GNSS quarantine; it does not undo
receiver commands. Native Web resource admission distinguishes internal RAM from
PSRAM and retains compact diagnostics under memory pressure. A bounded typed
service event history is available without capturing raw SDK logs. Per-owner NTRIP
metrics and explicitly confirmed connection restart are exposed with stale-sample
protection. A bounded NTRIP transition history now retains typed client/publisher
connection, acceptance and failure outcomes with configuration/link provenance;
it stores no endpoint, credential or raw response. NTRIP endpoint forms now
configure the input or one supported publisher through the same strict settings
API, preserving hidden passwords unless replacement or erasure is explicit. The minimal C3 rover now includes USB and TX-only UART1 in the same generic
firmware, selected by persistent runtime configuration before radio startup.
A [strict anonymous portable configuration](embedded/esp32/PORTABLE_CONFIG.md)
now connects S3 WebUI export/preview/apply, C3 USB maintenance, Linux provisioning
and the Web Flasher. Only board-authorized GPIO/UART/model/channel fields are
portable; secrets, identities, endpoints and coordinates are absent. Local USB
restoration is software-tested; physical USB/wiring acceptance remains pending.
Native network budgets now account for NTRIP, caster, HTTPS and SDK resources;
S3 uses 20 sockets, C3 keeps 10, with compile-time rejection of insufficient pools.
A confirmed F9P/UM980/UM982 BASE disable operation now reuses a portable UG plan and
the native UART owner/journal; command acceptance remains distinct from physical stop.
A bounded, volatile GNSS command-result history now retains typed dispatch, response
and failure outcomes across observation resets, without raw payload capture.
An authenticated, explicitly confirmed offline self-test now exercises the real UG
CRC and shared wire codec in private buffers, without transmitting corrections.
Native wire helpers now omit routine per-fragment INFO console output while
retaining warnings and ESP-NOW startup diagnostics; rover logging stays disabled.
Native Unicore SIGNALGROUP mutation is now refused: it can persist and reset
automatically. Ordinary telemetry and F9P constellation requests remain available.
The native ESP32 CI recipe now validates four bounded variants (S3 HTTPS/HTTP, C3 USB/UART) with disconnected
non-root builds, host tests and independent reconstruction; GitHub qualification
is pending an authorized push/PR. No firmware is published.
Native ESP-NOW now defaults to unpaired/off and stores an explicit peer/channel/
private LMK at runtime. S3 pairing uses an authenticated 120-second manual window;
C3 uses nonce-checked boot USB maintenance, separated from its binary data plane.
Settings rollback preserves the current radio identity. Software tests/builds pass;
CCMP/RF, USB lifecycle and board wiring remain hardware acceptance tasks. See the
[pairing and future ROS2 control contract](embedded/esp32/PAIRING.md).
Remaining useful legacy features, device recovery,
OTA/runtime qualification and final qualification remain open. LoRa is deferred
by maintainer priority; ESP-NOW comes first. This is not a completed firmware claim.
Nominal historical ESP-NOW validation is accepted for development; further
endurance and range tests belong to field validation. Existing release versions,
historical checklists and completion metrics are unchanged.

ESP32 safety finding `UG-ESP-SIGNALGROUP-001` is **BLOCKED** (RECEIVER,
HARDWARE_REQUIRED): enabling signal-group reconfiguration requires both an
explicit persistent/reset operation and a qualified post-reset incarnation /
response boundary, plus device validation. The native rejection guard is
implemented; that is not completion of this feature. The shared driver's
`CONFIG SIGNALGROUP` runtime classification also requires separate review;
Linux/ROS2 callers are not repaired or qualified by this native-only guard.
See the [blocked resumption contract](.agent/shared/checkpoints/blocked/UG-ESP-SIGNALGROUP-001.md).
This ESP32 finding changes no existing UG release-gate metric.

The [UG Build & Flash portal source](docs/flasher.html) now uses bounded generic
S3 Gateway and C3 USB/UART Rover profiles. Runtime pairing is separate from ROM
identity. Local packaging verifies actual IDF offsets, partitions and qualified
binary hashes; the browser freezes verified bytes before offering installation.
The [alpha publication pipeline](docs/flasher/ALPHA.md) couples two real builds,
a nonempty catalogue, immutable Release assets and Pages verification. Manual
main-only maintenance and automatic post-CI publication retain their authority
checks. The [RC Release path](docs/releases/esp32-release-publication.md) uses a
trusted maintainer’s published Release as approval, followed by seven exact-SHA
main validations; no repeated registry edit is required. Tag rulesets are
explicitly deferred by the maintainer. End-to-end hosted RC publication remains
to qualify after main deployment; a green merge alone does not authorize an RC.
The Flasher also exposes successful native CI firmware by main/dev/work branch,
with a separate development label and exact SHA. Work branches compile only when
firmware inputs change; docs-only commits retain the last build. One technical
CI archive supplies durable preview bytes, without per-build source approvals.
Actual S3/C3 publication and Pages verification were recorded for authorized source
`52aea50a098a1839b6028a247229d273a92ee302`; see the
[retained recovery evidence](.agent/shared/checkpoints/retained/UG-ESP32-PUBLICATION-RECOVERY.md).
This does not publish the later local administration or compact-buffer changes.
S3 function switches remain configurable without connected GNSS hardware, while
requested activation and observed service state stay distinct. The first
[S3 hardware trial](embedded/esp32/HARDWARE_ALPHA.md) verified corrected boot,
W5500/Ethernet, local HTTPS and WebUI caster switching without a GNSS receiver.
GNSS/RF/RTK and field endurance remain unqualified. MQTT is not yet implemented
and LoRa remains deferred. Configuration-preserving updates are not
offered. See the [portal procedure and limits](docs/flasher/README.md).
Existing UG release/backlog completion metrics are unaffected.

The [native tabbed ESP32 WebUI](embedded/esp32/WEBUI.md) now preserves the existing
forms in six responsive views, with serialized API requests, active-view polling
and background suspension. Physical S3 validation now covers six tabs, sessions,
read-only forms, desktop/mobile use and HTTPS after reboot. The first
[S3 memory qualification](docs/analysis/ESP32_S3_MEMORY_QUALIFICATION.md) compares
four firmware variants and moves the USB line buffer and cJSON allocations to
PSRAM, with allocation-failure and repeated WebUI-cycle tests. Internal free
memory increases, but the largest block remains smaller and memory pressure
remains reduced. The [satellite-cache followup](docs/analysis/ESP32_S3_MEMORY_FOLLOWUP.md)
now qualifies S3-only owned PSRAM storage: 11860 additional internal bytes at the
first HTTPS GET and a larger contiguous block, preserving the shared snapshot.
The [S3 radio-storage phase](docs/analysis/ESP32_S3_ESPNOW_MEMORY.md) qualifies
conditional internal allocation with radio disabled: 13760 additional free bytes
at the first HTTPS GET, largest block retained at 34816 bytes, and simulated
lifecycle/failure/late-ACK tests. That inactive-only campaign originally deferred
activation until pairing existed. Later paired HTTPS and HTTP trials failed the
32768-byte largest-block criterion at 31744 bytes; active-radio acceptance remains
open. The idle saving is not an active-radio saving. Long-duration/live GNSS/RTCM
latency qualification and further memory optimization remain pending. The C3 relay is
deferred and does not constrain the S3. Existing Rover profiles remain unchanged.
No release metric changes.
The [WebUI pairing/authentication work](docs/analysis/ESP32_WEBUI_PAIRING_AUTH.md)
adds one-button USB C3 Rover pairing and restricted initial/password-migration
sessions on a separate feature branch. Software checks and physical acceptance
are tracked separately; hardware pairing and acceptable S3 password latency remain
pending; the requested account is verified on hardware. No release gate or hardware milestone is marked complete by this work.

ESP32 Web Flasher P0: the listing/glob fixes are merged and the authorized
`52aea50a098a1839b6028a247229d273a92ee302` S3/C3 firmware was actually archived and
verified on public Pages, with older images preserved. Tag creation initially
failed with 403; a specifically authorized tag push recovered that source.
General authority for future automatic tags on historical workflow-changing commits
remains [OPEN](.agent/shared/checkpoints/active/UG-ESP32-PUBLICATION-AUTHORITY.md).
This recorded publication is not a new remote check, a publication of the current
branch, or completion of any GNSS/RTK hardware gate. See
[publication policy](docs/flasher/README.md).

ESP32 single-login WebUI and independent per-publisher RTCM interval filters are
integrated in main and validated in software, including authenticated on-demand
NTRIP password visibility. Physical S3 memory/latency and reboot
qualification, plus rover-to-S3 GGA transport for NEAR, remain open. See the
[local qualification report](docs/analysis/ESP32_WEBUI_SESSION_NTRIP.md). No release metric changes.
The independent ESP-NOW filter is **PARTIAL / HARDWARE_REQUIRED**, with software implemented locally on `feat/espnow-rtcm-filter`: explicit linked MSM groups with one cadence, independent non-MSM rules, bounded PSRAM and separate counters. [Contract and software evidence](embedded/esp32/ESPNOW_RTCM_FILTER.md). The [bounded A–E field matrix](embedded/esp32/ESPNOW_RTCM_FILTER_FIELD_20261230.md) passes for S3 NTRIP relay → existing C3 USB, including exact-byte linked groups, independent metadata and reboot persistence. Other physical scopes remain HARDWARE_REQUIRED; no release or historical memory criterion is closed.
Local integration closeout preserves the A–E limits and existing completion metrics. Implementation is committed locally; push awaits approval. The old bench Undo has a software-tested no-value-change checkpoint procedure, but neutralization on the S3 is unconfirmed; see the filter contract.
Historically, active ESP-NOW exposed an HTTPS task-allocation failure on S3; radio was temporarily
disabled with pairing retained. The [PSRAM queue repair](docs/analysis/ESP32_RADIO_HTTPS_COEXISTENCE.md)
restores HTTPS startup, but the active-radio 32 KiB block criterion failed under requests.
The [explicit HTTP S3 experiment](docs/analysis/ESP32_HTTP_ADMIN_EXPERIMENT.md) has a physical
comparison and owner-confirmed login/six-tab/NTRIP-password journey. Active-radio
32 KiB block acceptance still fails; alternate USB pairing and multi-peer/broadcast
remain open. A [compatible login optimization](docs/analysis/ESP32_LOGIN_LATENCY.md)
is measured on S3: public-vector median 36.84 s and negative HTTP login 38.58 s
versus historical ~86–88 s. The owner confirms positive login with the existing password after reboot. This
remains too slow; acceptable login latency remains open.

The common-engine [compact GNSS buffer proposal](docs/analysis/GNSS_BUFFER_MEMORY_OPTIMIZATION.md)
is software-tested across the three receiver sessions: 4096 pending bytes with one
timestamp retain 4112 bytes instead of 98304. Per-byte timestamp stress remains
slower; accepting that CPU tradeoff and physical GNSS/RTCM qualification are open.
Linux/ROS2/ESP32 software evidence is recorded separately from hardware acceptance.
The proposal is committed for GitHub review; integration/CPU-tradeoff acceptance
remains open. No release metric, firmware publication or hardware state is changed.

The current native S3 followup is a local [routing-storage candidate](docs/analysis/ESP32_S3_NATIVE_BUFFERS.md)
on `perf/esp32-s3-native-buffers`: explicit boot PSRAM allocation removes 28224 bytes
of static DRAM, with 76 native host tests, 265 policy tests and reproducible S3
HTTP/HTTPS builds passing. No shared core, WebUI, C3-specific source, NVS or guard
change. Actual heap/largest-block/stack/RTCM/radio load qualification remains
HARDWARE_REQUIRED; the previous active-radio failure is not closed. Initial BASE
load planning evaluates 460800 baud without changing any physical configuration.
Commit/push for review is now authorized; no flash or firmware publication is
included, and physical acceptance remains open.


S3 fresh-install P0 is **IMPLEMENTED / locally qualified**: [completion evidence](docs/analysis/ESP32_S3_FRESH_INSTALL.md)
covers three erased HTTPS installations, nine confirmed cold boots, HTTP hardware,
real Chromium/Web Serial application-only updates, automatic USB reboot and NVS,
TLS/password/settings preservation. Original operator state is restored and usual
login confirmed. Final clean952 BIN/ELF/MAP match and are archived outside Git.
The Flasher completion patch awaits review, commit and hosted CI. Contact quality,
slow authentication, RTK/endurance and the resource refactor remain separate work.
Historical release/roadmap counters are unchanged by this independent ESP32 block.

Current resumable findings and preserved validation baselines are indexed in the
[shared checkpoints](.agent/shared/checkpoints/INDEX.md#esp32-and-compact-buffer-handoff--reconciled-2026-11-16).
Checkpoint maintenance changes no UGA, roadmap or release completion count.

Current prerelease: **`v0.7.4-rc6`** at
`d02e23f17d34e58f75f4c7a7f72f8d34ea766bfa`.

The maintainer considers **`v0.7.4` functionally stable and validated**.
Tag, image and GitHub Release publication are separate facts: no exact stable
tag or Release was observed at the audit/synchronization baseline
`ba7f220da30ee0b216f199ab24947db0678b3d7b`. See the
[version policy](docs/releases/versioning.md), [release notes](docs/releases/v0.7.4.md)
and historical [publication preparation](docs/releases/v0.7.4-publication.md).
This decision changes no historical evidence, checklist item or counter.

Repository structure is tracked independently in
[TODO_REPO_REFACTOR.md](TODO_REPO_REFACTOR.md). Contributions target `dev`;
`main` is the complete stable repository and receives validated changes from
`dev`. Future specialized branches are generated exclusively from `main` and
are never contribution targets. See [CONTRIBUTING.md](CONTRIBUTING.md).
File rearrangement and branch generation do not automatically change the UG
functional version or publish a release.

The [2026-11-08 passive mowing campaign](docs/validation/2026-11-08-rc6-passive-mowing.md)
completed 173 functional samples over 57 minutes and a separate continuous
publication capture. Position observations and corrections remained live during
a naturally observed RTK degradation and recovery. This bounded session awards
no incarnation-cutoff, persistent-profile or long-duration completion credit.

The maintainer considers previously reported long-term usage sufficient for
endurance acceptance; no repeat endurance campaign is requested. That declared
acceptance is recorded separately from instrumented evidence. Exact versions,
durations and logs for the prior reports were not supplied. The report describes
the documentary closeout options without converting them into a measured rc6
endurance PASS or changing the canonical checklist totals.

Existing deployment/release workstreams (their acceptance gates remain open):

- **v0.7 stable — Production containerization / deployment architecture**
- **`v0.8.0` — BlueOS extension and non-ROS deployment surface**

The existing `v0.7.0` container deployment acceptance gates remain applicable;
functional stability does not mark them complete. BlueOS runtime integration
reuses that production container baseline and the same Universal GNSS core.
Future ESP32 **BASE / RELAY / ROVER** and **ESP-NOW LR** integration is a
functional priority without an assigned release number. It is separate from
the structural refactor and publication, and does not remove Linux standalone,
BlueOS or ROS2 Humble tasks or their technical prerequisites. Detailed embedded
scope belongs to the [repository plan](TODO_REPO_REFACTOR.md); it is not a new
completion claim or a change to the existing checklist accounting.

Recently completed:

- `v0.1` to `v0.4` portable core, protocol, driver, transport, NTRIP, and tool foundations
- auto-discovery v2 with `gnss_discover` plus `ReceiverNode` wiring for
  `serial_device:=auto`, `serial_baud:=auto`, and `receiver_family:=auto`
- `ReceiverNode`, `NtripNode`, and `ReplayNode`
- `GnssStatus`, `NavSatFix`, and `diagnostic_msgs` projection
- live RTCM forwarding from `NtripNode` into `ReceiverNode`
- portable RTCM MSM correction-stream summary observability
- ROS2 RTCM semantic diagnostics projection for base-station ARP, `1230`, and
  MSM summary/per-message activity
- parser counters plus recent malformed/rejected diagnostic visibility in ROS2
- portable Auto Configuration planner/report/apply flow
- operator-driven runtime-only apply for u-blox and Unicore
- distinct Unicore persistent apply and `factory_reset` reset-recovery apply
- u-blox persistent FLASH configuration and output-port selection
- model-aware Unicore signal-group planning/profile selection with safe
  unknown-model fallback and documented UM982 baseline gating
- Unicore binary `N4` regression coverage for valid unknown-frame accounting,
  malformed/rejected decode handling, and ASCII/Binary portable-field
  consistency on shared `PVTSLN*` mappings
- UM982 / Unicore runtime hardening and downstream field validation through
  MowgliNext
- generic NMEA `GGA fix_quality` runtime mapping into normalized `rtk_mode`
- NMEA framer lifetime/resynchronization hardening and finite-value rejection
  for NMEA and Unicore ASCII numeric fields
- decimal-degree latitude/longitude outputs preserve at least 9 decimal places
- additive public dual-antenna baseline capability/runtime/ROS2 surface with
  `v0.6.x` compatibility for `heading_deg` / `dual_antenna_heading`
- optional external MAVROS 2.16.0 source adapter with independent GPS1/GPS2
  state, receipt-time provenance, and FCU incarnation invalidation

## Native runtime, API, web, and deployment planning

This register is the authoritative planning state for deployment work identified
slightly ahead of schedule by the BlueOS compatibility study. It is intentionally
separate from the frozen UGA audit checklist/dashboard baseline. The generic
Universal GNSS runtime, API, GUI, and Docker layers are reusable components;
BlueOS is a deployment/integration adapter, not a separate GNSS implementation.
See [`blueos/README.md`](blueos/README.md) for the current BlueOS boundary and
hardware-risk analysis.

Project implementation accounting is separate from the 205-item UGA quality
dashboard: each TODO checklist item has equal weight, and only checked items
count as complete. `PARTIAL` and `BLOCKED` UG-PLAN phases are reported
separately and receive no fractional credit. The generated README dashboard is
the current numeric source of truth.

| ID | Status | Scope | Validation | Dependency | Current state / remaining work |
| --- | --- | --- | --- | --- | --- |
| `UG-PLAN-001` | PARTIAL | DEPLOYMENT | HARDWARE_PENDING | Complete current downstream/MowgliNext validation first | Native `universal_gnss_supervisor` Phase 1 is implemented: one explicit serial receiver, `ReceiverSession` / `ReceiverSessionRunner` orchestration, bounded reconnect/backoff, incarnation boundary, clean stop, runtime/metrics snapshot, fake-transport and silent-PTY regressions for stop, idle/parser continuity, and concurrent read/RTCM cancellation, and native CLI. The focused POSIX tests pass under ThreadSanitizer. Remaining: real serial/USB/UART lifecycle validation and configuration loading/projection. It must remain non-ROS and non-BlueOS, use steady-clock liveness/backoff, and preserve timestamp/provenance semantics without carrying state across incarnations. |
| `UG-PLAN-002` | IMPLEMENTED | NTRIP / DEPLOYMENT | HARDWARE_PENDING | `UG-PLAN-001` | Deterministic Phase 2 is complete: shared transport-neutral `UGA009` `RtcmFrameWriter`; ROS2 `ReceiverNode` semantic-parity migration; native supervisor `NtripClient` orchestration; independent receiver/NTRIP reconnect; RTCM forwarding; GGA observation-sequence/cadence policy; stop cancellation; redacted credential/status behavior; 33/33 runtime/NTRIP/transport/driver CTests; ROS2-enabled build; `test_receiver_node`; formatting; and diff checks. Remaining physical evidence: receiver lifecycle, real caster/network reconnect, USB/hotplug/re-enumeration, and BlueOS device grants. |
| `UG-PLAN-003` | OPEN | DEPLOYMENT | — | `UG-PLAN-005` | Lightweight generic HTTP API above the production container/runtime contract: lifecycle/health, receiver identity and transport, normalized `GnssRuntimeState`, parser/session diagnostics, correction/RTK/NTRIP health, redacted configuration, and reconnect/incarnation data. Later endpoints validate and deliberately apply/restart configuration with existing receiver-configuration safeguards. HTTP handlers must not own GNSS logic; defer SSE/WebSocket selection until evidence justifies it. |
| `UG-PLAN-004` | OPEN | DEPLOYMENT | — | `UG-PLAN-003` | Generic Universal GNSS web GUI, served by or alongside the native API and usable from native Linux, standalone Docker, and BlueOS. Use responsive Tailwind CSS and the existing logo under `docs/`; keep it presentation/configuration-only. Plan Basic (connection/fix/RTK/position/accuracy/correction/NTRIP health), Advanced (satellites, C/N0, motion, UTC, RTCM, metrics, reconnect/configuration summary), and Expert (AGC, interference, raw diagnostics, transport, auto-configuration, logs, incarnation, advanced controls) views. |
| `UG-PLAN-005` | PARTIAL | DEPLOYMENT | HARDWARE_REQUIRED | `UG-PLAN-002` | Phase A evidence is now established for Kilted/Lyrical amd64 and BuildKit/QEMU arm64 packaging, non-root/tini lifecycle, external read-only config, same-host DDS, live u-blox/Unicore GNSS+NTRIP/RTCM, the exact Unicore USB-loss contract, native Kilted arm64 build/runtime with live UM982 serial ingestion on a physical Raspberry Pi, the real-robot least-privilege u-blox/NTRIP runtime baseline, bidirectional external-LAN DDS with different-domain non-delivery under the recorded bridge/unicast contract, the bounded Phase-E container/main-process/daemon/reboot lifecycle matrix, and the Phase-F u-blox USB-loss/re-enumeration plus deliberate UM982 substitution matrix. Phase E proved clean stop/start, deterministic external-config reuse, automatic recovery from unexpected main launch-process exit, Docker-daemon restart, and host reboot/autostart; the later current-image campaign also proved receiver-child recovery with fresh process/source state and both bounded receiver/publication rate mismatches. Phase F proved actual `ttyACM1`/166:1 -> `ttyACM2`/166:2 renumbering under a stable u-blox by-id, required container recreation after the existing grant stayed stale, and safe refusal when the expected u-blox identity was absent and an unambiguous UM982 was substituted. Deterministic image CI now proves Docker DNS/NTRIP alias loss and re-resolution without external infrastructure. The CH340/UM982 profile still requires runtime-profile replay after USB power loss. Remaining: a qualified UGA-126 transport-incarnation cutoff, receiver/profile persistence, UGA-170's per-model u-blox reset matrix, and BlueOS validation. Phase B reuses the portable runtime/supervisor for a native/headless standalone UG image with no ROS2 or GUI requirement and the same configuration/device/persistence principles. Phase C enriches images with the generic API/WebUI once those layers exist. The WebUI must not create or validate the Docker baseline. |
| `UG-PLAN-006` | PARTIAL | BLUEOS | HARDWARE_REQUIRED | `UG-PLAN-005` | Completed evidence: compatibility study, architecture proposal, Bazaar metadata and minimal receiver-permission templates, packaging/architecture research, and identified device/hotplug risks. BlueOS skeleton/packaging may reuse the production container/runtime contract once it exists and may initially be headless/status-oriented; it must not displace ROS2 Docker priority or reimplement GNSS semantics. Later phases add API/WebUI integration, `register_service`, relative-path-safe GUI exposure, settings/apply/restart, multi-arch publication, Bazaar submission, and install/update/rollback validation. USB hotplug/re-enumeration and Docker grants require real BlueOS proof; a reopened tty is not proof of a valid new device grant. |

Priority and dependency order: complete deterministic `UG-PLAN-002`; establish
the ROS2-first production Docker baseline; reuse the portable runtime/supervisor
for native/headless standalone Docker where practical; reuse the same
container/runtime contract for BlueOS skeleton/packaging; then add the generic
HTTP API and independent Tailwind WebUI, integrating that WebUI later into
standalone, BlueOS, and optionally ROS2-facing deployments. The WebUI must not
block Docker, and BlueOS must not displace ROS2 Docker priority or drive duplicate
GNSS semantics.


## Release roadmap / blocking milestones

### v0.7.0 — Production containerization / deployment architecture

Release-scope accounting for `v0.6 -> v0.7` is exactly the checklist sections
below through Documentation. The later **Non-ROS control/status surface** and
the two Networking API-policy tasks, plus the `v0.8.0` BlueOS checklist, are
explicitly excluded: the roadmap schedules them after the ROS2-first Docker
baseline.

`v0.7.0` is a dedicated deployment release, not a minimal Docker wrapper.
The container must become a supported production execution environment for
Universal GNSS on development PCs, robots, embedded Linux systems, and future
integration platforms.

Architecture rules:

- Universal GNSS core behavior remains independent from Docker and ROS2.
- ROS2 is the primary first production deployment target; the generic runtime
  remains ROS-independent so native/headless reuse can follow.
- Deployment configuration, secrets, runtime data, and logs must remain outside
  the immutable image.
- Receiver health, correction health, solution quality, and container/process
  health must remain separate concepts.
- The deployment contract must be reusable by BlueOS without duplicating GNSS
  business logic in the BlueOS extension.
- Generic API/UI layers are later presentation/control surfaces and are not
  prerequisites for the production Docker baseline.

Container build and release:

- [x] production `Dockerfile` / container build layout
- [x] reproducible versioned image tags tied to Universal GNSS releases/commits
- [x] multi-stage builds with a minimal runtime image
- [x] `amd64` image validation
- [x] `arm64` image validation (native Kilted build, no-device lifecycle, and live UM982 serial ingestion proven on a physical aarch64 Raspberry Pi)
- [x] define whether `arm/v7` remains a supported target (not supported for v0.7)
- [ ] published multi-architecture image indexes with attached SBOM and provenance attestations (the tag-gated Kilted/Lyrical amd64+arm64 workflow is implemented; registry artifacts remain release-action evidence)
- [x] Software Bill of Materials / image provenance strategy
- [x] documented image upgrade and rollback policy

Runtime / process lifecycle:

- [x] define single-container versus composable-service layout for Receiver,
  NTRIP, replay, and optional adapters
- [x] production entrypoint and deterministic startup ordering
- [x] graceful SIGTERM/SIGINT shutdown
- [x] restart policy and crash-recovery behavior
- [x] receiver-process restart without stale state resurrection (receiver-child
  SIGKILL terminated its launch/NTRIP group; Docker restarted the same container,
  incremented RestartCount, created fresh receiver/NTRIP PIDs and source
  incarnation, and resumed healthy fresh observations without cached-state reuse)
- [x] NTRIP reconnect/restart without stale source metadata leakage
- [x] container restart with deterministic configuration reapplication (same external read-only configuration restored healthy current-UG runtime after clean/manual start, unexpected main-process policy restart, Docker daemon restart, and host reboot on the recorded robot/u-blox baseline)
- [x] expose running Universal GNSS version/commit in runtime diagnostics

Device access / hotplug:

- [x] serial passthrough using stable `/dev/serial/by-id/...` identities where
  available
- [x] document fallback behavior for platforms without `/dev/serial/by-id`
- [x] least-privilege serial permissions; avoid `--privileged` as the normal path
- [x] USB receiver disconnect/reconnect inside a running container
- [x] USB serial renumbering validation (same u-blox by-id changed from
  `/dev/ttyACM1` / 166:1 to `/dev/ttyACM2` / 166:2; the existing container
  stayed stale until recreation)
- [x] F9P <-> UM982 physical swap/recovery validation (with the expected
  u-blox by-id absent and UM982 identity present, pinned startup failed safely
  and did not open or silently substitute the UM982; both receivers were then
  restored by stable identity)
- [x] define udev/device-manager integration needed by production deployments

Hardware sweep (2026-09-04): the current UM982/CH340 bench proves the exact
stable-by-id mapping, explicit stale health on physical loss, required container
recreation, and runtime-profile replay after USB power loss. It does not prove
serial renumbering, a receiver-incarnation byte cutoff, automatic recovery, or
u-blox reset recovery; those remain separately tracked rather than being
implicitly closed by the successful replug trial.

Robot Phase-F supplement (2026-09-05): a controlled u-blox unplug/replug caused
actual tty and major:minor renumbering while its stable by-id remained unchanged.
The already-running least-privilege container stayed Docker-healthy but GNSS
transport/states remained explicitly stale until recreation. A deliberate,
unambiguous UM982 substitution then caused the exact u-blox-by-id-pinned startup
to fail rather than opening the wrong receiver. These results close only the
renumbering and physical swap/recovery gates; they do not prove UGA-126's
old-incarnation byte/response cutoff or receiver-profile persistence.

Configuration / persistence / secrets:

- [x] stable external configuration directory and mount contract
- [x] configuration schema/version migration policy
- [ ] persistent receiver/profile configuration state where required
- [x] read-only defaults plus writable operator overrides
- [x] NTRIP credentials supplied outside the image
- [x] secret-file / environment-variable policy with no credential leakage in
  logs or diagnostics
- [x] persistent diagnostic/log/export directory
- [x] backup/restore expectations for deployment configuration

Health / observability:

- [x] container healthcheck that validates enabled-component responsiveness
  rather than only PID/process existence
- [x] distinguish container/service health from receiver transport health
- [x] distinguish receiver observation freshness from ROS/publication activity
- [x] distinguish NTRIP transport, accepted response, correction flow, semantic
  correction health, and RTK solution quality
- [x] healthcheck behavior when an enabled receiver has no available device
- [x] structured logs suitable for Docker/Compose/BlueOS collection
- [x] bounded log retention guidance
- [x] snapshot/support bundle export for field diagnostics

Networking:

- [x] NTRIP outbound networking validation
- [x] Docker DNS/reconnect behavior validation
- [x] host/network-mode policy for tested same-host bridge topology
- [x] ROS2 DDS cross-container validation
- [x] ROS2 DDS host <-> container validation
- [x] ROS2 discovery behavior documented for tested same-host Docker deployments
- [ ] non-ROS status/configuration API contract for platform integrations
- [ ] authentication/bind-address policy for any exposed HTTP/WebSocket API

Non-ROS control/status surface:

- [ ] define a stable portable service API independent from ROS2
- [ ] receiver identity/model/firmware status
- [ ] normalized GNSS runtime status
- [ ] correction/NTRIP status
- [ ] diagnostics/health status
- [ ] configuration plan/report/apply operations
- [ ] safe restart/reconnect operations
- [ ] versioned API/schema compatibility policy
- [ ] ensure API state preserves observation provenance and source ownership

Deployment validation gates:

- [x] PC Docker validation with u-blox F9P
- [x] PC Docker validation with Unicore UM98x
- [x] robot Docker validation (current Kilted arm64 image, least-privilege u-blox mapping, live fix/NTRIP/RTCM/correction health, clean stop, and exact legacy restoration proven)
- [ ] long-run container validation
- [x] receiver silence and reconnect validation (current UM982 contract requires recreation)
- [x] NTRIP disconnect/reconnect validation
- [x] container crash/restart validation (unexpected `ros2 launch` SIGKILL exited
  the container 137 and `unless-stopped` automatically restored fresh healthy
  GNSS; receiver-child recovery is proven separately on the current image, while
  operator `docker kill` remains a deliberate manual-stop case)
- [x] host reboot/autostart validation (new boot ID, Docker/current-UG autostart, exact least-privilege by-id grant, and fresh healthy GNSS proven)
- [x] low receiver rate / high publication-rate validation (7 Hz receiver / 20 Hz
  publication: 84 publications, 30 position sequences, 52 exact cached
  republications, two legitimate NAV-SAT aggregate-stamp advances without new
  position, no sequence decrease, and maximum sequence jump one)
- [x] high receiver rate / low publication-rate validation (7 Hz receiver / 1 Hz
  publication: bounded 1.000 Hz output, exactly seven position observations per
  publication, no sequence decrease or backlog/freshness corruption)
- [x] RTK Float/Fixed transition validation through container boundaries (a
  natural Float-to-Fixed transition with advancing observation sequence, fresh
  solution state, and continuously healthy corrections is recorded from the
  current Kilted arm64 Mowgli sidecar session)
- [ ] no stale state survives source, receiver, process, or container incarnation
  changes

Documentation:

- [x] Docker quick-start
- [x] production deployment guide
- [x] serial/device permissions guide
- [x] Docker Compose example
- [x] ROS2 + Docker integration guide
- [x] troubleshooting / support-bundle guide
- [x] security and secret-management notes

v0.7 deployment reconciliation (updated 2026-09-07), limited to the 65-task release
scope:

Remaining-gate classification after the mower-session reconciliation (4 gates):

- **SOFTWARE PREREQUISITES:** none. The tag-gated Kilted/Lyrical multi-platform
  workflow, external log/export runtime contract, structured console envelope,
  and deterministic Docker-DNS/NTRIP recovery matrix are implemented. A
  workflow definition is not publication evidence.
- **REQUIRES_RECEIVER HARDWARE:** the qualified source/receiver/process/container
  incarnation matrix. Existing evidence does not inject and reject a correlated
  delayed message from a retired incarnation.
- **REQUIRES_EXTERNAL_LAN:** none. The recorded two-host Fast DDS matrix is
  complete and has no separate unchecked 65-task line.
- **REQUIRES_LONG_DURATION:** long-run container validation only.
- **REQUIRES_POWER_CYCLE_OR_DESTRUCTIVE_TEST:** receiver/profile persistence.
  No reset or power cycle is implied for any other remaining gate.
- **REQUIRES_PUBLIC_API_OR_DESIGN_CONTRACT:** none. Bounded responsiveness for
  each enabled ROS component is now proven by the current image. Receiver
  transport/freshness, NTRIP/RTCM, corrections, and RTK remain independent
  diagnostics and never collapse into Docker health.
- **REQUIRES_IMAGE_PUBLICATION:** publish the Kilted and Lyrical amd64+arm64
  image indexes from an immutable release tag and verify their registry digests
  and attached SBOM/provenance attestations. Publication is not authorized for
  this batch and receives no credit from the implemented workflow alone.
- **ALREADY_PROVEN_BUT_UNMARKED:** none. The support snapshot/export and
  runtime-identity gates are now checked only after focused implementation and
  validation; all other unchecked gates retain their separate evidence need.

The native-arm64 gate is now checked from a native Kilted build and inspected
runtime on a physical aarch64 Raspberry Pi, including both no-device lifecycle
and a least-privilege live UM982 serial path. BuildKit/QEMU remains separate
packaging evidence; Lyrical-native and caster/network coverage were not inferred.

The robot Docker gate is checked from the exact current Kilted arm64 image on
the real robot: selected u-blox-only mapping, non-root/non-privileged bridge
runtime, live advancing fix, protected runtime-only NTRIP and valid RTCM
forwarding/correction health, clean SIGINT stop, and exact legacy restoration.
The 2026-09-07 mower bag independently records a natural Float-to-Fixed
transition with advancing observations, fresh solution timestamps, and healthy
NTRIP/RTCM correction context; the corrected passive collector also observed
Float-to-Fixed on the same current image without mower motion or reconfiguration.

- **Software closeout complete (2026-09-06):** no open v0.7 gate has an unfinished
  software prerequisite. Remaining acceptance requires receiver/power-cycle,
  long-duration, or registry publication evidence. The Docker quick-start,
  production deployment, serial/device permissions, and ROS2 integration
  guidance are complete in [`docs/ros2_docker.md`](docs/ros2_docker.md).
- **Completed release-quality increment (2026-09-04):** the production image
  now carries the standard OCI title, description, version, revision, source,
  and created labels. CI supplies `CREATED` from the checked-out source commit
  timestamp and checks every label plus the runtime version/revision environment
  values. The existing ROS diagnostics and `~/get_snapshot` response now add
  `universal_gnss/runtime_identity` (version, revision, ROS distro, configured
  receiver family) without changing any public message type or health meaning.
  Omitted revision/created build inputs remain empty OCI metadata; the runtime
  diagnostic reports absent values as `unknown`, never as invented values.
- **Completed deterministic CI increment (2026-09-04):** the same Kilted and
  Lyrical amd64 matrix now checks non-root user, tini entrypoint, `SIGINT`, the
  intentionally process-only receiver/NTRIP healthcheck, OCI identity, absent
  secret-like image environment names, installed operator tools, receiver/NTRIP
  ELF dependency resolution, no development trees, and both checked startup
  exits (missing parameters `1`, unsupported schema `2`). This strengthens an
  existing completed build/runtime contract and does not alter release counts.
- **HARDWARE_REQUIRED:** long-run and source/incarnation validation; UGA-126
  transport-incarnation cutoff; and
  UGA-170's receiver-model reset matrix. The proven UM982 USB-loss contract is
  documented there; it requires container recreation and profile replay.
- **Native-arm64 proven (2026-09-05):** native Kilted build/runtime, bounded
  no-device lifecycle, and a live least-privilege UM982 serial path passed on a
  physical aarch64 Raspberry Pi. This does not claim Lyrical-native or caster
  coverage.
- **PROVEN — external-LAN:** physical robot/second-RPi discovery and distinct
  nonce payloads passed in both directions, followed by different-domain zero
  discovery and zero payload. Unmodified default-bridge multicast failed; the
  sole minimal alternative retained bridge mode and used explicit external
  unicast locators with UDP 36662/36663. Host networking was not used, domain
  IDs are not a security boundary, and this separate matrix receives no release
  checkbox credit.

Phase-E reconciliation (2026-09-05): clean container stop/start, unexpected
main launch-process exit with `unless-stopped` recovery, Docker daemon restart,
and host reboot/autostart all restored the exact external configuration and
fresh healthy u-blox runtime under the sole by-id grant. No operator receiver
provisioning replay was needed. An isolated receiver-node SIGKILL instead left
the container running but unhealthy with restart count 0, and operator
`docker kill` exited 137/OOM false but remained stopped with restart count 0;
those failures remain explicit and are not substituted for crash/reboot PASS
evidence. No USB hotplug/incarnation or receiver persistence is inferred.
Serial renumbering needs an actual renumbering; swap needs a physical receiver
swap; persistence needs a deliberate power-cycle/persistent-profile matrix;
RTK Fixed is opportunistic; UGA-126 needs an explicit old-byte exclusion proof.

Phase-F reconciliation (2026-09-05): the selected u-blox by-id persisted while
its tty and major:minor changed across physical USB loss/replug. The existing
container did not recover the re-enumerated device grant and remained
GNSS-stale despite Docker process health; recreation restored fresh advancing
GNSS under the same one-device, non-root, non-privileged contract. During a
deliberate physical swap, the absent expected u-blox by-id caused Docker startup
to fail explicitly while the distinct UM982 remained unopened. Both receivers
and the exact legacy Mowgli GPS baseline were restored. Because moving the
UM982 power-cycled it, its already-established 14-command runtime-only profile
was replayed on the second Pi with zero persistent/reset commands before fresh
transport was accepted; this confirms replay, not persistence. This closes only
the serial-renumbering and F9P/UM982 swap/recovery gates. UGA-126 remains
PARTIAL: there was no tagged pending A from incarnation N, correlated N+1
request B, or direct proof that late A bytes cannot enter trusted state.
- **MowgliNext-required:** robot and downstream deployment validation only;
  neither is exercised by this release-scope work.
- **Deferred beyond v0.7:** the non-ROS API/control surface, generic WebUI,
  BlueOS runtime/Bazaar work, and `arm/v7` support decision unless explicitly
  brought into a later release scope.

The Docker healthcheck intentionally proves only that launch-managed processes
are alive. Receiver transport, fresh observations, NTRIP connectivity, RTCM
flow/semantic health, and RTK state remain independent diagnostics and must
not be inferred from Docker health.


### v0.8.0 — BlueOS extension

`v0.8.0` follows the production container milestone directly. The BlueOS
extension must be a thin deployment/integration layer over the same Universal
GNSS container/core. Receiver parsing, NTRIP, configuration semantics,
provenance, correction health, and safety rules must remain owned by Universal
GNSS.

BlueOS packaging / lifecycle:

- [ ] define BlueOS extension architecture against the `v0.7.x` container contract
- [ ] extension metadata/manifest
- [ ] BlueOS-compatible image build and release pipeline
- [ ] `arm64` BlueOS target validation
- [ ] development/test path for `amd64`
- [ ] install/update/remove behavior
- [ ] persistent settings across extension upgrades
- [ ] restart/recovery behavior through the BlueOS extension lifecycle
- [ ] prepare extension-store/repository publication assets and documentation

BlueOS hardware integration:

- [ ] serial receiver discovery/access through BlueOS
- [ ] least-privilege hardware permissions
- [ ] receiver hotplug/reconnect
- [ ] F9P validation
- [ ] UM98x validation
- [ ] receiver swap validation without stale identity/configuration state

BlueOS configuration UI:

- [ ] receiver discovery and identity view
- [ ] receiver/profile configuration
- [ ] NTRIP endpoint/mountpoint configuration
- [ ] secure NTRIP credential entry/storage path
- [ ] rover/base/runtime profile controls where supported
- [ ] configuration plan/preview before apply
- [ ] explicit apply result/error reporting
- [ ] restart/reconnect controls where safe
- [ ] import/export deployment configuration

BlueOS monitoring UI:

- [ ] solution type / RTK Float/Fixed state
- [ ] observation age/freshness
- [ ] accuracy/DOP/satellite status where available
- [ ] correction transport/flow/semantic health displayed separately
- [ ] caster/source/station identity
- [ ] receiver identity/model/firmware
- [ ] parser/transport diagnostics
- [ ] container/service health
- [ ] downloadable support snapshot/log bundle

BlueOS integration API:

- [ ] consume the versioned non-ROS API introduced for `v0.7.0`
- [ ] no duplicated GNSS parser/configuration logic in the extension
- [ ] no dependency on ROS2 for normal BlueOS operation
- [ ] define optional ROS2 bridge enablement separately
- [x] optional MAVLink integration is a separate external adapter contract
  rather than coupling it to core GNSS behavior

BlueOS validation:

- [ ] clean install on supported BlueOS hardware
- [ ] upgrade from previous extension version
- [ ] receiver reconnect
- [ ] NTRIP reconnect
- [ ] BlueOS restart
- [ ] extension/container restart
- [ ] host reboot
- [ ] caster/mountpoint/source change
- [ ] F9P <-> UM98x swap
- [ ] long-run correction/RTK validation
- [ ] confirm no stale receiver/correction state survives lifecycle transitions

## Immediate correctness

- [ ] runtime arbitration between streaming traffic and config traffic
- [ ] production-safe failure handling and rollback expectations
- [x] live receiver identity / model / firmware metadata in discovery and planning output

## Universal GNSS core tasks

- [x] continue capability/profile consistency cleanup between built-in receiver profiles and driver support beyond the current Unicore model-aware signal-group gating
- [x] correction age estimation
- [x] runtime state CSV export
- [x] JSON schema stabilization/versioning
- [x] compare two receivers/logs
- [x] generate additional sanitized test logs
- [x] generic speed/course runtime contract for VTG
- [x] generic GNSS wall-clock/date runtime contract for ZDA
- [ ] finalize the deprecation/removal plan for compatibility fields
  `heading_deg`, `heading_accuracy_deg`, and `dual_antenna_heading` after
  `v0.6.x`
- [ ] extend RTCM semantic observations beyond `1005` / `1006` / `1230` / MSM summary
- [x] `gnss_replay` timing mode outside the ROS2 replay node
- [x] TLS support, including bounded/cancellable NTRIP handshake setup
- [x] client certificate authentication
- [x] custom CA certificate support
- [x] UDP transport
- [x] multi-caster support
- [x] local caster / base mode support

## ROS2 package tasks

- [x] expose receiver identity / firmware / model metadata
- [x] extend planner/report layer into ROS2
- [x] operator observability review
- [x] snapshot/export surface
- [x] ROS2 CI coverage
- [x] keep Kilted green
- [x] validate Lyrical
- [ ] validate Humble/Jazzy
- [ ] arm64 validation
- [ ] long-run validation
- [ ] receiver restart validation
- [x] GNSS reconnect validation
- [x] NTRIP reconnect validation
- [ ] USB serial renumbering validation
- [ ] F9P ↔ UM982 swap validation

## Receiver-specific backends

### u-blox

- [ ] complete portable factory_reset support
- [ ] survey-in support
- [ ] MON-SPAN

### Unicore

- [ ] broader Unicore binary `N4` semantic decode beyond `BESTNAVB` /  `PVTSLNB`
- [ ] raw observations
- [ ] conservative `AGCA` threshold interpretation if a safe generic policy emerges

### Quectel

- [ ] Quectel dedicated backend audit (`PQTM` / `PAIR`, parser, RTK mapping, config engine)
- [ ] runtime mapping
- [ ] keep Quectel work separate from generic NMEA unless the message is standard NMEA


### Septentrio

- [ ] Septentrio dedicated backend audit (`SBF`, PVT/status, satellite/RF, config/session)
- [ ] runtime/status
- [ ] configuration/session


## Downstream integration tasks

Downstream GUI, install, and operator-workflow issues should stay out of the
Universal GNSS core backlog unless they expose a missing portable feature or a
bug in this repository.

- [ ] Validate Universal GNSS -> `navsat_to_absolute_pose`
- [ ] Validate Universal GNSS -> `localization_monitor`
- [ ] Validate Universal GNSS -> Nav2
- [ ] Validate Universal GNSS -> mower bringup stack
- [ ] MowgliNext onboarding / GUI / operator workflow validation
- [ ] static accuracy validation
- [ ] short waypoint mission validation
- [ ] long waypoint mission validation
- [ ] full Nav2 mission validation
- [ ] verify localization stability during RTK Float/Fixed transitions

## Runtime quality

- [ ] GNSS confidence score
- [ ] RTK confidence score
- [ ] RF quality score
- [ ] correction quality score

## Documentation / Quality

- [x] repair `scripts/agent/checkpoint_audit.py` compact-manifest parsing and
  shared-checkpoint ownership detection; `--check` expands all 205 UGA records,
  treats only stable IDs in checkpoint filenames as ownership, and retains real
  duplicate detection
- [ ] contributor architecture guide
- [ ] parser writing guide
- [ ] sanitizer builds
- [ ] clang-format
- [ ] clang-tidy
- [ ] cppcheck
- [ ] coverage report