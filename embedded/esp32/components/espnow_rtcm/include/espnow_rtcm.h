/* Derived from esp32-rtk-gateway commit 7a1ec69f5e9d07522c0284ec2dbae380f72c7e85.
 * GPL-3.0; see embedded/esp32/licenses/legacy-GPL-3.0.txt.
 * UG adaptations retain the original protocol; provenance: migration/legacy_inventory.json.
 */
#pragma once
#include "esp_err.h"
#include "espnow_rtcm_output.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* Before start only. Explicit runtime peer and private 16-byte LMK, no fallback. */
esp_err_t espnow_rtcm_configure_secure(const char* peer_mac, const char* key_hex, uint8_t channel);
esp_err_t espnow_rtcm_start(void);
/* ROVER only, before start. Overrides USB; caller owns a pre-initialized bounded writer. */
esp_err_t espnow_rtcm_set_rover_writer(espnow_rtcm_write_fn, void* context);
/* BASE only: one NTRIP task owns this streaming parser. Never waits for radio. */
void espnow_rtcm_ntrip_reset(void);
void espnow_rtcm_ntrip_response(bool icy);
void espnow_rtcm_ntrip_bytes(const uint8_t* data, size_t len);

/* Gateway-owner only; queues a whole validated frame, never waits for radio. */
esp_err_t espnow_rtcm_send_frame(const uint8_t* frame, size_t len);
/* IDF monotonic receipt in wrapping milliseconds; queueing does not renew freshness. */
esp_err_t espnow_rtcm_send_frame_at(const uint8_t* frame, size_t len, uint32_t receipt_ms);

/* Atomic whole-group admission to the EXISTING bounded mailbox, never RF delivery. */
typedef struct
{
  const uint8_t* bytes;
  size_t size;
  uint32_t receipt_ms;
} espnow_rtcm_batch_frame_t;
esp_err_t espnow_rtcm_send_batch_at(const espnow_rtcm_batch_frame_t*, size_t count);

/* Invalidate pending transmissions; does not clear late-callback quarantine. */
void espnow_rtcm_invalidate_pending(void);

/* Snapshot counters; never emits diagnostics into the rover's RTCM USB stream. */
typedef struct
{
  bool started, tx_quarantined;
  uint8_t effective_channel;
  uint32_t queued;
  uint64_t dropped, invalid, tx_frames, tx_packets_acknowledged, tx_failures;
  uint64_t rx_packets, rx_frames, rx_crc16_errors, rx_crc24q_errors, reassembly_expired,
      reassembly_abandoned;
  uint64_t usb_bytes, usb_frames, usb_errors;
  uint64_t output_bytes, output_frames, output_errors;
} espnow_rtcm_stats_t;
void espnow_rtcm_get_stats(espnow_rtcm_stats_t* result);
/* Task context with cache enabled. Ages use wrapping monotonic receipt milliseconds.
 * Maxima and core mask cover this boot. Stack is the worker's sampled high-water
 * mark in bytes (zero before the first sample). Other targets return available=false.
 */
typedef struct
{
  bool available, oldest_valid;
  uint32_t capacity, depth, peak, oldest_age_ms, max_dequeue_age_ms;
  uint32_t max_push_lock_hold_us, max_pop_lock_hold_us, enter_delay_us_max;
  uint32_t worker_stack_min_bytes, observed_core_mask;
} espnow_rtcm_queue_diagnostics_t;
void espnow_rtcm_get_queue_diagnostics(espnow_rtcm_queue_diagnostics_t* out);
/* Permanent software TX stop for a pairing change; only a new boot can release it. */
void espnow_rtcm_stop_until_reboot(void);
bool espnow_rtcm_configuration_matches(const char* peer, const char* key, uint8_t channel);
