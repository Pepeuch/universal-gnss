// SPDX-License-Identifier: LGPL-3.0-only
#include "ug_network_oom_diagnostics.hpp"
#if UG_NETWORK_ALLOCATION_TEST
#include "esp_random.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include <limits>
namespace ug::embedded
{
namespace
{
// Bounded diagnostic-only DRAM. No arena capacity/allocator policy change.
NetworkOomSnapshot evidence;
portMUX_TYPE evidence_guard = portMUX_INITIALIZER_UNLOCKED;
struct Lock
{
  Lock()
  {
    portENTER_CRITICAL(&evidence_guard);
  }
  ~Lock()
  {
    portEXIT_CRITICAL(&evidence_guard);
  }
};
std::uint64_t Next()
{
  if (evidence.sequence == std::numeric_limits<std::uint64_t>::max())
  {
    evidence.overflow = true;
    return 0;
  }
  return ++evidence.sequence;
}
}  // namespace
void InitializeNetworkOomDiagnostics()
{
  // Diagnostic boot nonce only, not a key or a cryptographic entropy assertion.
  const auto nonce = (std::uint64_t(esp_random()) << 32) | esp_random();
  Lock lock;
  if (!evidence.boot)
    evidence.boot = nonce ? nonce : 1;
}
NetworkOomSnapshot NetworkOomDiagnostics()
{
  Lock lock;
  return evidence;
}
void RecordNetworkOomCleanup(std::uint64_t revision,
                             std::uint64_t link,
                             std::uint64_t source,
                             std::int64_t begin_us,
                             bool caught_bad_alloc,
                             bool owner_released)
{
  // Existing allocator metrics lock is released before the publication lock.
  const auto input = NetworkCppAllocations()[1];
  const auto end_us = esp_timer_get_time();
  Lock lock;
  const auto event = Next();
  if (event)
  {
    ++evidence.cleanup_count;
    evidence.cleanup = {
        event, revision, link, source, begin_us, end_us, input, caught_bad_alloc, owner_released};
  }
}
std::uint64_t RequestNetworkOomIntegrity(std::uint64_t revision)
{
  Lock lock;
  if (!evidence.boot || evidence.overflow ||
      evidence.check.state == NetworkOomCheckState::kPending ||
      evidence.check.state == NetworkOomCheckState::kChecking)
    return 0;
  const auto id = Next();
  if (id)
  {
    evidence.check = {};
    evidence.check.request = {id, revision};
    evidence.check.state = NetworkOomCheckState::kPending;
  }
  return id;
}
NetworkOomRequest PendingNetworkOomIntegrity()
{
  Lock lock;
  return evidence.check.state == NetworkOomCheckState::kPending ? evidence.check.request
                                                                : NetworkOomRequest{};
}
bool BeginNetworkOomIntegrity(NetworkOomRequest request, const NetworkOomQuiescence& before)
{
  Lock lock;
  auto& check = evidence.check;
  if (!request.id || check.request.id != request.id || check.request.revision != request.revision ||
      check.state != NetworkOomCheckState::kPending || evidence.overflow)
    return false;
  if (request.revision != before.revision)
  {
    check.state = NetworkOomCheckState::kRejected;
    return false;
  }
  if (!before.Ready())
    return false;
  check.before = before;
  check.begin_event = Next();
  check.begin_us = esp_timer_get_time();
  check.state =
      check.begin_event ? NetworkOomCheckState::kChecking : NetworkOomCheckState::kRejected;
  return check.state == NetworkOomCheckState::kChecking;
}
void FinishNetworkOomIntegrity(NetworkOomRequest request, bool stable, bool sdk, bool arena)
{
  const auto end_us = esp_timer_get_time();
  Lock lock;
  auto& check = evidence.check;
  if (check.state != NetworkOomCheckState::kChecking || check.request.id != request.id)
    return;
  check.end_event = Next();
  check.end_us = end_us;
  check.stable = stable;
  check.sdk_integrity = sdk;
  check.arena_integrity = arena;
  check.state =
      stable && check.end_event ? NetworkOomCheckState::kComplete : NetworkOomCheckState::kRejected;
}
}  // namespace ug::embedded
#endif
