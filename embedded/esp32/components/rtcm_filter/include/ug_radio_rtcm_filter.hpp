// SPDX-License-Identifier: LGPL-3.0-only
#pragma once
#include "ug_gateway.hpp"
#include "ug_rtcm_rules.hpp"
#include <array>
#include <cstdint>
#include <string_view>
namespace ug::embedded
{
// One routing-task owner, task-only PSRAM. No allocation or retained borrowed bytes.
class RadioRtcmFilter
{
public:
  static constexpr std::size_t kCapacity = 8;
  static constexpr std::int64_t kRetentionNs = 300000000;
  using Send = bool (*)(const Gateway::Frame*, std::size_t, void*);
  struct Stats
  {
    std::uint64_t filtered_type{}, filtered_interval{}, filtered_msm{}, incomplete{}, incoherent{},
        overflow{}, invalid{}, admission_failed{}, admitted{}, invalidated{};
    std::uint64_t last_chain_types{}, revision{};
    std::uint32_t held{}, peak{}, msm_interval_s{};
    bool enabled{}, msm_enabled{true};
  };
  bool Configure(bool enabled,
                 bool msm,
                 unsigned interval,
                 std::string_view text,
                 std::uint64_t revision,
                 std::string& error);
  bool Push(const Gateway::Frame&, std::int64_t now, Send, void*);
  void Tick(std::int64_t now, Send, void*);
  void Reset();
  const Stats& stats() const
  {
    return stats_;
  }

private:
  struct Header
  {
    unsigned type{}, station{}, epoch{}, constellation{}, iods{};
    bool msm{}, more{}, valid{};
  };
  static Header Read(const Gateway::Frame&);
  bool Flush(bool allow_msm, std::int64_t now, Send, void*);
  void ClearFrames();
  void Discard(std::uint64_t& reason);
  std::array<Gateway::Frame, kCapacity> frames_{};
  std::array<unsigned, 7> epochs_{}, last_epochs_{};
  std::array<char, 513> text_{};
  RtcmRules rules_{};
  Stats stats_{};
  std::size_t count_{}, source_{}, last_source_{};
  std::uint64_t incarnation_{}, last_incarnation_{};
  std::int64_t started_{}, last_admission_{-1}, last_decision_ns_{-1};
  unsigned station_{}, iods_{}, seen_{}, last_station_{}, last_iods_{}, last_seen_{};
  unsigned interval_{};
  bool enabled_{}, msm_{true}, draining_{}, last_decision_{}, last_failed_{};
};
static_assert(sizeof(RadioRtcmFilter) <= 12288, "Fixed PSRAM budget: at most 12 KiB");
}  // namespace ug::embedded
