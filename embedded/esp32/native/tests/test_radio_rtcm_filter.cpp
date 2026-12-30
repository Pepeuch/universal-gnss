// SPDX-License-Identifier: LGPL-3.0-only
#include "ug_radio_rtcm_filter.hpp"
#include "ug_rtcm.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <vector>
using namespace ug::embedded;
using Frame = Gateway::Frame;
static std::vector<std::vector<Frame>> batches;
static bool refuse;
static bool Save(const Frame* f, std::size_t n, void*)
{
  assert(n && n <= 8);
  if (refuse)
    return false;
  batches.emplace_back(f, f + n);
  return true;
}
static Frame Make(unsigned type,
                  unsigned epoch,
                  bool more,
                  std::int64_t now,
                  unsigned station = 7,
                  unsigned iods = 0)
{
  Frame f;
  f.size = 28;
  f.source = 1;
  f.incarnation = 1;
  f.receipt_ns = now;
  f.bytes[0] = 0xd3;
  f.bytes[2] = 22;
  auto put = [&](unsigned off, unsigned n, unsigned value) {
    for (unsigned i = 0; i < n; ++i)
      if (value & (1U << (n - 1 - i)))
        f.bytes[3 + (off + i) / 8] |= 1U << (7 - (off + i) % 8);
  };
  put(0, 12, type);
  put(12, 12, station);
  put(24, 30, epoch);
  put(54, 1, more);
  put(55, 3, iods);
  std::uint32_t crc;
  assert(ug_rtcm_crc24q(f.bytes.data(), f.size - 3, &crc));
  f.bytes[f.size - 3] = crc >> 16;
  f.bytes[f.size - 2] = crc >> 8;
  f.bytes[f.size - 1] = crc;
  return f;
}
static void Group(RadioRtcmFilter& f, unsigned epoch, std::int64_t now, bool admitted = true)
{
  unsigned types[] = {1077, 1087, 1097, 1127};
  for (unsigned i = 0; i < 4; ++i)
  {
    auto frame = Make(types[i], epoch + i * 100000, i != 3, now);
    assert(f.Push(frame, now, Save, nullptr) == (i != 3 || admitted));
  }
}
static void Replay(const char* path)
{
  std::ifstream input(path, std::ios::binary);
  assert(input.good());
  const std::vector<unsigned char> data((std::istreambuf_iterator<char>(input)), {});
  RadioRtcmFilter off, filtered;
  std::string error;
  assert(filtered.Configure(true, true, 2, "", 1, error));
  batches.clear();
  std::vector<Frame> source;
  for (std::size_t i = 0; i + 6 <= data.size();)
  {
    if (data[i] != 0xd3)
    {
      ++i;
      continue;
    }
    std::size_t n = ((data[i + 1] & 3) << 8) + data[i + 2] + 6;
    if (i + n > data.size() || !ug_rtcm_frame_valid(data.data() + i, n))
    {
      ++i;
      continue;
    }
    Frame frame;
    frame.size = n;
    frame.source = 0;
    frame.incarnation = 1;
    frame.receipt_ns = source.size() * 1000000LL;
    std::copy(data.begin() + i, data.begin() + i + n, frame.bytes.begin());
    source.push_back(frame);
    assert(off.Push(frame, frame.receipt_ns, Save, nullptr));
    i += n;
  }
  assert(batches.size() == source.size());
  for (std::size_t i = 0; i < source.size(); ++i)
    assert(batches[i][0].size == source[i].size && batches[i][0].bytes == source[i].bytes);
  RadioRtcmFilter pass;
  assert(pass.Configure(true, true, 0, " ", 1, error));
  batches.clear();
  for (const auto& frame : source)
    assert(pass.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == source.size());
  for (std::size_t i = 0; i < source.size(); ++i)
    assert(batches[i][0].size == source[i].size && batches[i][0].bytes == source[i].bytes);
  batches.clear();
  for (const auto& frame : source)
    assert(filtered.Push(frame, frame.receipt_ns, Save, nullptr));
  for (const auto& batch : batches)
    for (const auto& frame : batch)
      assert(ug_rtcm_frame_valid(frame.bytes.data(), frame.size));
  std::printf("Capture replay: %zu frames exact in transparent mode; filtered admitted=%llu, "
              "MSM=%llu, incoherent=%llu (synthetic receipt clock, NOT RF evidence)\n",
              source.size(),
              (unsigned long long)filtered.stats().admitted,
              (unsigned long long)filtered.stats().filtered_msm,
              (unsigned long long)filtered.stats().incoherent);
}
int main(int argc, char** argv)
{
  RadioRtcmFilter f;
  std::string error;
  auto frame = Make(1077, 1, false, 0);
  assert(f.Push(frame, 0, Save, nullptr));
  assert(batches.size() == 1 && batches[0][0].bytes == frame.bytes);
  assert(!f.Configure(true, true, 1, "1077,1005", 1, error));
  assert(!f.Configure(true, true, 86401, "", 1, error));
  assert(f.Configure(true, true, 2, "1005(10),1230", 2, error));
  batches.clear();
  assert(f.Push(frame, 0, Save, nullptr));  // Synchronization end, not partial epoch transmission.
  assert(batches.empty());
  Group(f, 100, 10000000);
  assert(batches.size() == 1 && batches[0].size() == 4);
  const unsigned expected_types[] = {1077, 1087, 1097, 1127};
  for (unsigned i = 0; i < 4; ++i)
  {
    auto want = Make(expected_types[i], 100 + i * 100000, i != 3, 10000000);
    assert(batches[0][i].bytes == want.bytes);
  }
  Group(f, 101, 1000000000);
  assert(batches.size() == 1 && f.stats().filtered_msm == 4);
  Group(f, 102, 2010000000);
  assert(batches.size() == 2);
  // More than one independent packet of the same MSM type/epoch is not decimated again.
  frame = Make(1077, 102, false, 2020000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == 3);
  // Different station is not mistaken for an already admitted epoch.
  frame = Make(1077, 102, false, 2030000000, 8);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == 3);
  auto non = Make(1005, 0, false, 2040000000);
  assert(f.Push(non, non.receipt_ns, Save, nullptr));
  assert(batches.size() == 4);
  non.receipt_ns++;
  assert(f.Push(non, non.receipt_ns, Save, nullptr));
  assert(batches.size() == 4 && f.stats().filtered_interval == 1);
  non = Make(1006, 0, false, 2050000000);
  assert(f.Push(non, non.receipt_ns, Save, nullptr));
  assert(f.stats().filtered_type == 1);
  // Timer expires even without the next incoming frame, and no bytes are emitted.
  frame = Make(1077, 103, true, 3000000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(f.stats().held == 1);
  f.Tick(frame.receipt_ns + RadioRtcmFilter::kRetentionNs, Save, nullptr);
  assert(!f.stats().held);
  auto size = batches.size();
  frame = Make(1087, 103, false, 3300000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size);
  // Metadata is independent even while a chain is held and then overflows.
  frame = Make(1077, 104, true, 4000000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  non = Make(1230, 0, false, 4000000000);
  size = batches.size();
  assert(f.Push(non, non.receipt_ns, Save, nullptr));
  assert(batches.size() == size + 1 && batches.back()[0].bytes == non.bytes && f.stats().held == 1);
  // The ninth MSM discards the whole bounded chain, not the metadata.
  for (unsigned i = 1; i < 9; ++i)
  {
    frame = Make(1077, 104, true, 4000000000);
    assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  }
  assert(f.stats().overflow == 9 && !f.stats().held);
  frame = Make(1087, 104, false, 4000000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1077, 105, true, 5000000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1087, 105, false, 5000000000, 8);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(f.stats().incoherent == 2);
  // Atomic sender refusal does not consume the next group's cadence.
  refuse = true;
  Group(f, 106, 6000000000, false);
  assert(f.stats().admission_failed == 4);
  size = batches.size();
  const auto filtered_before_failure = f.stats().filtered_msm;
  refuse = false;
  frame = Make(1077, 106, false, 6010000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size && f.stats().filtered_msm == filtered_before_failure);
  refuse = false;
  Group(f, 107, 6100000000);
  assert(batches.back().size() == 4);
  // Disable restores exact transparent forwarding even for a short historic fixture.
  assert(f.Configure(false, false, 123, "1005", 3, error));
  frame = Make(1087, 200, true, 7000000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.back()[0].bytes == frame.bytes);
  // Drop MSM explicitly while retaining non-MSM rules.
  assert(f.Configure(true, false, 0, "1230", 4, error));
  size = batches.size();
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size);
  non = Make(1230, 0, false, 7000000000);
  assert(f.Push(non, non.receipt_ns, Save, nullptr));
  assert(batches.size() == size + 1);
  // Replacement and IODS mismatch never leak a partial chain. GLONASS day bits
  // are not compared to GPS/Galileo/BeiDou epochs in Group().
  assert(f.Configure(true, true, 1, "", 5, error));
  frame = Make(1077, 1, false, 8000000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1077, 2, true, 8000000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1087, 2, false, 8000000000, 7, 1);
  size = batches.size();
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size);
  frame = Make(1077, 3, true, 8100000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1087, 3, false, 8100000000);
  frame.incarnation = 2;
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size);
  // A configuration replacement abandons held bytes and waits for a new end.
  frame = Make(1077, 4, true, 8200000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(f.Configure(true, true, 2, "1005", 6, error));
  assert(!f.stats().held);
  frame = Make(1087, 4, false, 8200000000);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size && f.stats().invalidated >= 1);
  assert(f.Configure(true, false, 0, "1005(10)", 7, error));
  non = Make(1005, 0, false, 9000000000);
  assert(f.Push(non, non.receipt_ns, Save, nullptr));
  size = batches.size();
  assert(f.Push(non, non.receipt_ns + 1, Save, nullptr));
  assert(batches.size() == size);
  f.Reset();  // A replacement source must not inherit the previous metadata cadence.
  assert(f.stats().last_chain_types == 0);
  assert(f.Push(non, non.receipt_ns + 2, Save, nullptr));
  assert(batches.size() == size + 1);
  assert(f.Configure(true, true, 1, "", 8, error));
  frame = Make(1077, 9, false, 10000000000LL);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));  // Resynchronize.
  size = batches.size();
  frame = Make(1077, 10, true, 10000000000LL);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1077, 11, false, 10000000000LL);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size);  // Reordered/missing boundary within one GNSS clock.
  frame = Make(1077, (1U << 30) - 1, true, 11000000000LL);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1087, (6U << 27) + 86400000, false, 11000000000LL);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size + 1 && batches.back().size() == 2);
  frame = Make(1074, 0, true, 12000000000LL);
  const auto msm4 = frame;
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  frame = Make(1077, 0, false, 12000000000LL);
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size + 2 && batches.back().size() == 2);
  assert(batches.back()[0].bytes == msm4.bytes && batches.back()[1].bytes == frame.bytes);
  // Equal raw epochs after a long gap/rollover are new physical observations.
  frame = Make(1077, 7, false, 12100000000LL);
  size = batches.size();
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size);  // Too early for the common cadence.
  frame.receipt_ns += 604800000000000LL;
  assert(f.Push(frame, frame.receipt_ns, Save, nullptr));
  assert(batches.size() == size + 1);  // No immortal cached rejection.
  std::printf(
      "Filter payload sizeof=%zu, frame=%zu, bound=12288 bytes, capacity=8 retention=300ms\n",
      sizeof(f),
      sizeof(Frame));
  if (argc == 2)
    Replay(argv[1]);
}
