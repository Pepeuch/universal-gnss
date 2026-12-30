// SPDX-License-Identifier: LGPL-3.0-only
#include "ug_settings_store.hpp"
#include "universal_gnss_protocols/rtcm_crc24q.hpp"
#include <cassert>
using namespace ug::embedded;
struct Memory final : SettingsStorage
{
  std::vector<std::uint8_t> banks[2];
  bool fail = false, read_error = false, torn = false;
  BlobRead Read(unsigned slot, std::vector<std::uint8_t>& out) override
  {
    if (read_error)
      return BlobRead::kError;
    out = banks[slot];
    return out.empty() ? BlobRead::kMissing : BlobRead::kFound;
  }
  bool Write(unsigned slot, const std::vector<std::uint8_t>& in) override
  {
    if (fail)
      return false;
    banks[slot] = in;
    if (torn)
    {
      banks[slot].resize(50);
      return false;
    }
    return true;
  }
};
int main()
{
  Capabilities caps{true, true, false, 5, "s3", "gateway"};
  Memory mem;
  SettingsStore store(mem, caps);
  Settings out;
  std::string error;
  assert(!store.Save(DefaultSettings(caps), error));
  assert(store.Load(out, error) && out.device_name == "ug-rtk" && store.generation() == 0);
  out.device_name = "first";
  assert(store.Save(out, error));
  assert(store.generation() == 1 && !mem.banks[0].empty() && mem.banks[1].empty());
  out.device_name = "second";
  assert(store.Save(out, error));
  assert(store.generation() == 2 && !mem.banks[1].empty());
  SettingsStore restart(mem, caps);
  assert(restart.Load(out, error) && out.device_name == "second");
  mem.fail = true;
  out.device_name = "not-saved";
  assert(!restart.Save(out, error));
  mem.fail = false;
  assert(!restart.Save(out, error));  // Reload required after ambiguous write.
  assert(restart.Load(out, error) && out.device_name == "second");
  // Power interruption/torn inactive bank: old committed configuration remains usable.
  mem.torn = true;
  out.device_name = "torn";
  assert(!restart.Save(out, error));
  mem.torn = false;
  SettingsStore recovery(mem, caps);
  assert(recovery.Load(out, error));
  assert(recovery.recovered() && out.device_name == "second");
  out.device_name = "third";
  assert(recovery.Save(out, error));
  // Checksum failure falls back to the intact older bank, without erasing either.
  mem.banks[0].back() ^= 1;
  SettingsStore checksum(mem, caps);
  assert(checksum.Load(out, error));
  assert(checksum.recovered() && out.device_name == "second");
  mem.banks[1].back() ^= 1;
  SettingsStore both_bad(mem, caps);
  assert(!both_bad.Load(out, error));
  assert(!both_bad.Save(DefaultSettings(caps), error));
  mem = {};
  SettingsStore fresh(mem, caps);
  assert(fresh.Load(out, error));
  assert(fresh.Save(out, error));
  auto& rec = mem.banks[0];
  rec[4] = 2;
  auto crc = universal_gnss_protocols::ComputeRtcmCrc24Q(rec.data(), rec.size() - 3);
  for (unsigned i = 0; i < 3; ++i)
    rec[rec.size() - 3 + i] = crc >> (i * 8);
  SettingsStore future(mem, caps);
  assert(!future.Load(out, error));
  assert(!future.Save(out, error));
  mem.read_error = true;
  SettingsStore io(mem, caps);
  assert(!io.Load(out, error));
  Memory undo;
  SettingsStore history(undo, caps);
  assert(history.Load(out, error));
  std::uint64_t old_generation = 0;
  Settings old;
  assert(!history.Previous(0, old, old_generation, error));
  out.device_name = "undo-first";
  assert(history.Save(out, error));
  assert(!history.Previous(1, old, old_generation, error));
  out.device_name = "undo-second";
  assert(history.Save(out, error));
  const auto latest_bank = undo.banks[1];
  assert(!history.Previous(1, old, old_generation, error));
  assert(history.Previous(2, old, old_generation, error) && old_generation == 1 &&
         old.device_name == "undo-first");
  assert(undo.banks[1] == latest_bank);  // Preparation is read-only.
  assert(history.Save(old, error) && history.generation() == 3 && undo.banks[1] == latest_bank);
  undo.banks[0].back() ^= 1;
  assert(!history.Previous(3, old, old_generation, error) && !history.can_write());
  assert(undo.banks[1] == latest_bank);  // Do not overwrite the sole intact bank.
  SettingsStore after_fault(undo, caps);
  assert(after_fault.Load(out, error) && out.device_name == "undo-second");
  assert(!after_fault.Previous(2, old, old_generation, error));
  undo.read_error = true;
  assert(!after_fault.Previous(2, old, old_generation, error) && !after_fault.can_write());
  Memory filters_memory;
  SettingsStore filters_store(filters_memory, caps);
  Settings filtered;
  assert(filters_store.Load(filtered, error));
  for (unsigned i = 0; i < 5; ++i)
    filtered.publishers[i].rtcm_messages = std::to_string(1001 + i) + "(10),1077";
  assert(filters_store.Save(filtered, error));
  SettingsStore boot(filters_memory, caps);
  Settings after_boot;
  assert(boot.Load(after_boot, error));
  for (unsigned i = 0; i < 5; ++i)
    assert(after_boot.publishers[i].rtcm_messages == filtered.publishers[i].rtcm_messages);
  // An older valid bank omitted filter fields: never impose the new preset.
  auto& legacy_record = filters_memory.banks[0];
  std::string payload(legacy_record.begin() + 20, legacy_record.end() - 3);
  const std::string key = "\"rtcm_messages\":\"";
  for (;;)
  {
    auto at = payload.find(key);
    if (at == std::string::npos)
      break;
    auto end = payload.find('"', at + key.size());
    assert(end != std::string::npos && payload[end + 1] == ',');
    payload.erase(at, end + 2 - at);
  }
  legacy_record.resize(20);
  for (unsigned i = 0; i < 4; ++i)
    legacy_record[16 + i] = (payload.size() >> (8 * i)) & 255;
  legacy_record.insert(legacy_record.end(), payload.begin(), payload.end());
  auto check =
      universal_gnss_protocols::ComputeRtcmCrc24Q(legacy_record.data(), legacy_record.size());
  legacy_record.push_back(check);
  legacy_record.push_back(check >> 8);
  legacy_record.push_back(check >> 16);
  SettingsStore legacy_boot(filters_memory, caps);
  Settings legacy_settings;
  assert(legacy_boot.Load(legacy_settings, error));
  for (const auto& publisher : legacy_settings.publishers)
    assert(publisher.rtcm_messages.empty());
  Memory radio_memory;
  auto radio_caps = caps;
  radio_caps.board = "waveshare-s3-eth";
  SettingsStore radio_store(radio_memory, radio_caps);
  Settings radio_settings;
  assert(radio_store.Load(radio_settings, error));
  radio_settings.radio_filter_enabled = true;
  radio_settings.radio_msm_interval_s = 3;
  radio_settings.radio_rtcm_messages = "1006(10),1230";
  assert(radio_store.Save(radio_settings, error));
  SettingsStore radio_boot(radio_memory, radio_caps);
  Settings restored_radio;
  assert(radio_boot.Load(restored_radio, error));
  assert(restored_radio.radio_filter_enabled && restored_radio.radio_msm_interval_s == 3 &&
         restored_radio.radio_rtcm_messages == radio_settings.radio_rtcm_messages);
  restored_radio.radio_filter_enabled = false;
  assert(radio_boot.Save(restored_radio, error));
  Settings previous_radio;
  std::uint64_t previous_radio_generation;
  assert(radio_boot.Previous(
      radio_boot.generation(), previous_radio, previous_radio_generation, error));
  assert(previous_radio.radio_filter_enabled && previous_radio.radio_msm_interval_s == 3);
}
