#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-only
"""Offline OOM bench primitives. No serial, HTTP, subprocess or flash adapter.

The existing cde106 image lacks the required observations. The separately built
instrumented image has an explicit exact-artifact gate. Neither CLI path can
launch a physical qualification. Socket operations
accept an already-owned transport, never open a connection themselves.
"""
import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import time
import uuid

FAULT_APP = 'cde106bb06fd940a251527a3a2ba252bdf5bcd22d07c42e541865bc96ff20e0c'
NORMAL_APP = 'c679b274f8f18038cb1ae94f810d8704093e57dac379c3254203d816d7b17c1f'
EVIDENCE_APP = '91365772f294fda95841bf7ce9503c02afc9a307630ffa14d5eb22bf7325c160'
EVIDENCE_ELF = '328ec050405a8d1f7d3f1849f25f54c7483cbe8f2381b9fc181ee94d55b33207'
EVIDENCE_TREE = '9003a98e3dc5ad5da9f62b2232675c23fa849056'
SOURCE = 'dfb158e7aac3d23dabf9f5a3707dd2e40e6900d9'
TREE = '50f5e582127b355421cf27658e50580d4ec1b06b'
BLOCKERS = (
    'No atomic input-owner cleanup snapshot before retry, independent of disable.',
    'No acknowledged firmware I/O/helper quiescence before bundled heap walks.',
)


class ProofError(ValueError):
    """Missing, contradictory or cross-incarnation evidence; never a PASS."""


class Deadline:
    def __init__(self, seconds, clock=time.monotonic):
        if isinstance(seconds, bool) or not math.isfinite(seconds) or not 0 < seconds <= 120:
            raise ValueError('deadline must be finite, positive and at most 120 s')
        self.clock = clock
        self.end = clock() + seconds

    def remaining(self):
        value = self.end - self.clock()
        if value <= 0:
            raise TimeoutError('absolute deadline expired')
        return value

    def receive(self, transport, limit):
        transport.settimeout(self.remaining())
        try:
            block = transport.recv(limit)
        except socket.timeout as error:
            raise TimeoutError('transport deadline expired') from error
        # A peer trickling bytes must not reset the total deadline.
        self.remaining()
        if not block:
            raise EOFError('peer closed connection')
        return block


def wait_until(probe, deadline, sleep=time.sleep):
    """Every adapter call receives the remaining total budget, not a new timeout."""
    while True:
        result = probe(deadline.remaining())
        remaining = deadline.remaining()
        if result:
            return result
        sleep(min(0.05, remaining))


def caster_header(transport, deadline, limit=4096):
    """Bounded complete header, strict success, preserving first RTCM bytes."""
    data = bytearray()
    while True:
        data.extend(deadline.receive(transport, 1024))
        boundary = data.find(b'\r\n\r\n')
        if boundary >= 0:
            if boundary + 4 > limit or data[:boundary] != b'ICY 200 OK':
                raise ProofError('invalid caster response')
            return bytes(data[boundary + 4:])
        if len(data) >= limit:
            raise ProofError('caster header budget exceeded')


class TraceWindow:
    """Only new, complete records count; truncation/replacement is an error."""
    FATAL = ('cpp_terminate', 'unwind_return', 'Guru Meditation',
             'Task watchdog got triggered', 'Interrupt wdt timeout', 'ESP-ROM:', 'rst:')

    def __init__(self, baseline):
        if baseline and not baseline.endswith(b'\n'):
            raise ProofError('trace baseline must end at a complete record')
        self.baseline = baseline
        self.previous = baseline
        self.fresh = b''

    def update(self, full_trace):
        if len(full_trace) > 4 * 1024 * 1024:
            raise ProofError('trace budget exceeded; preserve raw data separately')
        if not full_trace.startswith(self.previous):
            raise ProofError('trace replaced or truncated')
        self.previous = full_trace
        self.fresh = full_trace[len(self.baseline):]
        text = self.fresh.decode('utf-8', errors='replace')
        if any(marker.lower() in text.lower() for marker in self.FATAL):
            raise ProofError('fatal/reset marker in qualification window')
        return len(re.findall(r'^UG_MEM owner_catch=0 kind=bad_alloc\r?$',
                              text[:text.rfind('\n') + 1], re.MULTILINE))


