# C3 recovery verification after interrupted Resource Lifecycle staging
Lifecycle: CLOSED
Status: IMPLEMENTED
Scope: VALIDATION

## Contract and bounded closure —24 November2026

Close only the recovery finding: establish actual firmware/partitions/NVS against
private references, preserve association/identity/settings, and return the existing
applications to normal execution with passive C3 reception. Radio loss-free/load
qualification is a separate Resource Lifecycle criterion, not closed here.

Explicit user authorization covered ROM reads and brief necessary restarts only.
Stable USB/efuse identities verified, exclusive serial ownership checked before
each read. No stub upload, Flash/NVS write command, rekey or config mutation.

Exact S3 app SHA256
`c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f`;
exact C3 app SHA256
`d8a354d155c5056e4eeb86b95bac7d707bd2d6ea85d0643dc1ea6c804f14a743`.
Applications/bootloaders/partition tables and post-NVS prefix match backups.
Full S3 configuration/auth/TLS identity and all C3 rover blobs match originals;
pairing CRC, crossed peer addresses, key and channel agree, without disclosure.

Normal existing apps resumed;103 new CRC-valid C3 frames observed after restart,
HTTPS verified with original certificate, NTRIP flowing, services running. Serial
owners released and HTTPS checked after closure. Both devices preserved.

**Not a global PASS:** wider post-return window has128 new transmission failures;
existing logs include four negative MAC callbacks. Keep this as an OPEN/PARTIAL
qualification failure in the active Resource Lifecycle handoff. No cause assumed,
no repeat-until-pass and no new independent RF investigation. Old10:52 reset cause
also remains undetermined from the available evidence.

## Evidence and invalidation

[Current report and minimal plan](../../../../docs/analysis/ESP32_RESOURCE_LIFECYCLE_PREFLIGHT_20261124.md).
Local recovery checkpoint indexes private ROM/NVS comparisons, capture and logs.
No binary, key, private identity or NVS data versioned. Reopen only for changed
firmware/configuration/device identity or contradictory recovery evidence.
No commit/push authorization; this closure changes no release-completion metric.
