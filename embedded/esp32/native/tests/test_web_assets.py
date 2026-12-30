"""Execute the embedded browser application against deterministic DOM/fetch mocks.

Host-only requirement: quickjs==1.19.4 (not a firmware dependency).
"""
import json
import re
from pathlib import Path
import unittest
import quickjs

ASSETS = Path(__file__).resolve().parents[2] / 'components/ug_web/assets'


class WebAssets(unittest.TestCase):
    def test_c3_keeps_function_editor_without_radio_filter(self):
        vm = self.make_vm(gnss=False, passwords=False)
        self.login(vm)
        vm.eval("selectTab('network')")
        self.drain(vm)
        self.assertTrue(vm.eval("elements['radio-filter'].hidden"))
        vm.eval("elements.functions.onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/config'&&c.options.method==='POST').length"), 1)
        vm.eval("elements['radio-filter'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/config'&&c.options.method==='POST').length"), 1)

    def test_radio_filter_has_explicit_msm_group_and_independent_metadata(self):
        vm = self.make_vm()
        self.login(vm)
        vm.eval("selectTab('network')")
        self.drain(vm)
        vm.eval("elements['radio-filter-enabled'].checked=true;elements['radio-msm-mode'].value='pass';elements['radio-msm-interval'].value='2';elements['radio-filter-messages'].value='1006(10),1230';elements['radio-filter'].onsubmit();")
        self.drain(vm)
        patch = json.loads(vm.eval("calls.filter(c=>c.path==='/api/config'&&c.options.method==='POST').pop().options.body"))
        self.assertEqual(patch, {'radio': {'filter_enabled': True, 'msm_enabled': True,
                                         'msm_interval_s': 2, 'rtcm_messages': '1006(10),1230'}})
        self.assertFalse(vm.eval("calls.some(c=>c.path.startsWith('/api/radio/pairing/'))"))
        vm.eval("renderStatus({espnow:{filter:{configured_enabled:true,applied_enabled:true,configured_msm_enabled:true,applied_msm_enabled:true,configured_msm_interval_s:2,applied_msm_interval_s:2,last_chain_types:2**6+2**13+2**20+2**41}}})")
        text = vm.eval("elements['radio-filter-state'].textContent")
        self.assertIn('1077 + 1087 + 1097 + 1127', text)
        self.assertIn('cadence commune 2 s', text)
        html = (ASSETS / 'index.html').read_text()
        self.assertIn('Groupes d’observations MSM liés', html)
        self.assertIn('Autres types RTCM : règles indépendantes', html)
        self.assertIn('Les identifiants MSM sont refusés ici', html)
        posts = vm.eval('calls.length')
        vm.eval("elements['radio-msm-interval'].value='1.5';elements['radio-filter'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval('calls.length'), posts)

    def make_vm(self, gnss=True, passwords=True):
        vm = quickjs.Context()
        vm.set_memory_limit(8 * 1024 * 1024)
        vm.set_time_limit(2)
        vm.eval('const hasGnss=' + json.dumps(gnss) + '; const hasPasswordLogin='+json.dumps(passwords)+';')
        vm.eval(r'''
          const elements = {}, calls = [], listeners = {}, timers = new Map(); let timerId = 0;
          const document = {hidden:false,addEventListener(name,fn){listeners[name]=fn;},getElementById(id) {return elements[id] ||= {value:'', textContent:'', hidden:false,setAttribute(){},focus(){},children:[],appendChild(child){this.children.push(child);},replaceChildren(){this.children=[];}};},
                            createElement() {return {click(){},children:[],appendChild(child){this.children.push(child);}};}};
          const blobs=[];class Blob {constructor(parts){this.parts=parts}}
          const URL={createObjectURL(blob){blobs.push(blob.parts.join(''));return 'blob:fixture'},revokeObjectURL(){}};
          const setInterval = () => {};
          const setTimeout = (fn,delay) => {const id=++timerId;timers.set(id,{fn,delay});return id;}, clearTimeout = id => timers.delete(id);
          class AbortController {constructor(){this.signal={};}abort(){}}
          let authRestricted=false, authExpired=false; let hold_selftest = false, release_selftest;
          let hold_ntrip_password=false, release_ntrip_password;
          let hold_commands = false, release_commands;
          let hold_status = false, release_status, pressure = 'normal', hold_events = false, release_events, hold_ntrip_history = false, release_ntrip_history, hold_config_post = false, release_config_post, reject_config_post = false;
          const confirm = () => true;
          const prompt = text => text.includes('REPLACE_TLS_OBJECT') ? 'REPLACE_TLS_OBJECT' : text.includes('DELETE_TLS_OBJECT') ? 'DELETE_TLS_OBJECT' : text.includes('ROLLBACK_CONFIGURATION') ? 'ROLLBACK_CONFIGURATION' : 'SAVE_RECEIVER_CONFIGURATION';
          class FormData {constructor(value){this.value=value;} get(key){return this.value[key] ?? '';}
                          has(key){return Boolean(this.value[key]);}}
          const fetch = async (path, options) => {
            if(authExpired && path==='/api/auth/session')return {ok:false,status:401,text:async()=> 'expired'};
            calls.push({path,options});
            if(path==='/api/auth/login')return {ok:true,status:200,headers:{get:()=> 'application/json'},text:async()=>JSON.stringify({token:'a'.repeat(64),password_change_required:authRestricted})};
            if(path==='/api/auth/logout')return {ok:true,status:200,headers:{get:()=> 'text/plain'},text:async()=> 'closed'};
            if(path.startsWith('/api/ntrip/password/')) {
              const response={ok:true,status:200,headers:{get:()=> 'application/json'},text:async()=>JSON.stringify({password:'stored-'+path.split('/').pop()})};
              if(hold_ntrip_password)return new Promise(resolve=>{release_ntrip_password=()=>resolve(response)});
              return response;
            }
            if(path==='/api/config/portable' || path==='/api/config/portable/preview')return {ok:true,status:200,headers:{get:()=> 'application/json'},text:async()=>JSON.stringify(path.endsWith('preview')?JSON.parse(options.body):UGPortable.defaults('waveshare-s3-eth'))};
            if(path==='/api/config/portable/apply')return {ok:true,status:200,headers:{get:()=> 'text/plain'},text:async()=> 'saved'};
            if (path === '/api/config' && options.method === 'POST') {
              if (hold_config_post) return new Promise(resolve => {
                release_config_post = () => resolve({ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"private":"old-config-session"}'});
              });
              if (reject_config_post) return {ok:false,status:400,headers:{get:()=> 'application/json'},text:async()=>'{"error":"invalid endpoint"}'};
            }
            if (hold_status && path === '/api/gnss/status') return new Promise(resolve => {
              release_status = () => resolve({ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"private":"must-not-reappear"}'});
            });
            if (path === '/api/diagnostics/wire-selftest') {
              if (hold_selftest) return new Promise(resolve => {
                release_selftest = () => resolve({ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"private":"old-selftest-session"}'});
              });
              return {ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"ok":true,"scope":"offline_private_codec_buffers","checks":{"crc_vectors":true}}'};
            }
            if (path === '/api/ntrip/history') {
              if (hold_ntrip_history) return new Promise(resolve => {
                release_ntrip_history = () => resolve({ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"private":"old-ntrip-session"}'});
              });
              return {ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"scope":"volatile_ntrip_transitions_this_boot","events":[{"service":"publisher_0","kind":"failure","error":"response_protocol"}]}'};
            }
            if (path === '/api/gnss/commands') {
              if (hold_commands) return new Promise(resolve => {
                release_commands = () => resolve({ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"private":"old-command-session"}'});
              });
              return {ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"scope":"volatile_gnss_command_results_this_boot","events":[{"purpose":"base_disable","indeterminate":true}]}'};
            }
            if (hold_events && path === '/api/diagnostics/events') return new Promise(resolve => {
              release_events = () => resolve({ok:true,headers:{get:()=> 'application/json'},text:async()=>'{"events":[{"private":"old-session"}]}'});
            });
            const payload = path === '/api/gnss/status' ? {present:true,model:'ZED-F9P',model_verified:true,fix_valid:true,position_stale:false,fix_type:4} : path === '/api/ntrip/runtime' ? {configuration_revision:'7',upstream:{sample_current:false,active:false}} : path === '/api/diagnostics/events' ? {scope:'volatile_service_events_this_boot',events:[{sequence:'3',service:'rtcm_router',kind:'watchdog',error:7}]} : path === '/api/resources' ? {pressure,satellites_allowed:pressure === 'normal',web_mutations_allowed:pressure !== 'critical'} : path === '/api/config/history' ? {generation:'3',previous_generation:'2',previous_available:true,writable:true} : path === '/api/gnss/capabilities' ? {model:'ZED-F9P',model_verified:true,fixed:true,survey_in:true,time_optimization:false,telemetry:true,disable_base:true} : path === '/api/gnss/satellites' ? {available:true,source:'NMEA-GSV',stale:false,satellites:[{svid:2,cn0:45.5}]} : path === '/api/capabilities' ? {password_authentication:hasPasswordLogin,radio_filter:hasGnss,gnss:hasGnss,gnss_allowed_pins:hasGnss?[17,18]:[],publishers:1} : path === '/api/config' ?
              {schema:1,input:'ntrip',gnss:{enabled:false,tx_pin:-1,rx_pin:-1,baud:115200,model:'auto'},upstream:{enabled:false,endpoint:{host:'caster.test',port:2101,mountpoint:'IN',username:'reader',password_set:true,tls:true,ca_file:'nvs://ug_tls/ca',send_gga:false,gga_interval_s:5}},publishers:[{slot:0,enabled:false,endpoint:{host:'output.test',port:2101,mountpoint:'OUT',password_set:true}}]} : {};
            return {ok:true,status:200,headers:{get:()=> 'application/json'},text:async()=>JSON.stringify(payload)};
          };
        ''')
        vm.eval((ASSETS.parents[4]/'docs/flasher/portable.js').read_text())
        vm.eval((ASSETS / 'app.js').read_text())
        self.drain(vm)
        return vm

    def test_one_login_screen_and_no_business_poll_until_authenticated(self):
        vm=self.make_vm()
        self.assertTrue(vm.eval("elements.webui.hidden"))
        self.assertFalse(vm.eval("elements['login-screen'].hidden"))
        self.assertEqual(json.loads(vm.eval('JSON.stringify(calls.map(c=>c.path))')),['/api/capabilities'])
        self.login(vm)
        self.assertFalse(vm.eval('elements.webui.hidden'))
        self.assertTrue(vm.eval("elements['login-screen'].hidden"))
        for tab in ('rtcm','settings','network','gnss','dashboard'):
            vm.eval('selectTab('+json.dumps(tab)+');');self.drain(vm)
            self.assertFalse(vm.eval('elements.webui.hidden'))
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/auth/login').length"),1)
    def test_reboot_or_expired_session_returns_to_single_login(self):
        vm=self.make_vm();self.login(vm)
        vm.eval("authExpired=true;refresh();")
        self.drain(vm)
        self.assertTrue(vm.eval('elements.webui.hidden'))
        self.assertFalse(vm.eval("elements['login-screen'].hidden"))
        self.assertEqual(vm.eval('token'),'')
        self.assertEqual(vm.eval('timers.size'),0)

    def test_fresh_login_restricts_sensitive_operations(self):
        vm=self.make_vm()
        vm.eval("authRestricted=true; $('username').value='admin'; $('password').value='admin';elements.login.onclick();")
        self.drain(vm)
        self.assertTrue(vm.eval("elements['webui'].hidden"));self.assertFalse(vm.eval("elements['login-password-slot'].hidden"))
        self.assertTrue(vm.eval('passwordChangeRequired'))
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/config')"))
        vm.eval("elements['functions-save'].onclick?.();elements.load.onclick();")
        self.drain(vm)
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/config')"))
        self.assertEqual(vm.eval('elements.password.value'),'')

    def test_restricted_session_is_probed_without_loading_business_data(self):
        vm=self.make_vm()
        vm.eval("authRestricted=true; $('username').value='admin'; $('password').value='admin';elements.login.onclick();")
        self.drain(vm)
        vm.eval("calls.length=0; refresh();");self.drain(vm)
        self.assertEqual(json.loads(vm.eval('JSON.stringify(calls.map(c=>c.path))')),['/api/auth/session'])
        self.assertTrue(vm.eval('timers.size>0'))
        vm.eval('authExpired=true;refresh();');self.drain(vm)
        self.assertEqual(vm.eval('token'),'')
        self.assertFalse(vm.eval("elements['login-form'].hidden"))
        self.assertTrue(vm.eval("elements['login-password-slot'].hidden"))
        self.assertEqual(vm.eval('timers.size'),0)

    def test_restricted_password_change_can_be_cancelled_without_mutation(self):
        vm=self.make_vm()
        vm.eval("authRestricted=true; $('username').value='admin'; $('password').value='admin';elements.login.onclick();")
        self.drain(vm)
        vm.eval("$('current-password').value='private';$('restricted-logout').onclick();");self.drain(vm)
        self.assertEqual(vm.eval('token'),'')
        self.assertFalse(vm.eval("$('login-form').hidden"))
        self.assertEqual(vm.eval("$('current-password').value"),'')
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/config' || c.path==='/api/auth/password')"))

    def test_ntrip_saved_password_is_revealed_only_on_demand(self):
        vm=self.make_vm();self.login(vm)
        self.assertFalse(vm.eval("calls.some(c=>c.path.startsWith('/api/ntrip/password/'))"))
        vm.eval("$('ntrip-password-toggle').onclick();");self.drain(vm)
        self.assertEqual(vm.eval("$('ntrip-password').value"),'stored-upstream')
        self.assertEqual(vm.eval("$('ntrip-password').type"),'text')
        self.assertEqual(vm.eval("calls.filter(c=>c.path.startsWith('/api/ntrip/password/'))[0].options.headers.Authorization"),'Bearer '+'a'*64)
        vm.eval("$('ntrip-password-toggle').onclick();");self.drain(vm)
        self.assertEqual(vm.eval("$('ntrip-password').type"),'password')
        vm.eval("$('ntrip-target').value='0';$('ntrip-target').onchange();");self.drain(vm)
        self.assertEqual(vm.eval("$('ntrip-password').value"),'')
        vm.eval("$('ntrip-password-toggle').onclick();");self.drain(vm)
        self.assertEqual(vm.eval("$('ntrip-password').value"),'stored-0')
        vm.eval("$('logout').onclick();");self.drain(vm)
        self.assertEqual(vm.eval("$('ntrip-password').value"),'')
        self.assertEqual(vm.eval("$('ntrip-password').type"),'password')

    def test_late_ntrip_password_does_not_replace_edits_or_new_target_or_session(self):
        for action in ("$('ntrip-password').value='typed';listeners.input();",
                       "$('ntrip-target').value='0';$('ntrip-target').onchange();",
                       "$('logout').onclick();"):
            with self.subTest(action=action):
                vm=self.make_vm();self.login(vm)
                vm.eval("hold_ntrip_password=true;$('ntrip-password-toggle').onclick();");self.drain(vm)
                vm.eval(action+'release_ntrip_password();');self.drain(vm)
                self.assertNotIn('stored-',vm.eval("$('ntrip-password').value"))
                self.assertEqual(vm.eval("$('ntrip-password').type"),'password')

    def test_password_change_confirmation_and_secret_clearing(self):
        vm=self.make_vm();self.login(vm)
        vm.eval("elements['current-password'].value='old-private-password';elements['new-password'].value='new-private-password';elements['confirm-password'].value='mismatch';elements['password-form'].onsubmit();")
        self.drain(vm)
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/auth/password')"))
        vm.eval("elements['current-password'].value='old-private-password';elements['new-password'].value='new-private-password';elements['confirm-password'].value='new-private-password';elements['password-form'].onsubmit();")
        self.drain(vm)
        request=json.loads(vm.eval("calls.filter(c=>c.path==='/api/auth/password').pop().options.body"))
        self.assertEqual(request,{'current_password':'old-private-password','new_password':'new-private-password','confirm':'CHANGE_PASSWORD'})
        self.assertEqual(vm.eval('token'),'')
        for field in ('password','current-password','new-password','confirm-password'):
            self.assertEqual(vm.eval("elements['"+field+"'].value"),'')

    def test_webserial_unavailable_diagnostic_without_writes(self):
        vm=self.make_vm();self.login(vm)
        vm.eval("elements['pairing-start'].onclick();")
        self.drain(vm)
        self.assertIn('Web Serial indisponible',vm.eval("elements['pairing-info'].textContent"))
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/radio/pairing/apply')"))

    def test_legacy_profile_keeps_bearer_api_without_password_or_pairing_work(self):
        vm=self.make_vm(gnss=False,passwords=False)
        self.login(vm)
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/auth/login')"))
        self.assertTrue(vm.eval("calls.some(c=>c.path==='/api/config' && c.options.headers.Authorization==='Bearer '+'a'.repeat(64))"))
        self.assertTrue(vm.eval("elements['password-section'].hidden && elements['pairing-start'].disabled"))
        vm.eval('elements.logout.onclick();');self.drain(vm)
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/auth/logout')"))

    def test_browser_auth_configuration_and_base_confirmation(self):
        vm = self.make_vm()
        vm.eval("document.getElementById('password').value='a'.repeat(64); elements.login.onclick();")
        self.drain(vm)
        vm.eval("selectTab('gnss');");self.drain(vm)
        calls = json.loads(vm.eval('JSON.stringify(calls)'))
        self.assertTrue(any(c['options']['headers'].get('Authorization') == 'Bearer ' + 'a'*64 for c in calls))
        self.assertFalse(vm.eval("elements['ntrip-save'].disabled"),vm.eval("elements.notice.textContent + JSON.stringify({token,ntripMutationAllowed,refreshing,activeTab})"))
        self.assertEqual(vm.eval("elements['ntrip-target'].children.length"), 1)
        self.assertEqual(vm.eval("elements['ntrip-host'].value"), 'caster.test')
        vm.eval("elements['ntrip-enabled'].checked=true; elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        endpoint_patch = json.loads(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').pop().options.body"))
        self.assertEqual(set(endpoint_patch), {'upstream'})
        self.assertTrue(endpoint_patch['upstream']['enabled'])
        self.assertTrue(endpoint_patch['upstream']['endpoint']['tls'])
        self.assertEqual(endpoint_patch['upstream']['endpoint']['host'], 'caster.test')
        self.assertEqual(endpoint_patch['upstream']['endpoint']['ca_file'], 'nvs://ug_tls/ca')
        self.assertNotIn('password', endpoint_patch['upstream']['endpoint'])
        self.assertNotIn('password_set', endpoint_patch['upstream']['endpoint'])
        vm.eval("elements['ntrip-password'].value='discard-on-selection'; elements['ntrip-target'].value='0'; elements['ntrip-target'].onchange();")
        self.drain(vm)
        self.assertEqual(vm.eval("elements['ntrip-password'].value"), '')
        self.assertTrue(vm.eval("elements['ntrip-gga'].hidden"))
        vm.eval("elements['ntrip-enabled'].checked=true; elements['ntrip-password'].value='new-test-secret'; elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        endpoint_patch = json.loads(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').pop().options.body"))
        self.assertEqual(set(endpoint_patch), {'publishers'})
        self.assertEqual(len(endpoint_patch['publishers']), 1)
        self.assertEqual(endpoint_patch['publishers'][0]['slot'], 0)
        self.assertEqual(endpoint_patch['publishers'][0]['endpoint']['password'], 'new-test-secret')
        self.assertNotIn('send_gga', endpoint_patch['publishers'][0]['endpoint'])
        self.assertEqual(vm.eval("elements['ntrip-password'].value"), '')
        vm.eval("elements['ntrip-enabled'].checked=false; elements['ntrip-password-clear'].checked=true; elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        endpoint_patch = json.loads(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').pop().options.body"))
        self.assertFalse(endpoint_patch['publishers'][0]['enabled'])
        self.assertEqual(endpoint_patch['publishers'][0]['endpoint']['password'], '')
        posts = vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').length")
        vm.eval("elements['ntrip-password'].value='conflicting-test-secret'; elements['ntrip-password-clear'].checked=true; elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').length"), posts)
        self.assertEqual(vm.eval("elements['ntrip-password'].value"), '')
        vm.eval("elements['ntrip-target'].value='1'; elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').length"), posts)
        vm.eval("elements['ntrip-target'].value='upstream'; elements['ntrip-target'].onchange(); ntripGnss=false; renderNtrip();")
        self.drain(vm)
        self.assertTrue(vm.eval("elements['ntrip-send_gga'].disabled"))
        vm.eval("ntripGnss=true; reject_config_post=true; elements['ntrip-password'].value='failed-test-secret'; elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval("elements['ntrip-password'].value"), '')
        self.assertIn('invalid endpoint', vm.eval('elements.notice.textContent'))
        vm.eval('reject_config_post=false;')
        vm.eval("elements['pairing-read'].onclick();")
        self.drain(vm)
        vm.eval("elements['pairing-remove'].onclick();")
        self.drain(vm)
        self.assertEqual(json.loads(vm.eval("calls.filter(c=>c.path==='/api/radio/pairing/remove').pop().options.body")), {'confirm':'UNPAIR_ESPNOW_ROVER'})
        self.assertFalse(vm.eval("elements['base-submit'].disabled"))
        self.assertFalse(vm.eval("elements['base-disable'].disabled"))
        vm.eval("document.getElementById('base-disable-port').value='2'; document.getElementById('base-disable-persist').checked=true; elements['base-disable'].onclick();")
        self.drain(vm)
        disable = json.loads(vm.eval("calls.filter(c=>c.path==='/api/gnss/base/disable').pop().options.body"))
        self.assertEqual(disable, {'confirm':'DISABLE_BASE_MODE','receiver_port':2,'persist':True,'persistent_confirmation':'SAVE_RECEIVER_CONFIGURATION'})
        vm.eval("receiverPlans.disable_base=false; elements['base-disable'].onclick();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/gnss/base/disable').length"), 1)
        vm.eval("receiverPlans={model:'UM980',model_verified:true,disable_base:true}; elements['base-disable-persist'].checked=false; elements['base-disable'].onclick();")
        self.drain(vm)
        unicore_disable = json.loads(vm.eval("calls.filter(c=>c.path==='/api/gnss/base/disable').pop().options.body"))
        self.assertEqual(unicore_disable, {'confirm':'DISABLE_BASE_MODE','receiver_port':2,'persist':False})
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/gnss/base/disable').length"), 2)
        vm.eval("receiverPlans={model:'UM981',model_verified:true,disable_base:false}; elements['base-disable'].onclick();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/gnss/base/disable').length"), 2)
        vm.eval("receiverPlans.disable_base=true;")
        vm.eval('elements.detect.onclick();')
        self.drain(vm)
        detect = json.loads(vm.eval("calls.filter(c=>c.path==='/api/gnss/detect').pop().options.body"))
        self.assertEqual(detect['confirm'], 'DETECT_RECEIVER')
        self.assertEqual(vm.eval('elements.password.value'), '')
        vm.eval("elements.base.onsubmit({preventDefault(){},target:{mode:'fixed',height_datum:'ellipsoidal',latitude_deg:'48.123456789',longitude_deg:'2.123456789',height_m:'123.4567',persist:true}});")
        self.drain(vm)
        operation = json.loads(vm.eval('calls[calls.length-1].options.body'))
        self.assertEqual(operation['latitude_deg'], 48.123456789)
        self.assertEqual(operation['confirm'], 'APPLY_BASE_CONFIGURATION')
        self.assertEqual(operation['persistent_confirmation'], 'SAVE_RECEIVER_CONFIGURATION')
        vm.eval("elements['gnss-enabled'].checked=true; elements['gnss-tx'].value='17'; elements['gnss-rx'].value='18'; elements['correction-input'].value='local'; elements.transport.onsubmit();")
        self.drain(vm)
        patch = json.loads(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').pop().options.body"))
        self.assertEqual(patch['gnss']['tx_pin'], 17)
        self.assertEqual(patch['gnss']['rx_pin'], 18)
        self.assertTrue(patch['gnss']['enabled'])
        self.assertEqual(patch['input'], 'local')
        vm.eval("document.getElementById('tls-name').value='ca'; document.getElementById('tls-kind').value='certificate'; document.getElementById('tls-pem').value='public-test-data'; elements['tls-object'].onsubmit();")
        self.drain(vm)
        tls = json.loads(vm.eval("calls.filter(c=>c.path==='/api/tls/object').pop().options.body"))
        self.assertEqual(tls['confirm'], 'REPLACE_TLS_OBJECT')
        self.assertEqual(tls['kind'], 'certificate')
        self.assertEqual(vm.eval("elements['tls-pem'].value"), '')
        vm.eval("elements['tls-kind'].value='delete'; elements['tls-object'].onsubmit();")
        self.drain(vm)
        tls = json.loads(vm.eval("calls.filter(c=>c.path==='/api/tls/object').pop().options.body"))
        self.assertEqual(tls['confirm'], 'DELETE_TLS_OBJECT')
        self.assertNotIn('pem', tls)
        vm.eval("document.getElementById('telemetry-rate').value='5'; document.getElementById('telemetry-persist').checked=true; elements.telemetry.onsubmit();")
        self.drain(vm)
        telemetry = json.loads(vm.eval("calls.filter(c=>c.path==='/api/gnss/telemetry/apply').pop().options.body"))
        self.assertEqual(telemetry['rate_hz'], 5)
        self.assertEqual(telemetry['confirm'], 'APPLY_GNSS_TELEMETRY')
        self.assertEqual(telemetry['persistent_confirmation'], 'SAVE_RECEIVER_CONFIGURATION')
        vm.eval("elements['ntrip-read'].onclick();")
        self.drain(vm)
        self.assertIn('sample_current', vm.eval("elements['ntrip-runtime'].textContent"))
        vm.eval("elements['ntrip-history-read'].onclick();")
        self.drain(vm)
        self.assertIn('response_protocol', vm.eval("elements['ntrip-history'].textContent"))
        vm.eval("elements['ntrip-restart'].onclick();")
        self.drain(vm)
        restart = json.loads(vm.eval("calls.filter(c=>c.path==='/api/ntrip/restart').pop().options.body"))
        self.assertEqual(restart, {'confirm':'RESTART_NTRIP_SERVICES'})
        vm.eval("elements['wire-selftest'].onclick();")
        self.drain(vm)
        self.assertIn('offline_private_codec_buffers', vm.eval("elements['wire-selftest-result'].textContent"))
        test_body = json.loads(vm.eval("calls.filter(c=>c.path==='/api/diagnostics/wire-selftest').pop().options.body"))
        self.assertEqual(test_body, {'confirm':'RUN_OFFLINE_WIRE_SELFTEST'})
        vm.eval("elements['commands-read'].onclick();")
        self.drain(vm)
        self.assertIn('base_disable', vm.eval("elements['command-history'].textContent"))
        self.assertIn('indeterminate', vm.eval("elements['command-history'].textContent"))
        vm.eval("elements['events-read'].onclick();")
        self.drain(vm)
        self.assertIn('rtcm_router', vm.eval('elements.events.textContent'))
        vm.eval('elements.rollback.onclick();')
        self.drain(vm)
        rollback = json.loads(vm.eval("calls.filter(c=>c.path==='/api/config/rollback').pop().options.body"))
        self.assertEqual(rollback, {'confirm':'ROLLBACK_CONFIGURATION', 'expected_generation':'3'})
        self.assertEqual(vm.eval("elements['satellite-rows'].children.length"), 1)
        vm.eval("pressure='reduced'; calls.length=0; refresh();")
        self.drain(vm)
        self.assertTrue(vm.eval("calls.some(c=>c.path==='/api/status')"))
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/gnss/satellites')"))
        self.assertTrue(vm.eval("elements['wire-selftest'].disabled"))
        vm.eval("elements['wire-selftest'].onclick();")
        self.drain(vm)
        self.assertFalse(vm.eval("calls.some(c=>c.path==='/api/diagnostics/wire-selftest')"))
        vm.eval("pressure='critical'; calls.length=0; refresh();")
        self.drain(vm)
        self.assertEqual(vm.eval('calls.length'), 2)
        self.assertEqual(vm.eval('calls[0].path'), '/api/auth/session');self.assertEqual(vm.eval('calls[1].path'), '/api/resources')
        self.assertTrue(vm.eval("elements['ntrip-save'].disabled"))
        self.assertIn('Pression mémoire', vm.eval('elements.notice.textContent'))
        vm.eval("elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval('calls.length'), 2)
        self.assertTrue(vm.eval("elements['base-submit'].disabled"))
        self.assertEqual(vm.eval("elements['satellite-rows'].children.length"), 0)
        vm.eval("pressure='normal'; refresh();")
        self.drain(vm)
        vm.eval("elements.export.onclick();")
        self.drain(vm)
        exported=json.loads(vm.eval('blobs[blobs.length-1]'))
        self.assertEqual(exported['format'],'ug-esp32-portable')
        self.assertNotIn('upstream',exported);self.assertNotIn('peer',exported)
        vm.eval("elements['portable-file'].onchange({preventDefault(){},target:{files:[{size:300,text:async()=>JSON.stringify({...UGPortable.defaults('waveshare-s3-eth'),uart_tx:17,uart_rx:16})}],value:'file'}});")
        self.drain(vm)
        self.assertFalse(vm.eval("elements['portable-apply'].disabled"), vm.eval("elements.notice.textContent"))
        self.assertIn('avant',vm.eval("elements['portable-preview'].textContent"))
        vm.eval("elements['portable-apply'].onclick();")
        self.drain(vm)
        apply=json.loads(vm.eval("calls.filter(c=>c.path==='/api/config/portable/apply').pop().options.body"))
        self.assertEqual(apply['confirm'],'APPLY_PORTABLE_CONFIGURATION')
        self.assertEqual(apply['configuration']['uart_tx'],17)
        posts=vm.eval('calls.length')
        vm.eval("elements['portable-file'].onchange({preventDefault(){},target:{files:[{size:300,text:async()=>JSON.stringify({...UGPortable.defaults('waveshare-s3-eth'),password:'private'})}],value:'file'}});")
        self.drain(vm)
        self.assertEqual(vm.eval('calls.length'),posts)
        self.assertTrue(vm.eval("elements['portable-apply'].disabled"))
        vm.eval("elements['function-radio'].checked=true;elements['function-caster'].checked=true;elements['function-caster-port'].value='2101';elements['function-caster-mount'].value='TEST';elements['function-caster-user'].value='';elements.functions.onsubmit();")
        self.drain(vm)
        config_patch=json.loads(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').pop().options.body"))
        self.assertEqual(config_patch['radio'],{'enabled':True})
        self.assertNotIn('peer',config_patch['radio']);self.assertNotIn('key',config_patch['radio'])
        self.assertTrue(config_patch['caster']['enabled'])
        self.assertTrue(vm.eval("calls.some(c=>c.path==='/api/radio/pairing/window')"))
        vm.eval('hold_status=true; refresh();')
        self.drain(vm)
        before = vm.eval('calls.length')
        vm.eval('refresh(); refresh();')
        self.drain(vm)
        self.assertEqual(vm.eval('calls.length'), before)
        vm.eval("hold_events=true; elements['events-read'].onclick();")
        self.drain(vm)
        vm.eval("hold_commands=true; elements['commands-read'].onclick();")
        self.drain(vm)
        vm.eval("hold_selftest=true; elements['wire-selftest'].onclick();")
        self.drain(vm)
        count = vm.eval("calls.filter(c=>c.path==='/api/diagnostics/wire-selftest').length")
        vm.eval("elements['wire-selftest'].onclick();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/diagnostics/wire-selftest').length"), count)
        vm.eval("hold_ntrip_history=true; elements['ntrip-history-read'].onclick();")
        self.drain(vm)
        vm.eval("hold_config_post=true; elements['ntrip-password'].value='pending-test-secret'; elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        posts = vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').length")
        vm.eval("elements['ntrip-endpoint'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path==='/api/config' && c.options.method==='POST').length"), posts)
        self.assertEqual(vm.eval("elements['ntrip-password'].value"), '')
        # The first read owns the only HTTP slot; later operations remain queued.
        vm.eval('elements.logout.onclick(); release_status();')

        self.drain(vm)
        self.assertEqual(vm.eval('elements.receiver.textContent'), 'Session fermée')
        self.assertEqual(vm.eval('elements.events.textContent'), 'Session fermée')
        self.assertEqual(vm.eval("elements['command-history'].textContent"), 'Session fermée')
        self.assertEqual(vm.eval("elements['wire-selftest-result'].textContent"), 'Session fermée')
        self.assertTrue(vm.eval("elements['wire-selftest'].disabled"))
        self.assertEqual(vm.eval("elements['ntrip-runtime'].textContent"), 'Session fermée')
        self.assertEqual(vm.eval("elements['ntrip-history'].textContent"), 'Session fermée')
        self.assertEqual(vm.eval("elements['ntrip-host'].value"), '')
        self.assertEqual(vm.eval("elements['ntrip-password'].value"), '')
        self.assertTrue(vm.eval("elements['ntrip-save'].disabled"))
        self.assertNotIn('old-config-session', vm.eval('elements.notice.textContent'))
        self.assertEqual(vm.eval("elements['satellite-rows'].children.length"), 0)
        self.assertEqual(vm.eval('elements.config.value'), '')
        self.assertEqual(vm.eval('token'), '')
        self.assertTrue(vm.eval("elements['functions-save'].disabled"))
        self.assertIsNone(vm.eval('functionsConfig'))
        self.assertEqual(vm.eval("elements['new-password'].value"), '')
        self.assertEqual(vm.eval("elements['password'].value"), '')
        self.assertTrue(vm.eval("elements['base-submit'].disabled"))
        self.assertTrue(vm.eval("elements['telemetry-submit'].disabled"))
        self.assertTrue(vm.eval("elements['base-disable'].disabled"))
        self.assertNotIn('localStorage', (ASSETS/'app.js').read_text())
        self.assertNotIn('innerHTML', (ASSETS/'app.js').read_text())
        html = (ASSETS/'index.html').read_text()
        self.assertIn('src="/app.js"', html)
        self.assertNotIn('<script>', html)
        for key in ['target','endpoint','enabled','password','password-clear','password-status','tls','port','send_gga','gga_interval_s','gga','save','host','mountpoint','username','ca_file','client_cert_file','client_key_file']:
            self.assertEqual(html.count('id="ntrip-' + key + '"'), 1)

    def login(self, vm):
        vm.eval("document.getElementById('password').value='a'.repeat(64); elements.login.onclick();")
        self.drain(vm)

    def test_tab_and_asset_contract(self):
        html=(ASSETS/'index.html').read_text()
        ids=re.findall(r'id="([^"]+)"',html)
        self.assertEqual(len(ids),len(set(ids)))
        for tab in ('dashboard','gnss','rtcm','network','diagnostics','settings'):
            self.assertIn('id="nav-'+tab+'" role="tab"',html)
            self.assertIn('id="tab-'+tab+'" role="tabpanel"',html)
        for id in re.findall(r"\$\('([^']+)'\)",(ASSETS/'app.js').read_text()):
            self.assertIn(id,ids)
        self.assertNotIn('https://',html)
        self.assertIn('@media', (ASSETS/'style.css').read_text())

    def test_active_tabs_and_on_demand_history(self):
        vm=self.make_vm();self.login(vm)
        for tab in ('dashboard','gnss','rtcm','network','diagnostics','settings'):
            vm.eval('calls.length=0;selectTab('+json.dumps(tab)+');');self.drain(vm)
            paths=json.loads(vm.eval('JSON.stringify(calls.map(c=>c.path))'))
            self.assertEqual(paths.count('/api/resources'),1)
            self.assertEqual('/api/status' in paths,tab!='settings')
            self.assertEqual('/api/gnss/status' in paths,tab in ('dashboard','gnss'))
            self.assertEqual('/api/gnss/satellites' in paths,tab=='gnss')
            self.assertEqual('/api/ntrip/runtime' in paths,tab=='rtcm')
            self.assertFalse(any(p.endswith(('history','commands','events')) for p in paths))
            self.assertEqual(vm.eval('timers.size'),1)
            self.assertEqual(vm.eval('timers.get(refreshTimer).delay'),10000 if tab=='settings' else 3000 if tab=='gnss' else 5000)
        vm.eval("elements['nav-dashboard'].onkeydown({key:'End',preventDefault(){}})");self.drain(vm)
        self.assertEqual(vm.eval('activeTab'),'settings')

    def test_hidden_page_and_obsolete_tab_response(self):
        vm=self.make_vm();self.login(vm)
        vm.eval("selectTab('gnss');");self.drain(vm)
        vm.eval('hold_status=true;refresh();');self.drain(vm)
        vm.eval("selectTab('network');release_status();");self.drain(vm)
        self.assertNotIn('must-not-reappear',vm.eval('elements.receiver.textContent'))
        vm.eval('document.hidden=true;listeners.visibilitychange();calls.length=0;refresh();');self.drain(vm)
        self.assertEqual(vm.eval('calls.length'),0)
        self.assertEqual(vm.eval('timers.size'),0)
        self.assertIn('pause',vm.eval('elements.freshness.textContent'))
        vm.eval('document.hidden=false;listeners.visibilitychange();');self.drain(vm)
        self.assertTrue(vm.eval('calls.length>0'))

    def test_queue_does_not_start_old_session_operations(self):
        vm=self.make_vm();self.login(vm)
        vm.eval('hold_status=true;refresh();');self.drain(vm)
        before=vm.eval('calls.length')
        vm.eval("elements['events-read'].onclick();elements['commands-read'].onclick();");self.drain(vm)
        self.assertEqual(vm.eval('calls.length'),before)
        vm.eval('elements.logout.onclick();release_status();');self.drain(vm)
        self.assertEqual(vm.eval("calls.filter(c=>c.path!=='/api/auth/logout').length"),before)
        self.assertEqual(vm.eval('elements.events.textContent'),'Session fermée')

    def test_individual_private_responses_do_not_survive_logout(self):
        for control,hold,release,output in (
            ('events-read','hold_events','release_events','events'),
            ('commands-read','hold_commands','release_commands','command-history'),
            ('ntrip-history-read','hold_ntrip_history','release_ntrip_history','ntrip-history'),
            ('wire-selftest','hold_selftest','release_selftest','wire-selftest-result')):
            with self.subTest(control=control):
                vm=self.make_vm();self.login(vm)
                vm.eval(hold+"=true;elements["+json.dumps(control)+"].onclick();");self.drain(vm)
                vm.eval('elements.logout.onclick();'+release+'();');self.drain(vm)
                self.assertEqual(vm.eval('elements['+json.dumps(output)+'].textContent'),'Session fermée')

    def test_relay_and_disconnected_receiver_keep_configuration(self):
        vm=self.make_vm(False);self.login(vm)
        self.assertTrue(vm.eval('elements.gnss.hidden'))
        self.assertFalse(vm.eval("elements['gnss-unavailable'].hidden"))
        self.assertFalse(vm.eval("elements['functions-save'].disabled"))
        vm=self.make_vm();self.login(vm)
        vm.eval("renderReceiver({present:false,position_stale:true});")
        self.assertIn('Non détecté',vm.eval("elements['card-gnss'].textContent"))
        self.assertFalse(vm.eval('elements.gnss.hidden'))
        self.assertFalse(vm.eval("elements['functions-save'].disabled"))
        vm.eval('renderReceiver({present:true,position_stale:true,fix_valid:true,fix_type:4});')
        self.assertNotIn('RTK FIX',vm.eval("elements['card-gnss'].textContent"))

    def test_failed_login_is_visible_and_does_not_retain_token(self):
        vm=self.make_vm()
        # Reject config only; public status/resources remain accessible.
        # Inject at the API boundary while preserving the real request queue test elsewhere.
        vm.eval("call = async () => {throw Error('401 unauthorized')};")
        self.login(vm)
        self.assertEqual(vm.eval('token'),'')
        self.assertIn('401',vm.eval('elements.notice.textContent'))
        self.assertEqual(vm.eval("elements['session-state'].textContent"),'Session fermée')

    def test_form_edits_and_newer_config_read_win(self):
        vm=self.make_vm();self.login(vm)
        vm.eval("elements.config.value='new local edit';let releaseQueue;requestQueue=new Promise(resolve=>releaseQueue=resolve);load();listeners.input();releaseQueue();")
        self.drain(vm)
        self.assertEqual(vm.eval('elements.config.value'),'new local edit')
        vm.eval("load();load();")
        self.drain(vm)
        self.assertEqual(json.loads(vm.eval('elements.config.value'))['schema'],1)

    def test_tls_failure_clears_prepared_secret_and_unknown_pressure_fails_closed(self):
        vm=self.make_vm();self.login(vm)
        vm.eval("call = async()=>{throw Error('400 rejected')};$('tls-name').value='key';$('tls-kind').value='private-key';$('tls-pem').value='synthetic-secret';elements['tls-object'].onsubmit();")
        self.drain(vm)
        self.assertEqual(vm.eval("$('tls-pem').value"),'')
        self.assertIn('400',vm.eval('elements.notice.textContent'))
        vm=self.make_vm();self.login(vm)
        vm.eval("pressure='unknown';calls.length=0;refresh();")
        self.drain(vm)
        self.assertEqual(json.loads(vm.eval('JSON.stringify(calls.map(c=>c.path))')),['/api/auth/session','/api/resources'])
        self.assertTrue(vm.eval("elements['functions-save'].disabled"))
        vm.eval('renderStatus({});')
        self.assertIn('inconnu',vm.eval("elements['card-global'].textContent"))

    def test_delayed_files_do_not_repopulate_after_logout(self):
        for control in ('import','portable-file'):
            with self.subTest(control=control):
                vm=self.make_vm();self.login(vm)
                vm.eval("let fileRelease;$("+json.dumps(control)+").onchange({preventDefault(){},target:{files:[{size:40,text:()=>new Promise(r=>fileRelease=r)}]}});")
                self.drain(vm)
                vm.eval("elements.logout.onclick();fileRelease('{\"private\":\"old-session-file\"}');")
                self.drain(vm)
                self.assertEqual(vm.eval('elements.config.value'),'')
                self.assertEqual(vm.eval("$('new-password').value"),'')
                self.assertEqual(vm.eval("$('portable-preview').textContent"),'Aucun import préparé')

    def test_ethernet_driver_service_is_rendered_on_the_ethernet_card(self):
        vm=self.make_vm()
        vm.eval("renderStatus({services:{ethernet_driver:{state:'running'},ethernet:{state:'failed'}}});")
        self.assertEqual(vm.eval("$('card-ethernet').textContent"),'Service : running')
        self.assertEqual(json.loads(vm.eval("$('network-status').textContent"))['ethernet']['state'],'running')
        vm.eval("renderStatus({services:{ethernet_driver:{state:'failed'}}});")
        self.assertEqual(vm.eval("$('card-ethernet').textContent"),'Service : failed')

    def test_http_status_is_not_presented_as_running_https(self):
        vm=self.make_vm()
        vm.eval("renderStatus({web_transport:'http',services:{http:{state:'running'},https:{state:'disabled'}}});")
        self.assertEqual(vm.eval("$('card-https').textContent"),'HTTP : running')
        self.assertEqual(json.loads(vm.eval("$('network-status').textContent"))['transport'],'http')
        vm.eval("renderStatus({web_transport:'https',services:{https:{state:'failed'}}});")
        self.assertEqual(vm.eval("$('card-https').textContent"),'HTTPS : failed')

    @staticmethod
    def drain(vm):
        for _ in range(100):
            if not vm.execute_pending_job():
                return
        raise AssertionError('browser promise budget exceeded')


if __name__ == '__main__':
    unittest.main()
