#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-only
"""Controlled LAN RTCM fixture; synthetic payloads, never connect it to a GNSS input.

Config and control files are operator-private. Only the configured S3 address is
accepted. Control defaults to zero frames; no firmware, radio or NVS operations.
Run on the Linux host used for USB capture: payload clocks are CLOCK_MONOTONIC_NS
from that host, not ESP timestamps. Requires the existing check_rtcm_usb.py module.
"""
import argparse
import asyncio
import base64
import importlib.util
import json
import os
from pathlib import Path
import struct
import time
import uuid

MARKER=b'UGRB'


def next_deadline(previous, now, period):
    """Advance the fixed schedule, skipping missed slots without a catch-up burst."""
    following=previous+period
    missed=0 if following>now else int((now-following)/period)+1
    return following+missed*period,missed


class SourceLedger:
    """Bounded attempt ledger: TCP drain completion is not receiver delivery."""
    def __init__(self, run_id, clock_id, capacity=16384):
        if not run_id or not clock_id or capacity <= 0:
            raise ValueError('fixture run/clock identity and positive capacity required')
        self.run_id, self.clock_id, self.capacity = run_id, clock_id, capacity
        self.entries = []
        self.overflow = False

    def begin(self, frame, connection):
        if len(self.entries) >= self.capacity:
            self.overflow = True
            raise ValueError('source ledger capacity exhausted; accounting incomplete')
        _, sequence, sent = identity(frame)
        entry = dict(run_id=self.run_id, clock_id=self.clock_id, connection=connection,
                     sequence=sequence, sent_ns=sent, bytes=len(frame), state='attempted')
        self.entries.append(entry)
        return entry


async def send_source(writers, frame, stats, ledger=None):
    if not writers:
        raise ValueError('no source connection')
    if ledger is not None:
        stats['source_inflight'] = 1
    try:
        for writer in list(writers):
            entry = ledger.begin(frame, writers[writer]) if ledger is not None else None
            try:
                # write() may transmit bytes before drain times out. Preserve attempt.
                writer.write(frame)
                await asyncio.wait_for(writer.drain(), 1)
            except BaseException as error:
                if entry is not None:
                    entry['state'] = 'ambiguous'
                    entry['error'] = type(error).__name__
                if isinstance(error, TimeoutError):
                    stats['source_write_timeouts'] += 1
                raise
            if entry is not None:
                entry['state'] = 'drained'
        stats['source_frames'] += 1
        stats['source_bytes'] += len(frame)
    finally:
        if ledger is not None:
            stats['source_inflight'] = 0


def make_frame(crc, message, sequence, payload_size):
    if message not in (1005,1077,1087) or not 22<=payload_size<=1023:
        raise ValueError('unsupported synthetic frame')
    body=bytearray(payload_size)
    body[:2]=bytes((message>>4,(message&15)<<4))
    body[2:22]=MARKER+struct.pack('>QQ',sequence,time.monotonic_ns())
    raw=bytes((0xd3,payload_size>>8,payload_size&255))+body
    return raw+crc(raw).to_bytes(3,'big')


def identity(frame):
    if len(frame)<28 or frame[5:9]!=MARKER:raise ValueError('not a resource fixture frame')
    sequence,sent=struct.unpack('>QQ',frame[9:25])
    return ((frame[3]<<4)|(frame[4]>>4)),sequence,sent


def acknowledge_control(stats, control, require_run_id=False):
    """Called sequentially after drain. Host pause is not firmware quiescence."""
    rate = control.get('frames_per_second', 0)
    request = control.get('request_id')
    if type(rate) not in (int, float) or not 0 <= rate <= 100:
        raise ValueError('rate budget')
    if stats['source_inflight']:
        raise ValueError('cannot acknowledge control during a source write')
    if require_run_id and (control.get('run_id') != stats['run_id'] or not request):
        raise ValueError('OOM control must identify this run and request')
    if request is not None and (not isinstance(request, str) or not 1 <= len(request) <= 100):
        raise ValueError('control request identity')
    if control.get('stop') and rate:
        raise ValueError('stop requires paused source')
    if require_run_id:
        history = stats.setdefault('control_history', [])
        signature = [rate, control.get('payload_size', 32), bool(control.get('stop'))]
        if history and history[-1][0] == request:
            if history[-1][1] != signature:
                raise ValueError('request identity reused with a different command')
        else:
            if any(item[0] == request for item in history) or len(history) >= 128:
                raise ValueError('request identity reused or control budget exceeded')
            history.append([request, signature])
    stats['control_ack'] = request
    stats['frames_per_second'] = rate
    return rate


def write_snapshot(output, stats):
    temporary = output.with_name(output.name + '.' + uuid.uuid4().hex)
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(stats, stream)
    os.replace(temporary, output)