class BootWindow:
    """Intersect host-observation bounds for one ELF/boot, never compare clocks directly."""
    def __init__(self, elf):
        self.elf = elf
        self.origin = None
        self.last_uptime = -1
        self.last_host_end = -1

    def observe(self, elf, uptime_us, begin_ns, end_ns):
        if (elf != self.elf or type(uptime_us) is not int or uptime_us < self.last_uptime
                or begin_ns > end_ns or begin_ns < self.last_host_end):
            raise ProofError('wrong firmware, reordered sample or reboot')
        candidate = (begin_ns - uptime_us * 1000, end_ns - uptime_us * 1000)
        if self.origin is not None:
            candidate = (max(candidate[0], self.origin[0]), min(candidate[1], self.origin[1]))
        if candidate[0] > candidate[1]:
            raise ProofError('boot origin changed')
        self.origin = candidate
        self.last_uptime = uptime_us
        self.last_host_end = end_ns


def pause_ack(snapshot, *, run_id, request_id):
    """Host-source quiescence only; does NOT establish firmware quiescence."""
    if (snapshot.get('run_id') != run_id or snapshot.get('control_ack') != request_id
            or snapshot.get('frames_per_second') != 0 or snapshot.get('source_inflight') != 0
            or snapshot.get('failure') or snapshot.get('ledger_overflow') is not False):
        raise ProofError('source pause not acknowledged and drained')


def pulse_ledger(before, after, *, run_id, pause_before, pause_after):
    """Return ALL attempts between two distinct acknowledged pauses.

    before must be an independently saved JSON snapshot, not an alias of the live
    fixture's mutable list. Never select entries by expected received sequences.
    """
    if not pause_before or not pause_after or pause_before == pause_after:
        raise ProofError('distinct pause request IDs required')
    pause_ack(before, run_id=run_id, request_id=pause_before)
    pause_ack(after, run_id=run_id, request_id=pause_after)
    if (not before.get('clock_id') or before['clock_id'] != after.get('clock_id')
            or type(before.get('source_connections')) is not int
            or before['source_connections'] < 1
            or before['source_connections'] != after.get('source_connections')):
        raise ProofError('source/host incarnation changed during recovery pulse')
    prefix, complete = before.get('ledger'), after.get('ledger')
    if (not isinstance(prefix, list) or not isinstance(complete, list)
            or complete[:len(prefix)] != prefix or len(complete) <= len(prefix)):
        raise ProofError('pulse ledger empty, truncated or historical prefix replaced')
    return complete[len(prefix):]


def delivery(ledger, received, *, run_id, source_connection, connection_before_oom,
             clock_id, pending_bytes=0):
    """Exact validated (sequence,sent_ns,bytes) list, no count-only/clock assumptions.

    ledger is the complete pulse_ledger suffix, not the entire injection history.
    received must come from the strict CRC24Q parser. ledger records include write
    attempts and drain outcomes: a timed-out write may already have arrived. A new
    caster connection is mandatory; old socket EOF after source change is normal.
    """
    if source_connection <= connection_before_oom or pending_bytes:
        raise ProofError('no new source incarnation or incomplete RTCM')
    selected = []
    for entry in ledger:
        if entry['run_id'] != run_id or entry['clock_id'] != clock_id:
            raise ProofError('fixture incarnation or host clock changed')
        if entry['connection'] != source_connection:
            raise ProofError('frame provenance changed during recovery pulse')
        if entry['state'] != 'drained':
            raise ProofError('ambiguous/failed write, not a proven delivered frame')
        selected.append((entry['sequence'], entry['sent_ns'], entry['bytes']))
    if not selected or selected != received or len({s[0] for s in selected}) != len(selected):
        raise ProofError('missing, duplicated, reordered or stale recovery frames')
    if any(b[0] != a[0] + 1 for a, b in zip(selected, selected[1:])):
        raise ProofError('source sequence gap')
    return len(selected)


def new_caster(previous, connect, deadline):
    """Never keep the pre-OOM socket across source replacement."""
    if previous is not None:
        previous.close()
    current = connect(deadline.remaining())
    if current is previous:
        raise ProofError('reused pre-OOM caster socket')
    try:
        first_bytes = caster_header(current, deadline)
    except BaseException:
        current.close()
        raise
    return current, first_bytes


@dataclass(frozen=True)
class CleanupProof:
    refusal_before: int
    refusal_after: int
    new_catches: int
    cleanup_after_catch: bool
    input_live: int
    input_bytes: int
    before_retry: bool
    before_disable: bool
    withdrawn: bool
    quiescence_ack: bool
    integrity_sdk: bool
    integrity_arena: bool
    sdk_failures_before: int
    sdk_failures_after: int

    def require(self):
        counters = (self.refusal_before, self.refusal_after, self.new_catches, self.input_live,
                    self.input_bytes, self.sdk_failures_before, self.sdk_failures_after)
        if any(type(value) is not int or value < 0 for value in counters):
            raise ProofError('missing or invalid allocation counters')
        if (self.sdk_failures_after != self.sdk_failures_before
                or self.refusal_after <= self.refusal_before or self.new_catches < 1
                or self.input_live != 0 or self.input_bytes != 0
                or not all((self.cleanup_after_catch, self.before_retry, self.before_disable,
                            self.withdrawn, self.quiescence_ack, self.integrity_sdk,
                            self.integrity_arena))):
            raise ProofError('allocation failure/cleanup/quiescent integrity not proven')


