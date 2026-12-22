# ESP32 resource lifecycle — bounded closure and remaining qualification
Lifecycle: ACTIVE
Status: PARTIAL
Scope: DEPLOYMENT / VALIDATION
Validation: HARDWARE_REQUIRED

The SRAM/PSRAM campaign is closed in its qualified isolated Ethernet scope.
Overall qualification remains PARTIAL. The 100-transition Ethernet PASS and the
corrected 20 fps recovery PASS are complete. No new physical campaign is planned
on this branch.

The **28 November 2026** physical 64 KiB OOM scenario on exact nonpublishable BIN
`91365772f294fda95841bf7ce9503c02afc9a307630ffa14d5eb22bf7325c160` passed all seven
criteria. One private refusal and input `bad_alloc`, cleanup to zero allocations/bytes
before retry, new input and caster connections with 43/43 RTCM frames, exact caster
retirement ACK and final SDK/TLSF integrity. Normal `c679b274…` and original user
configuration and identities verified. HTTPS with pinned certificate, NTRIP flow and
radio startup restored. Journal `RESTORED`, `restore_required=false`; C3 untouched.
The first USB preflight stop is retained, with zero OOM injection in that attempt.

The 22 December offline review matched the raw console snapshots to the archived
records and revalidated the complete emission ledger and restoration. See the
[OOM report](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_OOM_INSTRUMENTATION.md#résultat-physique-du-28-novembre-2026).
The earlier `cde106…` remains NO-GO. Do not replay the OOM, header or helper tests.
113 native ASan/UBSan, 141 Python and 39 targeted historical PASS results are retained.
The final ordinary stop retained 182 owner allocations (13 734 B requested). This
one cycle gives no leak verdict. The 76 KiB largest block measured at both ends was
not tracked continuously during the pulse.

## Baseline, invariants and retained evidence

Branch `perf/esp32-resource-lifecycle`, HEAD `dc0de642aa69424501f1f2e30e20dfb169e11a96`.
PR60 main source `dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9`, uninstrumented tree
`50f5e582127b355421cf27658e50580d4ec1b06b`. No submodules. Committed core/protocol
sources remain unchanged; no new GNSS, ROS2, WebUI or radio feature in this finding.

Normal implementation: private1MiB PSRAM TLSF/no fallback SRAM; exact router
withdrawal ACK; retained inactive owners; internal12KiB I/O and10KiB helper stacks;
called noinline/non-tail Xtensa recovery boundary; UART ISR IRAM; radio PSRAM
payload; Wi-Fi B/CPU automatic. Guards96/32 and48/16KiB unchanged. No Rust/TOE,
C3 Relay or authentication optimization. Firmware instrumentation is fault-only.

Do not repeat or reinterpret historical results:

- Prior software/sanitizer/QEMU evidence is on its recorded exact sources, not
  physical qualification of the new image.
- Nominal902/902 C3 and60/60 HTTPS PASS is a bounded older window, not100-cycle
  acceptance. Historical sampled internal126667B/largest34816B; target150KiB unmet.
- Historical activation22/42 transitions:three negative MAC callbacks after accepted
  send; no simultaneous C3 proof establishes their cause. Recovery11/11 separate.
- Historical mixed-network 100-transition attempt: FAIL, three MAC failures,
  zero C3 frames and zero validated transitions. Burst: FAIL, TCP writer timeout
  despite 151 CRC-valid C3 frames. These are separate from the Ethernet-only PASS.
- Header cancellation PASS341.530ms; helper PASS227.291ms before5s timeout. Not proof
  of full TLS handshake. Retain without replay.
- FIFO A1/B/A2:intermittent overflow, causality indeterminate; suppressing census
  was not a qualified fix. Investigation closed unless decisive new evidence.
- Final-source old64K cde106 was installed but no injection success was proved.
  Subsequent normal application/configuration restoration was verified. Do not
  substitute older ea269 evidence for the 28 November qualification.
-24November ROM read-only verification and bounded C3 recovery CLOSED: exact normal
  S3c679/C3d8 images, partitions/NVS/association and passive new reception verified.
  Wider return window128 transmission failures remains OPEN, cause undetermined.
  Reset near10:52UTC also undetermined; not attributed to memory/watchdog.
- Last historical normal-resource sample:internal148923B/largest43008B/PSRAMfree7220852B,
  boot minimum83516B below96KiB. Not a current28November hardware measurement.
  Actual peripherals/configuration must be rechecked before any authorized test.

Durable references:
[architecture/exception evidence](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE.md),
[qualification and recovery history](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_QUALIFICATION_20261121.md),
[FIFO investigation](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_RESUME_20261121.md),
[24November preflight](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_PREFLIGHT_20261124.md).
Private Flash/NVS/keys/credentials/traces remain outside version control; local
checkpoints index their preserved evidence. No history or proof was overwritten.

## Interrupted Ethernet campaign

The 22 December Ethernet-only run stopped during OFF of cycle 12 when both host
containers exited with code 137. Eleven cycles and 23 transitions are validated,
36/36 CRC-valid RTCM frames per output across twelve executed pulses. The smallest
sampled internal block was 77 824 B and the least sampled free SRAM was 180 311 B.
Stability over 50 cycles remains NON QUALIFIED and overload/recovery was not run.
Restoration PASS, original logical NVS configuration and identities verified and
pinned HTTPS, NTRIP and radio returned. Journal disarmed, S3 normal exact app,
C3 untouched. See the [partial report](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_MEMORY_PROTOCOL.md#exécution-partielle-du-22-décembre-2026).

## Detached Ethernet campaign

A PASS: 50 cycles, 100 transitions, 150/150 RTCM frames per output, one boot.
Warm medians 182439→182443 B internal, 77824→77824 B largest, and
7207736→7207736 B free PSRAM. B overload FAIL: one TCP source drain timeout,
149 drained writes, one ambiguous, 56 CRC-valid frames per output at stop.
20 fps recovery remained NON QUALIFIED. Restored S3 app/configuration and services
verified after container stop, restoration journal disarmed. The earlier partial
run is retained. [Detached campaign report](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_MEMORY_PROTOCOL.md#série-autonome-après-redémarrage-du-pc).

## Independent TCP recovery attempt

One authorized S3 run reproduced the source drain timeout (150 drained, one
ambiguous; 55 exact valid frames per output observed). Both caster clients closed
and all seven endpoints were observed OFF, but `ConnectionResetError` on the old
fixture source failed the retirement gate. No new recovery connection or 20 fps
pulse. Guard samples stayed green; the two detailed retired heap samples were not
reached. Configuration/identities and normal app verified restored, journal
disarmed and original services confirmed after runner stop. A PASS and B overload
FAIL retained. [Consolidated result](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_TCP_RECOVERY.md#résultat-de-la-campagne-physique-unique).

## Terminal result of the corrected recovery campaign

One authorized S3 run. Overload remains FAIL (147 drained writes and one ambiguous
source timeout). The old source reset was observed 122.253 ms after OFF send and
accepted as a non-graceful close of the expected connection only. All endpoints
OFF, zero residual sockets and handlers, ledger and counters unchanged. Equal
retired samples: 184675 B internal free, 77824 B block, 997632 B arena free. Fresh
recovery PASS: 800/800 RTCM frames per output at 20 fps for 40 s, no duplicate or
schedule miss, HTTPS 60/60. The final arena retains more than at the earlier OFF
checkpoint. Long-term stability after repeated saturation is not established.
Original settings/identities/normal app and service return verified; container
stopped, journal disarmed, zero cleanup errors. See the [terminal report](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_TCP_RECOVERY.md#résultat-unique-avec-le-banc-corrigé).

## Integration handoff

The committed branch and origin/main have identical source trees. origin/main
is two merge commits ahead. The local closeout diff retains the guarded OOM
instrumentation, reproducible host bench and qualification reports. The FIFO
comparator and phase timing are removed from the proposed firmware. The historical
diagnostic trees, images, measurements and scripts remain archived.
[Archives and scope](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_RESUME_20261121.md#instrumentation-et-traçabilité-des-deux-variantes).

Keep 100 frames/s saturation (FAIL), retention across repeated overloads,
continuous largest-block minima, intermittent FIFO overflow and mixed UART/radio
coexistence open. TODO and ROADMAP record their disposition. No qualification is
carried from the failed attempts to the passed Ethernet scenarios. Review and
authorize the source-only integration first. Any new hardware work needs its own
scope and authorization. Private archives remain LOCAL_ONLY. No progress counter
changes.