async def serve(config_path,control_path,output,checker,run_id=None,oom_ledger=False):
    config=json.loads(config_path.read_text())
    token=config['test_token']
    if len(token)<12:raise ValueError('unique test-only credential required')
    peer=config['peer'];bind=config['bind'];base=config['port']
    if not 1024<=base<=65530:raise ValueError('unprivileged consecutive ports required')
    stats={'source_connections':0,'source_frames':0,'source_bytes':0,'rejected':0,
           'source_write_timeouts':0,'source_schedule_misses':0,'failure':None,
           'first_source_ns':None,'last_source_ns':None,
           'publishers':[{'connections':0,'frames':0,'bytes':0,'crc_errors':0,'types':{},'first_sequence':None,'last_sequence':None,'latency_us':[]} for _ in range(5)]}
    if oom_ledger and not run_id:
        raise ValueError('OOM ledger requires an explicit unique run ID')
    run_id = run_id or uuid.uuid4().hex
    # Payload times and capture times are comparable only within this host boot.
    clock_id = Path('/proc/sys/kernel/random/boot_id').read_text().strip() if oom_ledger else None
    ledger = SourceLedger(run_id, clock_id) if oom_ledger else None
    stats.update(run_id=run_id, clock_id=clock_id, control_ack=None,
                 frames_per_second=0, source_inflight=0, ledger=ledger.entries if ledger else [],
                 ledger_overflow=False)
    if oom_ledger:
        # Refuse reuse of historical evidence before opening a listener.
        fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
    control={};source_writers={};sequence=0

    async def connection(reader,writer,slot):
        nonlocal stats
        try:
            if writer.get_extra_info('peername')[0]!=peer:
                stats['rejected']+=1;return
            header=await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'),6)
            if len(header)>4096:raise ValueError('header budget')
            if slot<0:
                authorization=base64.b64encode(('ug-resource-test:'+token).encode())
                if not header.startswith(b'GET /UGRESOURCE ') or b'Authorization: Basic '+authorization not in header:
                    raise ValueError('source credentials')
                writer.write(b'ICY 200 OK\r\n\r\n');await asyncio.wait_for(writer.drain(),2)
                stats['source_connections']+=1;source_writers[writer]=stats['source_connections']
                while await reader.read(4096):
                    pass
            else:
                expected=('SOURCE '+token+' /UGRESOURCE'+str(slot)+'\r\n').encode()
                if not header.startswith(expected):raise ValueError('publisher credentials')
                writer.write(b'ICY 200 OK\r\n');await writer.drain()
                sample=stats['publishers'][slot];sample['connections']+=1
                parser=checker.RtcmReader()
                while True:
                    data=await reader.read(4096)
                    if not data:break
                    try:frames=parser.feed(data)
                    except ValueError:sample['crc_errors']+=1;break
                    for frame in frames:
                        message,seq,sent=identity(frame)
                        sample['frames']+=1;sample['bytes']+=len(frame)
                        sample['types'][str(message)]=sample['types'].get(str(message),0)+1
                        if sample['first_sequence'] is None:sample['first_sequence']=seq
                        sample['last_sequence']=seq
                        if len(sample['latency_us'])<4096:sample['latency_us'].append((time.monotonic_ns()-sent)/1000)
        except (ValueError,TimeoutError,asyncio.IncompleteReadError,ConnectionError,OSError):
            stats['rejected']+=1
        finally:
            source_writers.pop(writer,None);writer.close()
            try:await asyncio.wait_for(writer.wait_closed(),2)
            except (OSError,ConnectionError,TimeoutError):pass

    listeners=[]
    for slot in range(-1,5):
        listeners.append(await asyncio.start_server(lambda r,w,s=slot:connection(r,w,s),bind,base+slot+1,limit=4096))
    until=time.monotonic()+900
    next_frame=time.monotonic();next_snapshot=0
    try:
        while time.monotonic()<until:
            if control_path.exists():control=json.loads(control_path.read_text())
            size=control.get('payload_size',32)
            rate=acknowledge_control(stats,control,require_run_id=oom_ledger)
            if control.get('stop'):break
            if rate and source_writers and time.monotonic()>=next_frame:
                message=(1005,1077,1087)[sequence%3]
                frame=make_frame(checker.crc24q,message,sequence,size);sequence+=1
                await send_source(source_writers,frame,stats,ledger)
                sent=time.monotonic_ns()
                if stats['first_source_ns'] is None:stats['first_source_ns']=sent
                stats['last_source_ns']=sent
                next_frame,missed=next_deadline(next_frame,time.monotonic(),1/rate)
                stats['source_schedule_misses']+=missed
            elif not rate or not source_writers:
                next_frame=time.monotonic()
            if time.monotonic()>=next_snapshot:
                write_snapshot(output,stats)
                next_snapshot=time.monotonic()+.5
            # Wake at the next frame deadline, rather than quantizing e.g. 45 Hz
            # to a 10 ms polling grid. Do not claim the requested rate as achieved.
            await asyncio.sleep(min(.01,max(0,next_frame-time.monotonic())) if rate and source_writers else .01)
    except Exception as error:
        stats['failure']=type(error).__name__
        raise
    finally:
        stats['ledger_overflow']=ledger.overflow if ledger else False
        for server in listeners:server.close()
        for writer in source_writers:writer.close()
        write_snapshot(output,stats)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--control',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--checker',type=Path,required=True)
    parser.add_argument('--oom-ledger',action='store_true',help='bounded per-write OOM ledger and run-bound controls')
    parser.add_argument('--run-id',help='unique qualification run identity (default: UUID)')
    args=parser.parse_args()
    spec=importlib.util.spec_from_file_location('rtcm_checker',args.checker)
    checker=importlib.util.module_from_spec(spec);spec.loader.exec_module(checker)
    asyncio.run(serve(args.config,args.control,args.output,checker,args.run_id,args.oom_ledger))

if __name__=='__main__':main()
