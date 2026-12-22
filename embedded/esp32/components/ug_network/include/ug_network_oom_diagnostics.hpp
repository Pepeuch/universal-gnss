// SPDX-License-Identifier: LGPL-3.0-only
#pragma once
#if UG_NETWORK_ALLOCATION_TEST
#include "ug_network_allocation.hpp"
#include <array>
#include <cstdint>
namespace ug::embedded
{
// Fault-image observation only. No pointers, secrets, dynamic storage or control lease.
struct NetworkOomQuiescence
{
  std::uint64_t revision{}, link{};
  std::array<std::uint64_t, 7> withdrawal{}, acknowledged{};
  unsigned jobs_owned{}, closed{}, exposed{};
  bool explicitly_off{}, helper_idle{};
  bool Ready() const
  {
    if (!explicitly_off || !helper_idle || jobs_owned != 127 || closed != 127)
      return false;
    for (unsigned i = 1; i < 7; ++i)
      if ((exposed & (1u << i)) && (!withdrawal[i] || acknowledged[i] != withdrawal[i]))
        return false;
    return true;
  }
};
struct NetworkOomCleanup
{
  std::uint64_t event{}, revision{}, link{}, source{};
  std::int64_t begin_us{}, end_us{};
  NetworkAllocationStats input;
  bool caught_bad_alloc{}, owner_released{};
};
enum class NetworkOomCheckState : unsigned
{
  kNone,
  kPending,
  kChecking,
  kComplete,
  kRejected
};
struct NetworkOomRequest
{
  std::uint64_t id{}, revision{};
};
struct NetworkOomCheck
{
  NetworkOomRequest request;
  NetworkOomCheckState state{};
  NetworkOomQuiescence before;
  std::uint64_t begin_event{}, end_event{};
  std::int64_t begin_us{}, end_us{};
  bool stable{}, sdk_integrity{}, arena_integrity{};
};
struct NetworkOomSnapshot
{
  std::uint64_t boot{}, sequence{}, cleanup_count{};
  NetworkOomCleanup cleanup;
  NetworkOomCheck check;
  bool overflow{};
};
// Initialized before publishing the network task, never resets during that boot.
void InitializeNetworkOomDiagnostics();
NetworkOomSnapshot NetworkOomDiagnostics();
void RecordNetworkOomCleanup(std::uint64_t revision,
                             std::uint64_t link,
                             std::uint64_t source,
                             std::int64_t begin_us,
                             bool caught_bad_alloc,
                             bool owner_released);
// At most one pending/checking request. Zero means rejected, never successful.
std::uint64_t RequestNetworkOomIntegrity(std::uint64_t revision);
NetworkOomRequest PendingNetworkOomIntegrity();
bool BeginNetworkOomIntegrity(NetworkOomRequest request, const NetworkOomQuiescence& before);
void FinishNetworkOomIntegrity(NetworkOomRequest request, bool stable, bool sdk, bool arena);
}  // namespace ug::embedded
#endif
