#!/usr/bin/env python3
"""Read-only RTCM chain inventory. Output aggregates/hashes, never coordinates or bytes."""
import argparse
import csv
from datetime import datetime
from collections import Counter
import hashlib
import json
from pathlib import Path


def crc24q(data):
    crc = 0
    for byte in data:
        crc ^= byte << 16
        for _ in range(8):
            crc = (crc << 1) ^ (0x1864CFB if crc & 0x800000 else 0)
    return crc & 0xFFFFFF


def frames(data):
    offset = 0
    while offset + 6 <= len(data):
        if data[offset] != 0xD3 or data[offset + 1] & 0xFC:
            offset += 1
            continue
        size = ((data[offset + 1] & 3) << 8) + data[offset + 2] + 6
        frame = data[offset:offset + size]
        if len(frame) != size or crc24q(frame[:-3]) != int.from_bytes(frame[-3:], 'big'):
            offset += 1
            continue
        yield frame
        offset += size


def msm_header(frame):
    payload = frame[3:-3]
    if len(payload) < 2:
        return None
    message = int.from_bytes(payload[:2], 'big') >> 4
    if not (107 <= message // 10 <= 113 and 1 <= message % 10 <= 7):
        return None
    # Common header through the satellite and signal masks is 169 bits.
    if len(payload) * 8 < 169:
        return {'type': message, 'short': True}
    bits = int.from_bytes(payload, 'big')
    def read(offset, length):
        return (bits >> (len(payload) * 8 - offset - length)) & ((1 << length) - 1)
    return {'type': message, 'station': read(12, 12), 'epoch': read(24, 30),
            'more': read(54, 1), 'iods': read(55, 3), 'constellation': message // 10}


def analyze(data, arrival_ms=None):
    types, chain_types = Counter(), Counter()
    valid = short = broken = pending_bytes = 0
    pending = []
    station = iods = None
    epochs = {}
    groups = []
    max_frames = max_bytes = max_span = over_200 = pending_total = 0
    start_ms = None
    for frame_index, frame in enumerate(frames(data)):
        if not pending:
            pending_total = 0
            start_ms = arrival_ms[frame_index] if arrival_ms else None
        valid += 1
        message = int.from_bytes(frame[3:5], 'big') >> 4 if len(frame) >= 8 else 0
        types[message] += 1
        header = msm_header(frame)
        if header is None:
            if pending:
                pending_bytes += len(frame)
                pending_total += 1
                max_frames = max(max_frames, pending_total)
                max_bytes = max(max_bytes, pending_bytes)
            continue
        if header.get('short'):
            short += 1
            if pending:
                broken += 1
                pending, epochs, pending_bytes = [], {}, 0
            continue
        constellation = header['constellation']
        if pending and (station != header['station'] or iods != header['iods'] or
                        (constellation in epochs and epochs[constellation] != header['epoch'])):
            broken += 1
            pending, epochs, pending_bytes = [], {}, 0
            pending_total = 0
            start_ms = arrival_ms[frame_index] if arrival_ms else None
        station, iods = header['station'], header['iods']
        epochs[constellation] = header['epoch']
        pending.append(header['type'])
        pending_total += 1
        pending_bytes += len(frame)
        max_frames = max(max_frames, pending_total)
        max_bytes = max(max_bytes, pending_bytes)
        if not header['more']:
            if start_ms is not None:
                span = arrival_ms[frame_index] - start_ms
                max_span = max(max_span, span)
                over_200 += span > 200
            groups.append(tuple(pending))
            chain_types[','.join(map(str, pending))] += 1
            pending, epochs, pending_bytes = [], {}, 0
    return {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
            'valid_frames': valid, 'types': dict(sorted(types.items())),
            'short_msm_headers': short, 'observed_terminated_chains': len(groups),
            'broken_boundaries': broken, 'unterminated_tail': bool(pending),
            'maximum_observed_frames_per_chain': max_frames,
            'maximum_received_chain_span_ms': max_span if arrival_ms else None,
            'received_chains_over_200ms': over_200 if arrival_ms else None,
            'maximum_observed_chain_bytes_including_interleaved': max_bytes,
            'observed_chain_types': dict(sorted(chain_types.items())),
            'hypothetical_exclude_1087': {
                'whole_chains_rejected': sum(1087 in group for group in groups),
                'other_msm_frames_rejected_with_them': sum(sum(t != 1087 for t in group)
                                                         for group in groups if 1087 in group)},
            'limitations': ['Received chains may already lack frames; a terminator does not prove completeness.',
                            'RTCM byte streams alone do not measure monotonic arrival intervals.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', nargs='+', type=Path)
    parser.add_argument('--csv', type=Path, help='C3 capture sidecar; CRC-valid rows must match frame order')
    args = parser.parse_args()
    for path in args.capture:
        data = path.read_bytes()
        arrival = None
        if args.csv:
            rows = [r for r in csv.DictReader(args.csv.open()) if r['crc_ok'] == '1']
            captured = list(frames(data))
            assert len(rows) == len(captured), 'sidecar frame count mismatch'
            for row, frame in zip(rows, captured):
                assert int(row['rtcm_type']) == int.from_bytes(frame[3:5], 'big') >> 4
                assert int(row['payload_bytes']) == len(frame) - 6
            arrival = [datetime.fromisoformat(r['timestamp_utc']).timestamp() * 1000 for r in rows]
            assert all(a <= b for a,b in zip(arrival,arrival[1:])), 'sidecar clock moved backwards'
        print(json.dumps({'file': path.name, **analyze(data, arrival)}, indent=2))


if __name__ == '__main__':
    main()
