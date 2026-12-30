// SPDX-License-Identifier: LGPL-3.0-only
#include "nvs.h"
#include "ug_configuration.hpp"
#include "ug_portable_settings.hpp"
#include <cassert>
#include <cstring>
#include <map>
#include <vector>
static std::map<std::string, std::vector<std::uint8_t>> records, pending;
static bool open_fail = false, read_fail = false, commit_fail = false, marker_corrupt = false;
esp_err_t nvs_open(const char* name, int, nvs_handle_t* handle)
{
  assert(std::strcmp(name, "ug_config") == 0);
  *handle = 1;
  return open_fail ? -1 : ESP_OK;
}
esp_err_t nvs_get_blob(nvs_handle_t, const char* key, void* data, std::size_t* size)
{
  if (read_fail)
    return -1;
  auto found = records.find(key);
  if (found == records.end())
    return ESP_ERR_NVS_NOT_FOUND;
  if (!data)
  {
    *size = found->second.size();
    return ESP_OK;
  }
  if (*size < found->second.size())
    return -1;
  std::memcpy(data, found->second.data(), found->second.size());
  *size = found->second.size();
  return ESP_OK;
}
esp_err_t nvs_set_blob(nvs_handle_t, const char* key, const void* bytes, std::size_t size)
{
  auto* data = static_cast<const std::uint8_t*>(bytes);
  pending[key] = {data, data + size};
  return ESP_OK;
}
esp_err_t nvs_get_u8(nvs_handle_t, const char* key, std::uint8_t* out)
{
  if (marker_corrupt)
    return -1;
  auto it = records.find(key);
  if (it == records.end())
    return ESP_ERR_NVS_NOT_FOUND;
  *out = it->second[0];
  return ESP_OK;
}
esp_err_t nvs_set_u8(nvs_handle_t, const char* key, std::uint8_t value)
{
  pending[key] = {value};
  return ESP_OK;
}
esp_err_t nvs_commit(nvs_handle_t)
{
  if (commit_fail)
    return -1;
  for (auto& pair : pending)
    records[pair.first] = pair.second;
  pending.clear();
  return ESP_OK;
}
void nvs_close(nvs_handle_t)
{
}
int main(int argc, char** argv)
{
  assert(argc == 2);
  const std::string mode = argv[1];
  open_fail = mode == "open-failure";
  read_fail = mode == "read-failure";
  marker_corrupt = mode == "journal-corrupt";
  if (mode == "corrupt")
    records["cfg0"] = {1, 2, 3};
  if (mode == "interrupted")
    records["gnss_dirty"] = {1};
  ug::embedded::Capabilities caps{true, true, false, 5, "test-s3", "gateway"};
  if (mode == "portable" || mode == "undo-neutralize")
    caps.board = "waveshare-s3-eth";
  std::string error;
  const bool expected = !open_fail && !read_fail && mode != "corrupt";
  assert(ug::embedded::StartConfiguration(caps, error) == expected);
  auto snapshot = ug::embedded::Configuration();
  assert(snapshot && snapshot->device_name == "ug-rtk");
  assert(ug::embedded::ConfigurationWritable() == expected);
  if (expected)
  {
    if (mode == "rollback")
    {
      using namespace ug::embedded;
      const std::string first_hash(64, 'a'), current_hash(64, 'b');
      assert(PatchConfiguration(
          "{\"name\":\"first\",\"admin_token_sha256\":\"" + first_hash + "\"}", error));
      assert(PatchConfiguration(R"({"name":"second"})", error));
      assert(PatchConfiguration("{\"name\":\"third\",\"admin_token_sha256\":\"" + current_hash +
                                    "\",\"radio\":{\"enabled\":true,\"peer\":\"02:00:00:00:00:02\","
                                    "\"key\":\"0123456789abcdef0123456789abcdef\",\"channel\":1}}",
                                error));
      assert(BeginReceiverJournal());
      const auto immutable = Configuration();
      const auto before_records = records;
      const auto history = ConfigurationBanks();
      assert(history.generation == 3 && history.previous_available &&
             history.previous_generation == 2);
      for (auto invalid :
           {R"({"confirm":"ROLLBACK_CONFIGURATION","expected_generation":"2"})",
            R"({"confirm":"ROLLBACK_CONFIGURATION","expected_generation":3})",
            R"({"confirm":"RESET","expected_generation":"3"})",
            R"({"confirm":"ROLLBACK_CONFIGURATION","expected_generation":"18446744073709551616"})"})
        assert(!RollbackConfiguration(invalid, error));
      assert(records == before_records && Configuration()->device_name == "third");
      assert(RollbackConfiguration(
          R"({"confirm":"ROLLBACK_CONFIGURATION","expected_generation":"3"})", error));
      assert(Configuration()->device_name == "second" && immutable->device_name == "third");
      assert(Configuration()->admin_token_sha256 == current_hash && ReceiverJournalBlocked());
      assert(Configuration()->radio_enabled &&
             Configuration()->radio_peer == immutable->radio_peer &&
             Configuration()->radio_key == immutable->radio_key &&
             Configuration()->radio_channel == immutable->radio_channel);
      assert(records["gnss_dirty"] == std::vector<std::uint8_t>{1});
      assert(ConfigurationBanks().generation == 4);
      commit_fail = true;
      assert(!RollbackConfiguration(
          R"({"confirm":"ROLLBACK_CONFIGURATION","expected_generation":"4"})", error));
      assert(Configuration()->device_name == "second" && !ConfigurationWritable() &&
             ReceiverJournalBlocked());
      return 0;
    }
    if (mode == "undo-neutralize")
    {
      using namespace ug::embedded;
      // A temporary bench route is the previous generation, not user state to restore.
      assert(PatchConfiguration(
          R"({"input":"ntrip","upstream":{"enabled":true,"endpoint":{"host":"proxy.fixture.test","port":2101,"mountpoint":"BENCH","username":"bench-fixture","password":"bench-fixture"}},"radio":{"filter_enabled":true,"msm_interval_s":2}})",
          error));
      assert(PatchConfiguration(
          R"({"upstream":{"endpoint":{"host":"caster.fixture.test","mountpoint":"BASE","username":"operator-fixture","password":"operator-fixture"}},"radio":{"filter_enabled":false,"msm_interval_s":0,"enabled":true,"peer":"02:00:00:00:00:02","key":"0123456789abcdef0123456789abcdef","channel":1}})",
          error));
      assert(BeginReceiverJournal());
      const auto immutable = Configuration();
      const auto before_records = records;
      const auto before_history = ConfigurationBanks();
      std::string before_json, after_json;
      assert(EncodeSettings(*immutable, before_json, true));  // Include secret preservation.
      assert(PatchConfiguration("{}", error));
      assert(EncodeSettings(*Configuration(), after_json, true) && after_json == before_json);
      assert(Configuration()->revision == immutable->revision + 1);
      assert(immutable->upstream.host == "caster.fixture.test" && ReceiverJournalBlocked());
      const auto after_history = ConfigurationBanks();
      assert(after_history.generation == before_history.generation + 1 &&
             after_history.previous_available &&
             after_history.previous_generation == before_history.generation);
      unsigned changed = 0;
      for (const auto& pair : before_records)
        if (records.at(pair.first) != pair.second)
        {
          assert(pair.first == "cfg0" || pair.first == "cfg1");
          ++changed;
        }
      assert(changed == 1);  // No journal, identity or unrelated record is rewritten.
      assert(records.at("gnss_dirty") == std::vector<std::uint8_t>{1});
      const auto request =
          std::string(R"({"confirm":"ROLLBACK_CONFIGURATION","expected_generation":")") +
          std::to_string(after_history.generation) + R"("})";
      assert(RollbackConfiguration(request, error));
      assert(EncodeSettings(*Configuration(), after_json, true) && after_json == before_json);
      assert(Configuration()->upstream.host != "proxy.fixture.test" && ReceiverJournalBlocked());
      return 0;
    }
    if (mode == "publisher-rejection")
    {
      using namespace ug::embedded;
      assert(PatchConfiguration(
          R"({"publishers":[{"slot":0,"enabled":true,"endpoint":{"host":"caster.test","port":2101,"mountpoint":"RTCM","password":"test-secret"}}]})",
          error));
      const auto before = Configuration();
      const auto before_records = records;
      assert(!PatchConfiguration(R"({"publishers":[{"slot":0,"endpoint":{"mountpoint":""}}]})",
                                 error));
      assert(Configuration() == before && records == before_records);
      assert(Configuration()->publishers[0].enabled &&
             Configuration()->publishers[0].endpoint.mountpoint == "RTCM");
      return 0;
    }
    if (mode == "portable")
    {
      using namespace ug::embedded;
      assert(
          PatchConfiguration(R"({"name":"private-device","wifi":{"ssid":"private-ssid"}})", error));
      std::string portable, preview;
      assert(ExportPortableSettings(*Configuration(), caps, portable, error));
      const auto before_records = records;
      const auto revision = Configuration()->revision;
      assert(PreviewPortableConfiguration(portable, preview, error));
      assert(records == before_records && Configuration()->revision == revision);
      assert(!ApplyPortableConfiguration("{}", error) && records == before_records);
      assert(ApplyPortableConfiguration(portable, error));
      assert(Configuration()->device_name == "private-device" &&
             Configuration()->wifi_ssid == "private-ssid");
      assert(!ReceiverJournalBlocked());
      commit_fail = true;
      const auto before = Configuration();
      assert(!ApplyPortableConfiguration(portable, error));
      assert(Configuration() == before && !ConfigurationWritable());
      return 0;
    }
    assert(ug::embedded::PatchConfiguration(R"({"name":"updated"})", error));
    assert(snapshot->device_name == "ug-rtk");  // Immutable old readers remain valid.
    assert(ug::embedded::Configuration()->device_name == "updated");
    if (mode == "interrupted" || mode == "journal-corrupt")
    {
      assert(ug::embedded::ReceiverJournalBlocked());
      assert(!ug::embedded::BeginReceiverJournal());
    }
    else
    {
      assert(!ug::embedded::ReceiverJournalBlocked());
      assert(ug::embedded::BeginReceiverJournal());
      assert(records["gnss_dirty"] == std::vector<std::uint8_t>{1});
      assert(!ug::embedded::BeginReceiverJournal());
      assert(ug::embedded::CompleteReceiverJournal());
      assert(!ug::embedded::ReceiverJournalBlocked());
      commit_fail = true;
      assert(!ug::embedded::BeginReceiverJournal());
      assert(ug::embedded::ReceiverJournalBlocked());
    }
    commit_fail = true;
    assert(!ug::embedded::PatchConfiguration(R"({"name":"unsaved"})", error));
    assert(ug::embedded::Configuration()->device_name == "updated");
    assert(!ug::embedded::ConfigurationWritable());
  }
  else
  {
    assert(!ug::embedded::PatchConfiguration(R"({"name":"blocked"})", error));
    assert(!ug::embedded::BeginReceiverJournal());
  }
  assert(!ug::embedded::StartConfiguration(caps, error));
}
