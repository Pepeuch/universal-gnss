# ESP-NOW RTCM filter — ACTIVE

Status: PARTIAL / HARDWARE_REQUIRED outside the qualified A–E scope.
Canonical status: [TODO](../../../../TODO.md). Branch `feat/espnow-rtcm-filter`,
Base `1548a94aadce5f2045783d91aad85107c2347937`; local integration commits authorized,
Implementation/test/tool commit: `c5c6e05aec78688950f95a0904de49b71835053c`.
Documentation closeout is separate; Git owns the exact current HEAD.
Push requires fresh user approval.
Validated compiled source tree: `3e50b2720587d1ef5857dcfa066a85ed875bdfb4`.

The [contract](../../../../embedded/esp32/ESPNOW_RTCM_FILTER.md) owns semantics,
bounds and software evidence; the [field report](../../../../embedded/esp32/ESPNOW_RTCM_FILTER_FIELD_20261230.md)
owns exact hardware baseline, A–E results, safeguards and interpretation limits.
Do not repeat either analysis without changed dependencies or contradictory evidence.

Software PASS reused: 117 ASan/UBSan,25 browser,10 capture-tool tests,4 SDK catalogue
variants with reproducible rebuilds. S3 filter9752B PSRAM, fixed cap12288B,8frames/300ms;
internal control/snapshot128B. Default transparent; metadata/NTRIP independent;
common linked-MSM cadence only, no headers/CRC rewriting or MSM conversion.

User authorized bounded real A–E preparation/execution after the software report.
A–E PASS on 2026-12-30: 1008 C3 CRC-valid frames;857 stable frames byte-matched,
170 complete stable MSM chains; no stable partial chain/unmatched bytes. A has
202/202 interior reference frames recovered. B/C voluntary MSM drops72/152.
D uses1006(10),1230, excludes1033; E verifies exact NVS policy CRC/generation218
and actual reboot, without policy reapplication before capture. Five publisher
settings unchanged. Zero new TX/invalid/drop/admission failure during each window.
Boundary/alignment gaps remain recorded; do not claim a whole-run loss-free link.

Fresh16MiB S3 backup independently verified; only current application0x20000 updated
with SHA256429df628cecfe18ecda159e7a6c7505231ba0ee9c371aa631d4192fa3d335be6.
Protected Flash verified; original TLS identity retained. C3 never flashed/configured.
S3 new application remains installed; operator NTRIP settings restored and flowing,
filter requested/applied off, empty held buffer,9752B retained by design. Final
148155B free/43008B largest,pressureNormal; no failed allocation observed in diagnostics.
Minimum sampled147371B (143.9KiB), largest43008B; historical boot min remains separate.
Helpers stopped, serial ownership released, two temporary containers removed.

Private working evidence pointer: `.agent/checkpoints/ESPNOW-FIELD-PRIVATE-PATH`;
raw captures/Flash/NVS/config/keys never versioned. Local working checkpoint:
`.agent/checkpoints/ESPNOW_FIELD_PREPARATION.md`. Old Nov20 capture remains C3
post-radio output, not an exhaustive source reference.

Finalization adds only one focused ASan/UBSan regression,
`embedded_configuration_undo-neutralize` (PASS), proving an existing empty config
patch preserves all logical values/secrets/journal/pairing and makes rollback
idempotent. Production blobs still match the compiled tree above; broad software
or hardware validation was not replayed. No isolated erase-previous API exists.
An authenticated no-value-change save was not reached on the S3; no config write
occurred. Last authenticated history remains219/218, previous still BENCH; do
not invoke Undo. Procedure and revision/reconnection caveats are in the contract.
No further login guessing, raw NVS writes, flash or C3 operation is authorized.

Local closure: clang-format-21 (18 files), Python syntax, diff whitespace,149
local Markdown targets, generated backlog and checkpoint audits PASS. Reviewed35
files, no known private credential/endpoint/capture/temporary-config inclusion.
Completion metrics remain unchanged. Review-ready PR summary is local-only:
`.agent/checkpoints/ESPNOW_RTCM_FILTER_PR.md`.

Remaining: user approval before push and remote PR creation;
no further hardware action automatically. Other source/receiver contexts, RTK and
endurance remain
unqualified. Historical SRAM/PSRAM campaign stays closed and its failures retained.
Extra C3 Relay app-partition overflow still exists on main/candidate, outside catalogue.
No release/roadmap/audit completion counters changed. Protected lifecycle branch
untouched. No submodules. Exact next step: present the local commits and PR
summary, then await push approval; do not repeat the successful validations. Shared lifecycle stays ACTIVE with the canonical PARTIAL
status; private working state remains LOCAL_ONLY.
