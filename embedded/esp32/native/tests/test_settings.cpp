// SPDX-License-Identifier: LGPL-3.0-only
#include "ug_admin.hpp"
#include "ug_board.hpp"
#include "ug_certificate_uri.hpp"
#include "ug_json.hpp"
#include "ug_settings.hpp"
#include <cassert>
#include <iostream>
using namespace ug::embedded;
int main()
{
  Capabilities base{true, true, false, 5, "waveshare-s3-eth", "gateway"};
  base.gnss_pin_mask = GnssPinsForBoard(base.board);
  for (int pin : {0,  3,  9,  10, 11, 12, 13, 14, 19, 20, 26, 27,
                  28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 45, 46})
    assert(!(base.gnss_pin_mask & (UINT64_C(1) << pin)));
  assert(GnssPinsForBoard("unknown") == 0);
  Capabilities relay{false, false, false, 1, "supermini-c3", "relay-ntrip"};
  std::string error, json;
  Settings original = DefaultSettings(base), out;
  assert(!original.radio_filter_enabled && original.radio_rtcm_messages.empty());
  assert(!DecodeSettings(
      R"({"radio":{"filter_enabled":true}})", DefaultSettings(relay), relay, out, error));
  assert(DecodeSettings(
      R"({"radio":{"filter_enabled":true,"msm_enabled":true,"msm_interval_s":2,"rtcm_messages":"1005(10),1230"}})",
      original,
      base,
      out,
      error));
  assert(out.radio_filter_enabled && out.radio_msm_interval_s == 2 &&
         out.radio_rtcm_messages == "1005(10),1230");
  assert(out.publishers[0].rtcm_messages == original.publishers[0].rtcm_messages);
  assert(EncodeSettings(out, json, true));
  Settings radio_roundtrip;
  assert(DecodeSettings(json, original, base, radio_roundtrip, error) &&
         radio_roundtrip.radio_filter_enabled);
  assert(!DecodeSettings(R"({"radio":{"msm_interval_s":86401}})", original, base, out, error));
  assert(!DecodeSettings(
      R"json({"radio":{"rtcm_messages":"1077(2),1087(3)"}})json", original, base, out, error));
  assert(DecodeSettings(R"({"radio":{"enabled":false}})", original, base, out, error) &&
         !out.radio_filter_enabled);
  assert(FindNtripEndpoint(original, base, "upstream") == &original.upstream);
  for (unsigned slot = 0; slot < 5; ++slot)
    assert(FindNtripEndpoint(original, base, std::to_string(slot)) ==
           &original.publishers[slot].endpoint);
  for (const auto* target : {"", "5", "-1", "00", "0/", "0?", "upstream/", "radio", "wifi"})
    assert(!FindNtripEndpoint(original, base, target));
  assert(FindNtripEndpoint(original, relay, "0") == &original.publishers[0].endpoint);
  assert(!FindNtripEndpoint(original, relay, "1"));
  assert(ValidateSettings(original, base, error));
  assert(original.upstream.host == "crtk.net" && original.upstream.mountpoint == "NEAR" &&
         !original.upstream_enabled);
  for (const auto& p : original.publishers)
  {
    assert(!p.enabled && p.endpoint.mountpoint.empty() && p.endpoint.host == "crtk.net");
    assert(p.rtcm_messages.find("1077") != std::string::npos);
  }
  assert(!original.radio_enabled && original.radio_peer.empty() && original.radio_key.empty());
  assert(DecodeSettings(R"({"wifi":{"sta":true,"ssid":"test"}})", original, base, out, error));
  const char* key = "0123456789abcdef0123456789abcdef";
  auto paired = original;
  paired.radio_enabled = true;
  paired.radio_peer = "02:00:00:00:00:02";
  paired.radio_key = key;
  assert(ValidateSettings(paired, base, error));
  assert(EncodeSettings(paired, json) && json.find(key) == std::string::npos &&
         json.find("key_set") != std::string::npos);
  assert(DecodeSettings(json, paired, base, out, error) && out.radio_key == key);
  assert(!DecodeSettings(json, original, base, out, error));
  assert(EncodeSettings(paired, json, true) && DecodeSettings(json, original, base, out, error) &&
         out.radio_key == key);
  assert(!DecodeSettings(R"({"wifi":{"sta":true,"ssid":"test"}})", paired, base, out, error));
  assert(!DecodeSettings(R"({"radio":{"enabled":true}})", original, base, out, error));

  assert(EncodeSettings(original, json, true));
  assert(DecodeSettings(json, original, base, out, error));
  assert(!out.local_input && !out.gnss_enabled && out.revision == 2);
  assert(!DecodeSettings(R"({"gnss":{"enabled":true}})", original, base, out, error));
  assert(DecodeSettings(R"({"input":"local","gnss":{"enabled":true,"tx_pin":17,"rx_pin":16}})",
                        original,
                        base,
                        out,
                        error));
  assert(out.gnss_enabled && out.gnss_tx_pin == 17 && out.gnss_rx_pin == 16);
  assert(!DecodeSettings(R"({"input":"local","gnss":{"enabled":true,"tx_pin":17,"rx_pin":37}})",
                         original,
                         base,
                         out,
                         error));
  assert(!DecodeSettings(R"({"gnss":{"tx_pin":17,"rx_pin":17}})", original, base, out, error));
  assert(NvsCertificateName("nvs://ug_tls/ca").value() == "ca");
  for (auto bad : {"nvs://other/ca",
                   "nvs://ug_tls/../ca",
                   "nvs://ug_tls/",
                   "nvs://ug_tls/too_long_object_name",
                   "nvs://ug_tls/key with space"})
    assert(!NvsCertificateName(bad));
  assert(DecodeSettings(
      R"({"upstream":{"endpoint":{"ca_file":"nvs://ug_tls/ca"}}})", original, base, out, error));
  assert(!DecodeSettings(
      R"({"upstream":{"endpoint":{"ca_file":"nvs://ug_tls/../ca"}}})", original, base, out, error));
  auto configured = original;
  configured.upstream.password = "upstream-test-secret";
  configured.wifi_password = "wifi-test-secret";
  configured.ap_password = "ap-test-secret";
  configured.caster_password = "caster-test-secret";
  configured.caster_user = "tester";
  configured.admin_token_sha256 = std::string(64, 'a');
  assert(ValidateSettings(configured, base, error));
  assert(EncodeSettings(configured, json));
  assert(json.find("test-secret") == std::string::npos);
  assert(json.find(std::string(64, 'a')) == std::string::npos);
  assert(DecodeSettings(json, configured, base, out, error));
  assert(out.upstream.password == configured.upstream.password);
  assert(!DecodeSettings(json, original, base, out, error));  // Redaction cannot restore secrets.
  assert(EncodeSettings(configured, json, true));
  assert(DecodeSettings(json, original, base, out, error));
  assert(out.admin_token_sha256 == configured.admin_token_sha256);
  assert(out.upstream.password == configured.upstream.password);
  assert(DecodeSettings(
      R"({"name":"unit","upstream":{"endpoint":{"port":2102}}})", configured, base, out, error));
  assert(out.device_name == "unit" && out.upstream.password == configured.upstream.password);
  assert(out.upstream.port == 2102 && configured.upstream.port != 2102);
  // The endpoint form sends one partial owner patch, never a redacted full snapshot.
  auto slots = configured;
  slots.publishers[0].endpoint.password = "first-test-secret";
  slots.publishers[1].endpoint.password = "second-test-secret";
  assert(DecodeSettings(
      R"({"publishers":[{"slot":1,"enabled":true,"endpoint":{"host":"caster.test","port":2101,"mountpoint":"OUT","username":"","tls":true,"ca_file":"","client_cert_file":"","client_key_file":""}}]})",
      slots,
      base,
      out,
      error));
  assert(out.publishers[1].enabled && out.publishers[1].endpoint.host == "caster.test");
  assert(out.publishers[1].endpoint.password == "second-test-secret");
  assert(out.publishers[0].endpoint.password == "first-test-secret" && !out.publishers[0].enabled);
  assert(out.upstream.password == slots.upstream.password && out.local_input == slots.local_input);
  assert(out.wifi_password == slots.wifi_password &&
         out.admin_token_sha256 == slots.admin_token_sha256);
  const auto active_slot = out;
  assert(DecodeSettings(
      R"json({"publishers":[{"slot":0,"rtcm_messages":"1005(10),1077"},{"slot":1,"rtcm_messages":"1006(20),1087"}]})json",
      active_slot,
      base,
      out,
      error));
  assert(out.publishers[0].rtcm_messages == "1005(10),1077");
  assert(out.publishers[1].rtcm_messages == "1006(20),1087");
  assert(EncodeSettings(out, json, true));
  Settings restored;
  assert(DecodeSettings(json, original, base, restored, error));
  assert(restored.publishers[1].rtcm_messages == "1006(20),1087");
  const auto filters = restored;
  assert(!DecodeSettings(R"json({"publishers":[{"slot":0,"rtcm_messages":"1005(-1)"}]})json",
                         filters,
                         base,
                         out,
                         error));
  assert(error.find("RTCM interval") != std::string::npos);
  // A SOURCE without a mountpoint must be rejected before it reaches the worker.
  assert(!DecodeSettings(R"({"publishers":[{"slot":1,"endpoint":{"mountpoint":""}}]})",
                         active_slot,
                         base,
                         out,
                         error));
  assert(out.publishers[1].endpoint.mountpoint == "OUT");
  assert(
      DecodeSettings(R"({"publishers":[{"slot":1,"enabled":false,"endpoint":{"mountpoint":""}}]})",
                     active_slot,
                     base,
                     out,
                     error));
  assert(!out.publishers[1].enabled && out.publishers[1].endpoint.mountpoint.empty());
  assert(!DecodeSettings(R"({"publishers":[{"slot":1,"endpoint":{"password":""}}]})",
                         active_slot,
                         base,
                         out,
                         error));  // Enabled SOURCE cannot lose its credential.
  assert(DecodeSettings(R"({"publishers":[{"slot":1,"enabled":false,"endpoint":{"password":""}}]})",
                        active_slot,
                        base,
                        out,
                        error));
  assert(!out.publishers[1].enabled && out.publishers[1].endpoint.password.empty());
  assert(out.publishers[0].endpoint.password == "first-test-secret");
  for (const std::string bad :
       {"",
        "[]",
        "null",
        "{}x",
        R"({"schema":2})",
        R"({"schema":1.5})",
        R"({"name":"one","name":"two"})",
        R"({"gnss":{"baud":115200,"baud":9600}})",
        R"({"new":1})",
        R"({"gnss":{"new":true}})",
        R"({"gnss":{"baud":9600.5}})",
        R"({"gnss":{"baud":1e200}})",
        R"({"name":"\u0000bad"})",
        R"({"name":"bad\nline"})",
        R"({"upstream":{"endpoint":{"host":"evil\r\nheader"}}})",
        R"({"upstream":{"enabled":true,"endpoint":{"host":""}}})",
        R"({"upstream":{"endpoint":{"port":0}}})",
        R"({"upstream":{"endpoint":{"ca_file":"/spiffs/certs/../secret"}}})",
        R"({"upstream":{"endpoint":{"client_cert_file":"/spiffs/certs/client.pem"}}})",
        R"({"publishers":[{"slot":0},{"slot":0}]})",
        R"({"publishers":[{"slot":5}]})",
        R"({"publishers":[{"enabled":true}]})",
        R"({"gnss":{"enabled":"yes"}})",
        R"({"admin_configured":"true"})",
        R"({"admin_token_sha256":"abcd"})",
        R"({"radio":{"channel":0}})",
        R"({"radio":{"channel":12}})",
        R"({"radio":{"peer":"ff:ff:ff:ff:ff:ff"}})",
        R"({"radio":{"peer":"00:00:00:00:00:00"}})",

        R"({"wifi":{"ap":true,"ap_password":"short"}})",
        R"({"lora":{"enabled":true}})",
        R"({"lora":{"sf":13}})",
        R"({"input":"both"})"})
  {
    out.device_name = "untouched";
    assert(!DecodeSettings(bad, configured, base, out, error));
    assert(out.device_name == "untouched" && !error.empty());
  }
  assert(!DecodeSettings(std::string(8193, ' '), original, base, out, error));
  assert(!DecodeSettings(std::string(20, '[') + std::string(20, ']'), original, base, out, error));
  auto minimal = DefaultSettings(relay);
  assert(ValidateSettings(minimal, relay, error));
  assert(!DecodeSettings(R"({"gnss":{"enabled":true}})", minimal, relay, out, error));
  assert(!DecodeSettings(R"({"input":"local"})", minimal, relay, out, error));
  assert(!DecodeSettings(R"({"caster":{"enabled":true}})", minimal, relay, out, error));
  assert(DecodeSettings(
      R"({"upstream":{"enabled":true,"endpoint":{"host":"caster.test","password":"sample"}}})",
      minimal,
      relay,
      out,
      error));
  assert(!out.gnss_enabled && out.upstream_enabled);
  assert(!DecodeSettings(
      R"({"upstream":{"enabled":true,"endpoint":{"host":"caster.test","send_gga":true}}})",
      minimal,
      relay,
      out,
      error));
  assert(DecodeSettings(R"({"radio":{"enabled":false},"wifi":{"sta":true,"ssid":"test"}})",
                        minimal,
                        relay,
                        out,
                        error));
  assert(DecodeSettings(R"({"radio":{"peer":"02:00:00:00:00:02"}})", minimal, relay, out, error));
  minimal.revision = UINT64_MAX;
  assert(!DecodeSettings("{}", minimal, relay, out, error));
  // Deterministic malformed-input corpus under sanitizers; no partial output mutation.
  std::uint32_t seed = 0x12345678;
  for (unsigned i = 0; i < 10000; ++i)
  {
    std::string bytes(i % 257, ' ');
    for (auto& b : bytes)
    {
      seed = 1664525 * seed + 1013904223;
      b = static_cast<char>(seed >> 24);
    }
    (void)DecodeSettings(bytes, original, base, out, error);
  }
  std::cout << "settings roundtrip, credentials, role bounds and 10000 malformed inputs passed\n";
  auto digest = [](std::string_view in, std::array<std::uint8_t, 32>& out) {
    if (in != std::string(64, 'z'))
      return false;
    out.fill(0xab);
    return true;
  };
  std::string expected;
  for (unsigned i = 0; i < 32; ++i)
    expected += "ab";
  assert(AuthorizedBearer("Bearer " + std::string(64, 'z'), expected, digest));
  assert(AuthorizedBearer("bEaReR " + std::string(64, 'z'), expected, digest));
  assert(!AuthorizedBearer("Bearer " + std::string(64, 'z'), std::string(64, 'a'), digest));
  assert(!AuthorizedBearer("Bearer " + std::string(64, 'z'), "", digest));
  assert(!AuthorizedBearer("Bearer short", expected, digest));
  assert(!AuthorizedBearer("Bearer " + std::string(64, 'z') + "\r\n", expected, digest));
  assert(!AuthorizedBearer("Basic " + std::string(64, 'z'), expected, digest));
  assert(!AuthorizedBearer("Bearer " + std::string(129, 'z'), expected, digest));
  assert(!ParseBoundedObject(R"({"x":1,"x":2})", error));
}
