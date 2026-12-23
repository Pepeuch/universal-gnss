"""Offline regression of the OOM bench. Never accesses devices or opens sockets."""
import asyncio
from dataclasses import replace
import json
import copy
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch, AsyncMock

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import resource_oom_bench as bench
import resource_test_caster as fixture
from check_rtcm_usb import RtcmReader, crc24q


class Clock:
    def __init__(self): self.value = 0
    def __call__(self): return self.value
    def sleep(self, seconds): self.value += seconds


class Socket:
    def __init__(self, blocks, clock=None, cost=0):
        self.blocks = iter(blocks); self.closed = False
        self.timeouts = []; self.clock = clock; self.cost = cost
    def recv(self, size):
        if self.clock: self.clock.value += self.cost
        block = next(self.blocks, b'')
        if isinstance(block, BaseException): raise block
        return block
    def settimeout(self, value): self.timeouts.append(value)
    def close(self): self.closed = True


class OomTransportTests(unittest.TestCase):
    def test_eof_in_empty_or_fragmented_header_is_terminal(self):
        for blocks in ([b''], [b'ICY 200', b'']):
            with self.subTest(blocks=blocks), self.assertRaises(EOFError):
                bench.caster_header(Socket(blocks), bench.Deadline(1))

    def test_timeout_does_not_become_eof_or_success(self):
        with self.assertRaises(TimeoutError):
            bench.caster_header(Socket([socket.timeout()]), bench.Deadline(1))

    def test_slow_trickle_has_absolute_deadline(self):
        clock = Clock(); transport = Socket([b'I'] * 20, clock, .4)
        with self.assertRaises(TimeoutError):
            bench.caster_header(transport, bench.Deadline(1, clock))
        self.assertLessEqual(clock.value, 1.21)
        self.assertGreater(transport.timeouts[0], transport.timeouts[-1])

    def test_invalid_deadlines_rejected(self):
        for value in (0, -1, float('nan'), float('inf'), 121, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                bench.Deadline(value)

    def test_header_bound_and_auth_failure(self):
        for data in (b'x' * 4096, b'HTTP/1.1 401 Unauthorized\r\n\r\n',
                     b'ICY 200 OK\r\nX: ' + b'x' * 4096 + b'\r\n\r\n'):
            with self.subTest(length=len(data)), self.assertRaises(bench.ProofError):
                bench.caster_header(Socket([data]), bench.Deadline(1))

    def test_source_change_replaces_socket_and_preserves_initial_rtcm(self):
        old = Socket([]); new = Socket([b'ICY 200', b' OK\r\n\r\n\xd3\x00'])
        def connect(timeout):
            self.assertTrue(old.closed); self.assertGreater(timeout, 0); return new
        actual, prefix = bench.new_caster(old, connect, bench.Deadline(1))
        self.assertIs(actual, new); self.assertEqual(prefix, b'\xd3\x00')

    def test_failed_replacement_closes_new_socket(self):
        new = Socket([b''])
        with self.assertRaises(EOFError):
            bench.new_caster(None, lambda timeout: new, bench.Deadline(1))
        self.assertTrue(new.closed)

    def test_readiness_poll_bounded_even_if_late_success(self):
        clock = Clock()
        with self.assertRaises(TimeoutError):
            bench.wait_until(lambda timeout: False, bench.Deadline(.2, clock), clock.sleep)
        def late(timeout): clock.sleep(timeout + .1); return True
        with self.assertRaises(TimeoutError):
            bench.wait_until(late, bench.Deadline(.2, clock), clock.sleep)


class OomEvidenceTests(unittest.TestCase):
    def test_trace_only_new_complete_catches_and_fatals_after_catch(self):
        record = b'UG_MEM owner_catch=0 kind=bad_alloc\n'
        trace = bench.TraceWindow(record)
        self.assertEqual(trace.update(record), 0)
        self.assertEqual(trace.update(record + record[:-1]), 0)
        self.assertEqual(trace.update(record + record), 1)
        with self.assertRaises(bench.ProofError): trace.update(record + record + b'Guru Meditation')

    def test_trace_truncation_reset_and_wrong_owner(self):
        for block in (b'UG_MEM cpp_terminate', b'UG_MEM unwind_return', b'ESP-ROM:', b'Task watchdog got triggered'):
            with self.subTest(block=block), self.assertRaises(bench.ProofError):
                bench.TraceWindow(b'').update(block)
        trace = bench.TraceWindow(b'baseline\n')
        with self.assertRaises(bench.ProofError): trace.update(b'replaced\n')
        with self.assertRaises(bench.ProofError): bench.TraceWindow(b'half-record')
        self.assertEqual(bench.TraceWindow(b'').update(b'UG_MEM owner_catch=1 kind=bad_alloc\n'), 0)

    def test_firmware_boot_identity_and_clock_intersection(self):
        boot = bench.BootWindow('abc')
        boot.observe('abc', 1000, 1000000, 1100000)
        boot.observe('abc', 2000, 2000000, 2100000)
        with self.assertRaises(bench.ProofError): boot.observe('abc', 3000, 9000000, 9100000)
        for elf, uptime in (('def', 3000), ('abc', 1)):
            with self.subTest(elf=elf), self.assertRaises(bench.ProofError):
                boot.observe(elf, uptime, 3000000, 3100000)

    def test_pause_requires_consumed_request_and_no_pending_write(self):
        good = dict(run_id='run', control_ack='pause-2', frames_per_second=0,
                    source_inflight=0, failure=None, ledger_overflow=False)
        bench.pause_ack(good, run_id='run', request_id='pause-2')
        for change in ({'control_ack':'pause-1'}, {'run_id':'old'}, {'source_inflight':1},
                       {'frames_per_second':20}, {'failure':'TimeoutError'}, {'ledger_overflow':True}):
            with self.subTest(change=change), self.assertRaises(bench.ProofError):
                bench.pause_ack(good | change, run_id='run', request_id='pause-2')

    def test_cleanup_each_requirement_is_independent(self):
        good = bench.CleanupProof(0, 1, 1, True, 0, 0, True, True, True, True, True, True, 0, 0)
        good.require()
        for field in ('cleanup_after_catch','before_retry','before_disable','withdrawn',
                      'quiescence_ack','integrity_sdk','integrity_arena'):
            with self.subTest(field=field), self.assertRaises(bench.ProofError):
                replace(good, **{field:False}).require()
        for change in ({'refusal_after':0}, {'new_catches':0}, {'input_live':5}, {'input_bytes':302}, {'sdk_failures_after':1}):
            with self.subTest(change=change), self.assertRaises(bench.ProofError):
                replace(good, **change).require()

    def test_absent_sdk_counter_readings_are_not_zero(self):
        with self.assertRaises(TypeError):
            bench.CleanupProof(0,1,1,True,0,0,True,True,True,True,True,True)
        good=bench.CleanupProof(0,1,1,True,0,0,True,True,True,True,True,True,0,0)
        for value in (None, True, -1, '0'):
            with self.subTest(value=value), self.assertRaises(bench.ProofError):
                replace(good,sdk_failures_before=value).require()
        self.assertEqual(bench.TraceWindow(b'').update(b'watchdog_registered=1\n'),0)

    def test_overlapping_source_connections_cannot_prove_provenance(self):
        entry=dict(run_id='run',clock_id='boot',connection=3,sequence=9,
                   sent_ns=109,bytes=262,state='drained')
        with self.assertRaisesRegex(bench.ProofError,'provenance'):
            bench.delivery([entry,entry | {'connection':2}],[(9,109,262)],run_id='run',
                           source_connection=3,connection_before_oom=2,clock_id='boot')

    def test_exact_fresh_frames_not_counts_or_old_connection(self):
        entries = [dict(run_id='run',clock_id='boot',connection=3,sequence=i,
                        sent_ns=100+i,bytes=262,state='drained') for i in (8,9)]
        received = [(8,108,262),(9,109,262)]
        def check(ledger=entries, frames=received, **extra):
            return bench.delivery(ledger,frames,run_id='run',source_connection=3,
                                  connection_before_oom=2,clock_id='boot',**extra)
        self.assertEqual(check(),2)
        for frames in (received[::-1], received[:1], received + received[:1], [(8,99,262), received[1]]):
            with self.subTest(frames=frames), self.assertRaises(bench.ProofError): check(frames=frames)
        for change in ({'state':'ambiguous'}, {'run_id':'old'}, {'clock_id':'other'}, {'connection':2}):
            with self.subTest(change=change), self.assertRaises(bench.ProofError):
                check(ledger=[entries[0] | change, entries[1]])
        with self.assertRaises(bench.ProofError): check(pending_bytes=1)
        with self.assertRaises(bench.ProofError):
            bench.delivery(entries,received,run_id='run',source_connection=3,
                           connection_before_oom=3,clock_id='boot')

    def test_other_connection_attempts_outside_target_sublist_are_not_ignored(self):
        target=dict(run_id='run',clock_id='boot',connection=3,sequence=40,
                    sent_ns=140,bytes=262,state='drained')
        for state in ('drained','ambiguous'):
            other=target | dict(connection=4,sequence=41,sent_ns=141,state=state)
            for ledger in ([target,other],[other,target]):
                with self.subTest(state=state), self.assertRaises(bench.ProofError):
                    bench.delivery(ledger,[(40,140,262)],run_id='run',source_connection=3,
                                   connection_before_oom=2,clock_id='boot')

    def test_pulse_window_is_the_entire_suffix_of_two_acknowledged_pauses(self):
        first=dict(run_id='run',clock_id='boot',control_ack='pause-a',source_inflight=0,
                   frames_per_second=0,failure=None,ledger_overflow=False,source_connections=3,
                   ledger=[{'sequence':1}])
        last=copy.deepcopy(first);last['control_ack']='pause-b';last['ledger'].append({'sequence':2})
        self.assertEqual(bench.pulse_ledger(first,last,run_id='run',pause_before='pause-a',pause_after='pause-b'),[{'sequence':2}])
        for change in ({'ledger':[]},{'ledger':[{'sequence':9},{'sequence':2}]},
                       {'ledger':[{'sequence':1}]},{'source_connections':4},
                       {'clock_id':'another-boot'},{'control_ack':'pause-a'}):
            with self.subTest(change=change), self.assertRaises(bench.ProofError):
                bench.pulse_ledger(first,last | change,run_id='run',pause_before='pause-a',pause_after='pause-b')
        with self.assertRaises(bench.ProofError):
            bench.pulse_ledger(first,last,run_id='run',pause_before='pause-a',pause_after='pause-a')

    def test_rtcm_corruption_stays_fatal(self):
        raw = fixture.make_frame(crc24q,1077,1,256)
        self.assertEqual(RtcmReader().feed(raw), [raw])
        broken = bytearray(raw); broken[30] ^= 1
        with self.assertRaisesRegex(ValueError, 'CRC24Q'): RtcmReader().feed(broken)


class OomFixtureTests(unittest.TestCase):
    def test_control_ack_rejects_inflight_stale_run_and_invalid_stop(self):
        stats=dict(run_id='run',source_inflight=1,control_ack=None)
        command=dict(run_id='run',request_id='pause-1',frames_per_second=0)
        with self.assertRaises(ValueError): fixture.acknowledge_control(stats,command,True)
        self.assertIsNone(stats['control_ack'])
        stats['source_inflight']=0
        for change in ({'run_id':'old'}, {'request_id':None},
                       {'stop':True,'frames_per_second':20}, {'frames_per_second':True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                fixture.acknowledge_control(stats,command | change,True)
        self.assertEqual(fixture.acknowledge_control(stats,command,True),0)
        self.assertEqual(stats['control_ack'],'pause-1')
        with self.assertRaises(ValueError):
            fixture.acknowledge_control(stats,command | {'frames_per_second':20},True)
        fixture.acknowledge_control(stats,command | {'request_id':'pause-2'},True)
        with self.assertRaises(ValueError): fixture.acknowledge_control(stats,command,True)

    def test_fixture_pause_snapshot_uses_mock_listeners_only(self):
        class Server:
            def close(self): pass
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); config=root/'config.json'; control=root/'control.json'; output=root/'result.json'
            config.write_text(json.dumps(dict(test_token='synthetic-unit-credential',peer='192.0.2.1',
                                              bind='192.0.2.2',port=12500)))
            control.write_text(json.dumps(dict(run_id='run',request_id='pause-final',
                                               frames_per_second=0,stop=True)))
            with patch.object(asyncio,'start_server',new=AsyncMock(return_value=Server())) as servers:
                asyncio.run(fixture.serve(config,control,output,None,run_id='run',oom_ledger=True))
            result=json.loads(output.read_text())
            bench.pause_ack(result,run_id='run',request_id='pause-final')
            self.assertEqual(result['ledger'],[])
            self.assertEqual(servers.await_count,6)
            with patch.object(asyncio,'start_server',new=AsyncMock()) as reopened:
                with self.assertRaises(FileExistsError):
                    asyncio.run(fixture.serve(config,control,output,None,run_id='run',oom_ledger=True))
                reopened.assert_not_called()

    def test_partial_write_ambiguity_preserved(self):
        ledger = fixture.SourceLedger('run','boot')
        class Writer:
            def write(self, raw): self.raw = raw
            async def drain(self): raise TimeoutError('already transmitted bytes')
        writer = Writer(); stats = dict(source_frames=0,source_bytes=0,source_write_timeouts=0)
        raw = fixture.make_frame(crc24q,1077,5,256)
        with self.assertRaises(TimeoutError):
            asyncio.run(fixture.send_source({writer:2}, raw, stats, ledger))
        self.assertEqual(RtcmReader().feed(writer.raw),[raw])  # possible despite count=0
        self.assertEqual(stats['source_frames'],0)
        self.assertEqual(stats['source_inflight'],0)
        self.assertEqual(stats['source_write_timeouts'],1)
        self.assertEqual(ledger.entries[0]['sequence'],5)
        self.assertEqual(ledger.entries[0]['state'],'ambiguous')

    def test_successful_write_per_connection_and_bounded_ledger(self):
        class Writer:
            def write(self, raw): pass
            async def drain(self): pass
        writer=Writer(); ledger=fixture.SourceLedger('run','boot',1)
        stats=dict(source_frames=0,source_bytes=0,source_write_timeouts=0)
        raw=fixture.make_frame(crc24q,1077,6,256)
        asyncio.run(fixture.send_source({writer:4},raw,stats,ledger))
        self.assertEqual((stats['source_frames'],stats['source_bytes']),(1,len(raw)))
        self.assertEqual(ledger.entries[0]['connection'],4)
        self.assertEqual(ledger.entries[0]['state'],'drained')
        with self.assertRaises(ValueError): asyncio.run(fixture.send_source({writer:4},raw,stats,ledger))
        self.assertTrue(ledger.overflow)
        self.assertEqual(stats['source_inflight'],0)

    def test_disconnect_or_cancellation_cannot_look_drained(self):
        for error in (ConnectionResetError(), asyncio.CancelledError()):
            class Writer:
                def write(self, raw): pass
                async def drain(self): raise error
            ledger=fixture.SourceLedger('run','boot'); stats=dict(source_frames=0,source_bytes=0,source_write_timeouts=0)
            with self.assertRaises(type(error)):
                asyncio.run(fixture.send_source({Writer():1},fixture.make_frame(crc24q,1005,1,32),stats,ledger))
            self.assertEqual(ledger.entries[0]['state'],'ambiguous')
            self.assertEqual(stats['source_inflight'],0)


class InstrumentedOomTests(unittest.TestCase):
    def snapshots(self):
        def snapshot(uptime, sequence, count):
            root=f'UG_OOM version=1 boot=0123456789abcdef sequence={sequence} cleanups={count} overflow=0 sdk_failures=0 uptime_us={uptime} elf=328ec050405a8d1f'
            cleanup='UG_OOM cleanup=4 revision=8 link=2 source=19 begin_us=1500 end_us=2000 caught_bad_alloc=1 owner_released=1 live=0 bytes=0 refusals=1'
            check='UG_OOM check=5 revision=9 state=3 begin_event=6 end_event=7 begin_us=2500 end_us=2800 observed_revision=9 link=2 off=1 helper_idle=1 jobs=127 closed=127 exposed=64 stable=1 sdk=1 arena=1'
            if count == 0:
                cleanup='UG_OOM cleanup=0 revision=0 link=0 source=0 begin_us=0 end_us=0 caught_bad_alloc=0 owner_released=0 live=0 bytes=0 refusals=0'
                check='UG_OOM check=1 revision=7 state=3 begin_event=2 end_event=3 begin_us=600 end_us=900 observed_revision=7 link=2 off=1 helper_idle=1 jobs=127 closed=127 exposed=0 stable=1 sdk=1 arena=1'
            destinations='\n'.join(f'UG_OOM destination={i} withdrawal={12 if i==6 else 0} acknowledged={12 if i==6 else 0}' for i in range(1,7))
            return bench.parse_oom_snapshot('\n'.join((root,cleanup,check,destinations)))
        return [snapshot(1000,3,0),snapshot(2100,4,1),snapshot(3000,7,1)]

    def verify(self, values):
        return bench.verify_instrumented_oom(*values,expected_elf='328ec050405a8d1f',
                                             request_id=5,refusals_before=0,input_revision=8,
                                             initial_request_id=1,initial_revision=7,final_revision=9,
                                             observation_windows=[(1000000,1100000),(2100000,2200000),(3000000,3100000)])

    def test_complete_simulated_evidence_is_never_hardware_qualification(self):
        result=self.verify(self.snapshots())
        self.assertEqual(result['integrity_duration_us'],300)
        self.assertFalse(result['hardware_qualified'])

    def test_old_check_failed_walk_or_unacknowledged_destination_rejected(self):
        for key,value in (('check',1),('state',1),('sdk',0),('arena',0),('helper_idle',0),
                          ('closed',126),('jobs',123),('stable',0),('off',0),('observed_revision',8)):
            values=self.snapshots();values[-1]['check'][key]=value
            with self.subTest(key=key), self.assertRaises(bench.ProofError):self.verify(values)
        values=self.snapshots();values[-1]['destinations'][6]['acknowledged']=11
        with self.assertRaises(bench.ProofError):self.verify(values)

    def test_post_disable_or_other_no_memory_cleanup_not_accepted(self):
        for key,value in (('caught_bad_alloc',0),('owner_released',0),('live',1),('bytes',40),
                          ('refusals',0),('revision',9),('source',0),('begin_us',999)):
            values=self.snapshots();values[1]['cleanup'][key]=value
            values[2]['cleanup']=copy.deepcopy(values[1]['cleanup'])
            with self.subTest(key=key), self.assertRaises(bench.ProofError):self.verify(values)

    def test_second_oom_wrong_boot_elf_or_sdk_failure_is_not_ignored(self):
        for key,value in (('cleanups',2),('boot',12),('elf','0'*16),('sdk_failures',1),('overflow',1),
                          ('uptime_us',100)):
            values=self.snapshots();values[-1]['version'][key]=value
            with self.subTest(key=key), self.assertRaises(bench.ProofError):self.verify(values)

    def test_initial_integrity_and_used_caster_retirement_are_mandatory(self):
        for key,value in (('check',0),('state',1),('sdk',0),('arena',0),('off',0),('revision',6)):
            values=self.snapshots();values[0]['check'][key]=value
            with self.subTest(key=key), self.assertRaises(bench.ProofError):self.verify(values)
        values=self.snapshots();values[-1]['check']['exposed']=0
        with self.assertRaises(bench.ProofError):self.verify(values)
        values=self.snapshots()
        values[-1]['check']['revision']=values[-1]['check']['observed_revision']=10
        with self.assertRaises(bench.ProofError):self.verify(values)

    def test_fresh_counter_baseline_is_mandatory(self):
        with self.assertRaises(TypeError):
            bench.verify_instrumented_oom(*self.snapshots(),expected_elf='328ec050405a8d1f',
                                         request_id=5,input_revision=8,initial_request_id=1,initial_revision=7,final_revision=9)
        with self.assertRaises(bench.ProofError):
            bench.verify_instrumented_oom(*self.snapshots(),expected_elf='328ec050405a8d1f',
                                         request_id=5,input_revision=8,refusals_before=1,
                                         initial_request_id=1,initial_revision=7,final_revision=9,
                                         observation_windows=[(1000000,1100000),(2100000,2200000),(3000000,3100000)])

    def test_reused_boot_nonce_does_not_hide_changed_boot_origin(self):
        with self.assertRaisesRegex(bench.ProofError,'boot origin'):
            bench.verify_instrumented_oom(*self.snapshots(),expected_elf='328ec050405a8d1f',
                request_id=5,input_revision=8,refusals_before=0,
                initial_request_id=1,initial_revision=7,final_revision=9,
                observation_windows=[(1000000,1100000),(12100000,12200000),(13000000,13100000)])

    def test_incomplete_or_duplicate_console_rows_rejected(self):
        for text in ('UG_OOM version=1', 'x'*65537,
                     'UG_OOM destination=6 withdrawal=1 acknowledged=1\n'*2):
            with self.subTest(length=len(text)),self.assertRaises(bench.ProofError):
                bench.parse_oom_snapshot(text)

    def test_quiescence_walk_has_single_owner_and_no_fault_console_checker(self):
        root=Path(__file__).resolve().parents[2]/'components'
        service=(root/'ug_services/src/ug_network_cooperative.hpp').read_text()
        memory=(root/'ug_platform/src/ug_memory_diagnostics.cpp').read_text()
        self.assertIn('CheckNetworkOomQuiescence();',service)
        self.assertNotIn('heap_caps_check_integrity_all(',memory)
        self.assertNotIn('CheckNetworkArenaIntegrity(',memory)
        self.assertIn('UG_MEM integrity deferred=memory_oom_check',memory)
        self.assertIn('memory oom-check',(root/'ug_platform/src/ug_commission.cpp').read_text())


class OomRestoreTests(unittest.TestCase):
    def arm(self, path):
        return bench.RestoreJournal.arm(path,label='oom-offline-01',normal_app=bench.NORMAL_APP,
                                       fault_app=bench.FAULT_APP,backup_sha256='b'*64,config_sha256='c'*64)

    def actions(self, calls, failing=None):
        def action(name):
            def execute(deadline):
                self.assertGreater(deadline.remaining(),0); calls.append(name)
                if name == failing: raise OSError('private secret must not appear')
                return True
            return execute
        return {name:action(name) for name in bench.RESTORE_STEPS}

    def test_restore_even_after_keyboardinterrupt_and_keep_primary_error(self):
        with tempfile.TemporaryDirectory() as directory:
            journal=self.arm(Path(directory)/'lease.json'); calls=[]
            def interrupted(): raise KeyboardInterrupt()
            result=bench.guarded_experiment(journal,interrupted,self.actions(calls,'stop_fixture'))
            self.assertEqual(result['primary_error'],'KeyboardInterrupt')
            self.assertEqual(calls,list(bench.RESTORE_STEPS))
            self.assertEqual(result['restoration_errors'],[dict(step='stop_fixture',error='OSError')])
            self.assertTrue(bench.RestoreJournal.resume(journal.path).data['restore_required'])
            self.assertNotIn('private secret',journal.path.read_text())
            self.assertFalse(result['hardware_qualified'])

    def test_no_user_radio_config_on_unverified_fault_image(self):
        with tempfile.TemporaryDirectory() as directory:
            journal=self.arm(Path(directory)/'lease.json'); calls=[]
            journal.restore(self.actions(calls,'restore_normal_app'))
            self.assertNotIn('restore_original_config',calls)
            self.assertIn('verify_normal_return',calls)
            self.assertTrue(journal.data['restore_required'])

    def test_crash_pending_lease_and_idempotent_verified_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'lease.json'; self.arm(path)
            # Simulated process loss: no finally was executed.
            journal=bench.RestoreJournal.resume(path)
            self.assertTrue(journal.data['restore_required'])
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            with self.assertRaises(FileExistsError): self.arm(path)
            calls=[]; self.assertEqual(journal.restore(self.actions(calls)),[])
            self.assertFalse(bench.RestoreJournal.resume(path).data['restore_required'])
            self.assertEqual(calls,list(bench.RESTORE_STEPS))

    def test_missing_action_or_false_verification_never_restores(self):
        with tempfile.TemporaryDirectory() as directory:
            journal=self.arm(Path(directory)/'lease.json'); actions=self.actions([])
            del actions['close_clients']; actions['verify_normal_return']=lambda deadline:None
            errors=journal.restore(actions)
            self.assertEqual({e['step'] for e in errors},{'close_clients','verify_normal_return'})
            self.assertTrue(journal.data['restore_required'])

    def test_cli_is_offline_and_no_go_even_without_arguments(self):
        with patch.object(socket,'create_connection',side_effect=AssertionError('network forbidden')):
            with patch('builtins.print') as output:
                self.assertEqual(bench.main([]),2)
            report=json.loads(output.call_args.args[0])
            self.assertEqual(report['verdict'],'NO-GO')
            self.assertFalse(report['hardware_executed'])

    def test_wrong_artifact_is_no_go(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)
            (path/'build-evidence.json').write_text('{}')
            (path/'universal-gnss-esp32.bin').write_bytes(b'wrong')
            with self.assertRaises(bench.ProofError): bench.assess_artifacts(path)


if __name__ == '__main__': unittest.main()