def parse_oom_snapshot(text):
    """Parse one console envelope; missing/duplicated/torn diagnostic rows fail."""
    if len(text) > 65536:
        raise ProofError('OOM envelope budget exceeded')
    sections = {}
    destinations = {}
    expected = {
        'version': {'version','boot','sequence','cleanups','overflow','sdk_failures','uptime_us','elf'},
        'cleanup': {'cleanup','revision','link','source','begin_us','end_us',
                    'caught_bad_alloc','owner_released','live','bytes','refusals'},
        'check': {'check','revision','state','begin_event','end_event','begin_us','end_us',
                  'observed_revision','link','off','helper_idle','jobs','closed','exposed',
                  'stable','sdk','arena'},
        'destination': {'destination','withdrawal','acknowledged'},
    }
    for line in text.splitlines():
        if not line.startswith('UG_OOM '):
            continue
        pairs = line[7:].split()
        kind = pairs[0].split('=')[0] if pairs else ''
        if kind == 'requested':
            continue  # Request ACK is separate; caller supplies its verified new request ID.
        if kind not in expected:
            raise ProofError('unknown OOM diagnostic record')
        raw = {}
        for pair in pairs:
            if '=' not in pair:
                raise ProofError('malformed OOM diagnostic field')
            key, value = pair.split('=',1)
            if key in raw:
                raise ProofError('duplicate OOM diagnostic field')
            raw[key] = value
        if raw.keys() != expected[kind]:
            raise ProofError('incomplete OOM diagnostic fields')
        row = {}
        for key, value in raw.items():
            if key == 'elf':
                if not re.fullmatch('[0-9a-f]{16}',value): raise ProofError('invalid ELF identity')
                row[key] = value
            elif key == 'boot':
                if not re.fullmatch('[0-9a-f]{16}',value): raise ProofError('invalid boot nonce')
                row[key] = int(value,16)
            else:
                if not re.fullmatch('[0-9]+',value): raise ProofError('invalid OOM integer')
                row[key] = int(value)
        if kind == 'destination':
            index = row['destination']
            if index not in range(1,7) or index in destinations:
                raise ProofError('duplicate/invalid destination observation')
            destinations[index] = row
        elif kind in sections:
            raise ProofError('multiple OOM snapshots in one envelope')
        else:
            sections[kind] = row
    if sections.keys() != {'version','cleanup','check'} or len(destinations) != 6:
        raise ProofError('OOM snapshot incomplete')
    sections['destinations'] = destinations
    return sections


def _verify_quiescent_check(snapshot, *, request_id, revision, after_event=0,
                            after_us=0, required_exposed=0):
    q = snapshot['check']
    root = snapshot['version']
    if (q['check'] != request_id or q['state'] != 3
            or q['revision'] != revision or q['observed_revision'] != revision
            or q['jobs'] != 127 or q['closed'] != 127
            or any(q[key] != 1 for key in ('off','helper_idle','stable','sdk','arena'))
            or q['exposed'] & ~126 or q['exposed'] & required_exposed != required_exposed
            or not after_event < request_id < q['begin_event'] < q['end_event'] <= root['sequence']
            or not after_us <= q['begin_us'] <= q['end_us'] <= root['uptime_us']):
        raise ProofError('fresh quiescent integrity request/revision not proven')
    for index, row in snapshot['destinations'].items():
        if q['exposed'] & (1 << index):
            if not row['withdrawal'] or row['acknowledged'] != row['withdrawal']:
                raise ProofError('exact destination retirement not proven')


