// SPDX-License-Identifier: LGPL-3.0-only
#include "ug_radio_rtcm_filter.hpp"
#include "ug_rtcm.h"
#include <algorithm>
#include <cstring>
namespace ug::embedded
{
RadioRtcmFilter::Header RadioRtcmFilter::Read(const Gateway::Frame& f)
{
  Header h;
  if (f.size > f.bytes.size() || f.size < 8 || !ug_rtcm_frame_valid(f.bytes.data(), f.size))
    return h;
  h.type = (unsigned(f.bytes[3]) << 4) | (f.bytes[4] >> 4);
  h.msm = h.type / 10 >= 107 && h.type / 10 <= 113 && h.type % 10 >= 1 && h.type % 10 <= 7;
  h.valid = true;
  if (!h.msm)
    return h;
  // Read only the common header. No measurement decoding or RTCM rewriting.
  if (f.size < 28)
  {
    h.valid = false;
    return h;
  }
  auto bits = [&](unsigned offset, unsigned n) {
    unsigned v = 0;
    for (unsigned i = 0; i < n; ++i)
      v = (v << 1) | ((f.bytes[3 + (offset + i) / 8] >> (7 - (offset + i) % 8)) & 1);
    return v;
  };
  h.station = bits(12, 12);
  h.epoch = bits(24, 30);
  h.more = bits(54, 1);
  h.iods = bits(55, 3);
  h.constellation = h.type / 10 - 107;
  return h;
}
bool RadioRtcmFilter::Configure(bool enabled,
                                bool msm,
                                unsigned interval,
                                std::string_view text,
                                std::uint64_t revision,
                                std::string& error)
{
  if (enabled == enabled_ && msm == msm_ && interval == interval_ && text == text_.data())
  {
    stats_.revision = revision;
    return true;
  }
  RtcmRules candidate;
  if (interval > 86400 || !candidate.Configure(text, error))
    return false;
  if (!candidate.Unrestricted())
    for (unsigned family = 107; family <= 113; ++family)
      for (unsigned variant = 1; variant <= 7; ++variant)
        if (candidate.Selects(family * 10 + variant))
        {
          error = "MSM observations use a common group cadence";
          return false;
        }
  Reset();
  rules_ = candidate;
  std::fill(text_.begin(), text_.end(), 0);
  std::copy(text.begin(), text.end(), text_.begin());
  enabled_ = enabled;
  msm_ = msm;
  interval_ = interval;
  // A continuation has no start marker. Resynchronize at an end before filtering.
  draining_ = enabled && msm && interval != 0;
  stats_.enabled = enabled;
  stats_.revision = revision;
  stats_.msm_enabled = msm;
  stats_.msm_interval_s = interval;
  return true;
}
void RadioRtcmFilter::ClearFrames()
{
  for (std::size_t i = 0; i < count_; ++i)
  {
    frames_[i].bytes.fill(0);
    frames_[i].size = 0;
  }
}
void RadioRtcmFilter::Reset()
{
  stats_.invalidated += count_;
  ClearFrames();
  count_ = stats_.held = seen_ = last_seen_ = 0;
  last_admission_ = -1;
  last_decision_ns_ = -1;
  rules_.ResetHistory();
  stats_.last_chain_types = 0;
  last_failed_ = false;
  draining_ = enabled_ && msm_ && interval_ != 0;
}
void RadioRtcmFilter::Discard(std::uint64_t& reason)
{
  reason += count_;
  ClearFrames();
  count_ = stats_.held = seen_ = 0;
  draining_ = true;
}
bool RadioRtcmFilter::Flush(bool allow_msm, std::int64_t now, Send send, void* context)
{
  (void)now;
  const bool accepted = !allow_msm || send(frames_.data(), count_, context);
  if (!allow_msm)
    stats_.filtered_msm += count_;
  else if (accepted)
    stats_.admitted += count_;
  else
    stats_.admission_failed += count_;
  ClearFrames();
  count_ = stats_.held = seen_ = 0;
  return accepted;
}
void RadioRtcmFilter::Tick(std::int64_t now, Send send, void* context)
{
  if (count_ && (now < started_ || now - started_ >= kRetentionNs))
  {
    Discard(stats_.incomplete);
  }
  if (last_decision_ns_ >= 0 &&
      (now < last_decision_ns_ || now - last_decision_ns_ >= kRetentionNs))
  {
    last_seen_ = 0;
    last_decision_ns_ = -1;
    last_failed_ = false;
  }
  (void)send;
  (void)context;
}
bool RadioRtcmFilter::Push(const Gateway::Frame& f, std::int64_t now, Send send, void* context)
{
  if (!enabled_)
    return send(&f, 1, context);  // Exact transparent bypass.
  Tick(now, send, context);
  auto h = Read(f);
  if (!h.valid || f.receipt_ns < 0 || now < f.receipt_ns || now - f.receipt_ns > 1000000000LL)
  {
    Discard(stats_.incomplete);
    ++stats_.invalid;
    return true;
  }
  if (!h.msm)
  {
    // Metadata keeps its own policy and immediate admission, even while an MSM
    // chain is pending, draining, or rejected. It may precede the delayed MSM.
    if (!rules_.Selects(h.type))
    {
      ++stats_.filtered_type;
      return true;
    }
    if (!rules_.Allows(h.type, now))
    {
      ++stats_.filtered_interval;
      return true;
    }
    const bool ok = send(&f, 1, context);
    if (ok)
    {
      rules_.Sent(h.type, now);
      ++stats_.admitted;
    }
    else
      ++stats_.admission_failed;
    return ok;
  }
  // No decimation means no need to delay or interpret complete observation chains.
  if (h.msm && (!msm_ || interval_ == 0))
  {
    if (!msm_)
    {
      ++stats_.filtered_msm;
      return true;
    }
    const bool ok = send(&f, 1, context);
    if (ok)
      ++stats_.admitted;
    else
      ++stats_.admission_failed;
    return ok;
  }
  if (h.msm && draining_)
  {
    ++stats_.incomplete;
    if (!h.more)
      draining_ = false;
    return true;
  }
  if (count_ &&
      (source_ != f.source || incarnation_ != f.incarnation ||
       (h.msm && (station_ != h.station || iods_ != h.iods ||
                  ((seen_ & (1U << h.constellation)) && epochs_[h.constellation] != h.epoch)))))
  {
    Discard(stats_.incoherent);
    if (h.msm)
    {
      ++stats_.incoherent;
      if (!h.more)
        draining_ = false;
      return true;
    }
  }
  if (count_ == kCapacity)
  {
    Discard(stats_.overflow);
    ++stats_.overflow;
    if (h.msm && !h.more)
      draining_ = false;
    return true;
  }
  if (!count_)
  {
    source_ = f.source;
    incarnation_ = f.incarnation;
    started_ = now;
    station_ = h.station;
    iods_ = h.iods;
  }
  frames_[count_++] = f;
  stats_.held = count_;
  stats_.peak = std::max(stats_.peak, stats_.held);
  seen_ |= 1U << h.constellation;
  epochs_[h.constellation] = h.epoch;
  if (h.more)
    return true;
  // Repeated same-epoch chunks reuse the decision; unrelated GNSS time domains
  // are NEVER compared. MMI links the constellations of this observed chain.
  bool repeated = source_ == last_source_ && incarnation_ == last_incarnation_ &&
                  station_ == last_station_ && iods_ == last_iods_;
  unsigned overlap = seen_ & last_seen_;
  repeated = repeated && overlap;
  for (unsigned i = 0; i < 7; ++i)
    if ((overlap & (1U << i)) && epochs_[i] != last_epochs_[i])
      repeated = false;
  bool allow = repeated ? last_decision_
                        : (last_admission_ < 0 ||
                           (now >= last_admission_ &&
                            now - last_admission_ >= std::int64_t(interval_) * 1000000000LL));
  if (!repeated)
    last_decision_ns_ = now;  // Repeated chunks never renew the observation cache.
  stats_.last_chain_types = 0;
  for (std::size_t i = 0; i < count_; ++i)
  {
    auto t = Read(frames_[i]);
    if (t.msm)
      stats_.last_chain_types |= UINT64_C(1) << (t.constellation * 7 + t.type % 10 - 1);
  }
  last_seen_ = seen_;
  last_epochs_ = epochs_;
  last_source_ = source_;
  last_incarnation_ = incarnation_;
  last_station_ = station_;
  last_iods_ = iods_;
  if (repeated && last_failed_)
  {
    // A previous chunk failed admission; suppress its continuation as an
    // incomplete observation, never label the transport failure as policy.
    stats_.incomplete += count_;
    ClearFrames();
    count_ = stats_.held = seen_ = 0;
    return true;
  }
  const bool ok = Flush(allow, now, send, context);
  last_failed_ = allow && !ok;
  last_decision_ = allow && ok;
  if (allow && ok && !repeated)
    last_admission_ = now;
  return ok;
}
}  // namespace ug::embedded