def verify_instrumented_oom(before, cleaned, final, *, expected_elf, request_id,
                            refusals_before, input_revision, observation_windows,
                            initial_request_id, initial_revision, final_revision):
    """Evidence-only gate. No device operations and no hardware verdict from mocks.

    refusals_before is mandatory, from the actual allocator baseline before pulse;
    not a default zero or the previous cleanup's historical counter. CRC recovery
    and restoration remain separate requirements of the complete physical bench.
    """
    if (type(refusals_before) is not int or refusals_before < 0
            or type(input_revision) is not int or input_revision <= 0
            or type(request_id) is not int or request_id <= 0
            or type(initial_request_id) is not int or initial_request_id <= 0
            or type(initial_revision) is not int or type(final_revision) is not int
            or not 0 < initial_revision < input_revision < final_revision):
        raise ProofError('fresh allocation-refusal baseline required')
    roots = [item['version'] for item in (before,cleaned,final)]
    if len(observation_windows) != 3:
        raise ProofError('three host-bounded observations required')
    origin = BootWindow(expected_elf)
    for row, window in zip(roots, observation_windows):
        if len(window) != 2 or any(type(value) is not int or value < 0 for value in window):
            raise ProofError('invalid host observation clock bounds')
        origin.observe(row['elf'], row['uptime_us'], *window)

    boot = roots[0]['boot']
    if not boot or any(r['version'] != 1 or r['boot'] != boot or r['overflow'] != 0
                       or r['elf'] != expected_elf for r in roots):
        raise ProofError('wrong diagnostic image/boot/version or overflow')
    if not roots[0]['uptime_us'] <= roots[1]['uptime_us'] <= roots[2]['uptime_us']:
        raise ProofError('firmware restarted or observations reordered')
    if any(r['sdk_failures'] != roots[0]['sdk_failures'] for r in roots):
        raise ProofError('unexpected SDK allocation failure')
    _verify_quiescent_check(before, request_id=initial_request_id, revision=initial_revision)
    c = cleaned['cleanup']
    q = final['check']
    if (roots[1]['cleanups'] != roots[0]['cleanups'] + 1
            or roots[2]['cleanups'] != roots[1]['cleanups'] or final['cleanup'] != c
            or not roots[0]['sequence'] < c['cleanup'] <= roots[1]['sequence']
            or c['revision'] != input_revision or not c['source']
            or c['caught_bad_alloc'] != 1 or c['owner_released'] != 1
            or c['live'] != 0 or c['bytes'] != 0 or c['refusals'] <= refusals_before
            or not roots[0]['uptime_us'] <= c['begin_us'] <= c['end_us'] <= roots[1]['uptime_us']):
        raise ProofError('fresh post-cleanup/pre-retry owner proof missing or ambiguous')
    _verify_quiescent_check(final, request_id=request_id, revision=final_revision,
                            after_event=roots[1]['sequence'], after_us=c['end_us'],
                            required_exposed=1 << 6)  # This protocol MUST exercise the local caster.
    return {'cleanup_event':c['cleanup'], 'integrity_request':request_id,
            'integrity_duration_us':q['end_us'] - q['begin_us'], 'hardware_qualified':False}


RESTORE_STEPS = ('stop_source', 'close_clients', 'stop_fixture', 'retire_test_endpoints',
                 'restore_normal_app', 'restore_original_config', 'verify_normal_return')


class RestoreJournal:
    """Durable restoration obligation BEFORE the first mutation.

    Not a physical adapter. Callbacks are supplied only by a separately authorized
    controller. SIGKILL/power loss cannot execute finally: an armed journal stays
    pending and must be resumed with fresh identity/ownership/prewrite guards.
    No success is inferred from an old completed step; verification reruns on resume.
    """
    def __init__(self, path, data):
        self.path, self.data = Path(path), data

    @classmethod
    def arm(cls, path, *, label, normal_app, fault_app, backup_sha256, config_sha256):
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{5,100}', label):
            raise ValueError('unique label required')
        for digest in (normal_app, fault_app, backup_sha256, config_sha256):
            if not re.fullmatch(r'[0-9a-f]{64}', digest):
                raise ValueError('exact artifact digests required')
        data = dict(label=label, normal_app=normal_app, fault_app=fault_app,
                    backup_sha256=backup_sha256, config_sha256=config_sha256,
                    restore_required=True, attempts=[], status='ARMED')
        parent = Path(path).parent.stat()
        if parent.st_uid != os.getuid() or parent.st_mode & 0o077:
            raise ValueError('restoration journal requires a private owned directory')
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream); stream.flush(); os.fsync(stream.fileno())
        journal = cls(path, data)
        journal._sync_directory()
        return journal

    @classmethod
    def resume(cls, path):
        return cls(path, json.loads(Path(path).read_text()))

    def _sync_directory(self):
        fd = os.open(self.path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def save(self):
        temporary = self.path.with_name(self.path.name + '.' + uuid.uuid4().hex)
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as stream:
            json.dump(self.data, stream); stream.flush(); os.fsync(stream.fileno())
        os.replace(temporary, self.path)
        self._sync_directory()

    def restore(self, actions):
        """Independent actions attempted, dependent configuration restore fail-closed.

        Callbacks must honor their Deadline, use fresh identity/exclusive-port and
        prewrite guards, and return True only on independently verified completion.
        The normal app MUST be verified before original radio/network settings can
        be re-enabled. SIGKILL leaves the durable current step/obligation pending.
        """
        errors = []
        completed = set()
        for name in RESTORE_STEPS:
            self.data['current_step'] = name
            self.save()  # persist intent before a potentially interruptible action
            if name == 'restore_original_config' and 'restore_normal_app' not in completed:
                errors.append({'step': name, 'error': 'NormalImageNotVerified'})
                continue
            try:
                if actions[name](Deadline(120)) is not True:
                    raise ProofError('restoration step not independently verified')
                completed.add(name)
            except BaseException as error:
                # Persist classes only: exception strings may contain credentials.
                errors.append({'step': name, 'error': type(error).__name__})
            self.data['completed_this_attempt'] = sorted(completed)
            self.save()
        self.data['attempts'].append(errors)
        self.data['restore_required'] = bool(errors) or len(completed) != len(RESTORE_STEPS)
        self.data['status'] = 'RESTORE_REQUIRED' if self.data['restore_required'] else 'RESTORED'
        self.data['current_step'] = None
        self.save()
        return errors


def guarded_experiment(journal, experiment, restore_actions):
    """Simulatable orchestration, not a hardware launcher or acceptance verdict."""
    result = None
    failure = None
    try:
        result = experiment()
    except BaseException as error:
        failure = type(error).__name__
    finally:
        errors = journal.restore(restore_actions)
    return dict(status='FAIL' if failure or errors else 'SCENARIO_RETURNED',
                primary_error=failure, restoration_errors=errors, result=result,
                hardware_qualified=False)


def assess_artifacts(directory):
    """Offline exact allowlist; never authorizes a physical action or publication."""
    directory = Path(directory)
    evidence = json.loads((directory / 'build-evidence.json').read_text())
    app = (directory / 'universal-gnss-esp32.bin').read_bytes()
    digest = hashlib.sha256(app).hexdigest()
    common = (evidence.get('publishable') is False and
              evidence.get('flags') == '-DUG_NETWORK_ARENA_BYTES=65536 -DUG_NETWORK_ALLOCATION_TEST=1')
    if digest == EVIDENCE_APP:
        elf = (directory / 'universal-gnss-esp32.elf').read_bytes()
        if (not common or len(app) != 1597664 or hashlib.sha256(elf).hexdigest() != EVIDENCE_ELF
                or app[176:184].hex() != EVIDENCE_ELF[:16]
                or evidence.get('source_tree') != EVIDENCE_TREE
                or evidence.get('source_sha') != 'dc0de642aa69424501f1f2e30e20dfb169e11a96'
                or evidence.get('variant') != 'oom-evidence-v1' or evidence.get('modified') is not True):
            raise ProofError('unrecognized diagnostic artifact/provenance')
        return dict(verdict='GO_PROTOCOL_REVIEW', app_sha256=digest, elf_prefix=app[176:184].hex(),
                    diagnostic_protocol=1, publishable=False, hardware_executed=False,
                    hardware_qualified=False, reasons=['Physical execution requires separate authorization, fresh backup and verified restoration.'])
    if (not common or digest != FAULT_APP or len(app) != 1593952
            or app[176:184].hex() != '6ac837888dc84a3d'
            or evidence.get('source_sha') != SOURCE or evidence.get('source_tree') != TREE
            or evidence.get('variant') != 'fault64k'):
        raise ProofError('unrecognized fault artifact/provenance')
    return dict(verdict='NO-GO', app_sha256=FAULT_APP, elf_prefix=app[176:184].hex(),
                reasons=list(BLOCKERS), hardware_executed=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifacts', type=Path, help='read existing local artifacts only')
    args = parser.parse_args(argv)
    try:
        report = assess_artifacts(args.artifacts) if args.artifacts else dict(
            verdict='NO-GO', reasons=list(BLOCKERS), hardware_executed=False)
    except (ValueError, OSError, KeyError) as error:
        report = dict(verdict='NO-GO', reasons=['Artifact verification failed: ' + type(error).__name__],
                      hardware_executed=False)
    print(json.dumps(report, indent=2))
    return 0 if report['verdict'] == 'GO_PROTOCOL_REVIEW' else 2  # Never performs device operations.


if __name__ == '__main__':
    raise SystemExit(main())
