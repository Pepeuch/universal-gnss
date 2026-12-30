// SPDX-License-Identifier: LGPL-3.0-only
#include "esp_eth.h"
#include "esp_event.h"
#include "esp_log.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "ug_board.hpp"
#include "ug_commission.hpp"
#include "ug_configuration.hpp"
#include "ug_gateway_service.hpp"
#include "ug_memory_diagnostics.hpp"
#include "ug_s3_execution_policy.h"
#include "ug_services.hpp"
#include "ug_supervisor.hpp"
#include "ug_tls_bootstrap.hpp"
#include "ug_wait.hpp"
#include "ug_web.hpp"
#include "ug_web_auth_platform.hpp"
#include "ug_wifi.hpp"
extern "C" {
#include "espnow_rtcm.h"
#include "espnow_rtcm_codec.h"
#include "ug_ethernet.h"
}
#if UG_LOCAL_GNSS
#include "ug_gnss_service.hpp"
#endif
namespace
{
void NetworkEvent(void*, esp_event_base_t base, std::int32_t event, void*)
{
  if (base == ETH_EVENT && event == ETHERNET_EVENT_DISCONNECTED)
    ug::embedded::SetNetworkLink(ug::embedded::NetworkLink::kEthernet, false);
  if (base == IP_EVENT && event == IP_EVENT_ETH_LOST_IP)
    ug::embedded::SetNetworkLink(ug::embedded::NetworkLink::kEthernet, false);
  if (base == IP_EVENT && event == IP_EVENT_ETH_GOT_IP)
    ug::embedded::SetNetworkLink(ug::embedded::NetworkLink::kEthernet, true);
}
std::shared_ptr<const ug::embedded::Settings> radio_boot;
bool RadioCurrent()
{
  const auto config = ug::embedded::Configuration();
  return radio_boot && config->radio_enabled && config->radio_peer == radio_boot->radio_peer &&
         config->radio_key == radio_boot->radio_key &&
         config->radio_channel == radio_boot->radio_channel;
}
bool RadioBatch(const ug::embedded::Gateway::Frame* frames, std::size_t count, void*)
{
  if (!RadioCurrent() || count > ESPNOW_RTCM_QUEUE_DEPTH)
    return false;
  std::array<espnow_rtcm_batch_frame_t, ESPNOW_RTCM_QUEUE_DEPTH> batch{};
  for (std::size_t i = 0; i < count; ++i)
  {
    if (!ug::embedded::CorrectionSourceCurrent(frames[i].source, frames[i].incarnation))
      return false;
    batch[i] = {frames[i].bytes.data(),
                frames[i].size,
                static_cast<uint32_t>(frames[i].receipt_ns / 1000000)};
  }
  if (count == 1)
    return espnow_rtcm_send_frame_at(batch[0].bytes, batch[0].size, batch[0].receipt_ms) == ESP_OK;
  return espnow_rtcm_send_batch_at(batch.data(), count) == ESP_OK;
}
bool RadioDestination(const ug::embedded::Gateway::Frame& frame, void*)
{
  const auto config = ug::embedded::Configuration();
  return RadioCurrent() && ug::embedded::CorrectionSourceCurrent(frame.source, frame.incarnation) &&
         ug::embedded::FilterRadioFrame(frame,
                                        config->radio_filter_enabled,
                                        config->radio_msm_enabled,
                                        config->radio_msm_interval_s,
                                        config->radio_rtcm_messages,
                                        config->revision,
                                        RadioBatch,
                                        nullptr);
}
bool radio_initialized;
void RadioControl(void*)
{
#if CONFIG_IDF_TARGET_ESP32S3
  ESP_LOGI("UG_CPU",
           "role=radio_control profile=%d configured_core=%d observed_core=%d",
           UG_S3_CPU_PROFILE,
           ug_s3_worker_core(UG_S3_WORKER_RADIO),
           xPortGetCoreID());
#endif
  ug::embedded::WorkerHealth health(ug::embedded::ServiceId::kRadioControl, 5000000000LL, true);
  bool active = true;
  for (;;)
  {
    const bool desired = radio_initialized && RadioCurrent();
    if (desired != active)
    {
      ug::embedded::SetCorrectionDestination(0, desired ? RadioDestination : nullptr, nullptr);
      if (!desired)
        espnow_rtcm_stop_until_reboot();
      active = desired;
    }
    health.Progress();
    vTaskDelay(ug::embedded::FiniteWaitTicks(20, configTICK_RATE_HZ));
  }
}
std::int32_t StartNetworkCore(void*)
{
  const auto result = esp_netif_init();
  return result == ESP_OK ? esp_event_loop_create_default() : result;
}
std::int32_t StartEthernet(void* context)
{
  auto result =
      esp_event_handler_register(ETH_EVENT, ETHERNET_EVENT_DISCONNECTED, NetworkEvent, nullptr);
  if (result == ESP_OK)
    result = esp_event_handler_register(IP_EVENT, IP_EVENT_ETH_LOST_IP, NetworkEvent, nullptr);
  if (result == ESP_OK)
    result = esp_event_handler_register(IP_EVENT, IP_EVENT_ETH_GOT_IP, NetworkEvent, nullptr);
  return result == ESP_OK ? ug_ethernet_start_w5500(static_cast<ug_ethernet_pins_t*>(context))
                          : result;
}
std::int32_t StartRadio(void*)
{
  using namespace ug::embedded;
  const auto config = Configuration();
  auto result = espnow_rtcm_configure_secure(
      config->radio_peer.c_str(), config->radio_key.c_str(), config->radio_channel);
  if (result == ESP_OK)
    result = espnow_rtcm_start();
  if (result != ESP_OK)
    return result;
  radio_boot = config;
  radio_initialized = true;
  return SetCorrectionDestination(0, RadioDestination, nullptr) ? ESP_OK : ESP_FAIL;
}
std::int32_t StartRadioControl(void*)
{
  using namespace ug::embedded;
  ExpectWorker(ServiceId::kRadioControl, 5000000000LL);
#if CONFIG_IDF_TARGET_ESP32S3 && UG_S3_CPU_PROFILE > 0
  return xTaskCreatePinnedToCore(RadioControl,
                                 "ug_radio_control",
                                 3072,
                                 nullptr,
                                 3,
                                 nullptr,
                                 ug_s3_worker_core(UG_S3_WORKER_RADIO)) == pdPASS
             ? ESP_OK
             : ESP_ERR_NO_MEM;
#else
  return xTaskCreate(RadioControl, "ug_radio_control", 3072, nullptr, 3, nullptr) == pdPASS
             ? ESP_OK
             : ESP_ERR_NO_MEM;
#endif
}
}  // namespace
extern "C" void app_main()
{
  ESP_LOGI("UG",
           "Firmware UG=%s source=%s hardware=%s transport=%s sdk=%s modified=%d",
           UG_FIRMWARE_VERSION,
           UG_SOURCE_SHA,
           UG_HARDWARE_VARIANT,
           UG_WEB_TRANSPORT,
           esp_get_idf_version(),
           UG_SOURCE_MODIFIED);
#if CONFIG_IDF_TARGET_ESP32S3
  if (!ug::embedded::InitializeWebSessionRandom())
    ESP_LOGE("UG", "Web session RNG unavailable; password login fails closed");
#endif
  ug::embedded::InitializeMemoryDiagnostics();
  using namespace ug::embedded;
  const auto nvs = nvs_flash_init();
  if (nvs != ESP_OK)
    ESP_LOGE("UG", "NVS initialization failed; originals preserved, no automatic erase");
#if CONFIG_IDF_TARGET_ESP32S3
  Capabilities capabilities{UG_LOCAL_GNSS, true, false, 5, "waveshare-s3-eth", UG_PROFILE_NAME};
  capabilities.gnss_pin_mask = GnssPinsForBoard(capabilities.board);
  ug_ethernet_pins_t ethernet_pins{11, 12, 13, 14, 10, 9};
#else
  // Experimental wiring, compile-qualified only; GPIO18/19 USB remains reserved.
  Capabilities capabilities{false, false, false, 1, "supermini-c3", UG_PROFILE_NAME};
  ug_ethernet_pins_t ethernet_pins{4, 5, 6, 7, 10, 3};
#endif
  std::string error;
  // Publishes a validated defaults snapshot even when storage is unavailable.
  // Every subsequent service can therefore inspect configuration safely; writes
  // and receiver mutation remain locked by the existing persistence policy.
  const bool configured = StartConfiguration(capabilities, error);
  ObserveService(ServiceId::kConfiguration,
                 configured ? ServiceState::kRunning : ServiceState::kFailed,
                 configured ? ESP_OK : (nvs == ESP_OK ? ESP_FAIL : nvs));
  if (!configured)
    ESP_LOGE("UG", "Configuration locked: %s", error.c_str());
#if CONFIG_IDF_TARGET_ESP32S3 && !CONFIG_UG_WEB_HTTP
  // Startup entropy must be consumed before any Wi-Fi/ADC owner runs. Identity
  // provisioning never modifies configuration/auth namespaces or their banks.
  if (WebUsesHttps())
    PrepareWebIdentityAtBoot();
#endif
  // Independent local USB recovery is started before Ethernet/GNSS setup.
  const auto console = StartLocalCommissioning(RestartNetworkServices);
  ObserveService(ServiceId::kConsole,
                 console == ESP_OK ? ServiceState::kRunning : ServiceState::kFailed,
                 console);
  constexpr auto network = ServiceBit(ServiceId::kNetworkCore);
  constexpr auto routing = ServiceBit(ServiceId::kRouting);
  const bool radio_enabled = Configuration()->radio_enabled;
  const BootStep steps[] = {
      {ServiceId::kNetworkCore, 0, StartNetworkCore},
      {ServiceId::kRouting, 0, [](void*) -> std::int32_t { return StartGatewayService(); }},
      {ServiceId::kNtripSetup,
       network | routing,
       [](void*) -> std::int32_t { return StartNetworkServices(); }},
      {ServiceId::kEthernet, network, StartEthernet, &ethernet_pins},
      {ServiceId::kWifi, network, [](void*) -> std::int32_t { return StartWifiAndClock(); }},
      {ServiceId::kRadio, network | routing, StartRadio, nullptr, radio_enabled},
      {ServiceId::kRadioControl,
       ServiceBit(ServiceId::kRadio),
       StartRadioControl,
       nullptr,
       radio_enabled},
#if UG_LOCAL_GNSS
      {ServiceId::kGnss, 0, [](void*) -> std::int32_t { return StartGnssService(); }},
#endif
      {WebUsesHttps() ? ServiceId::kHttps : ServiceId::kHttp, network, [](void*) -> std::int32_t {
         return StartWebService();
       }}};
  const auto boot = RunBoot(steps, sizeof(steps) / sizeof(steps[0]), ObserveBoot);
  if (!boot.plan_valid)
    ObserveBoot(ServiceId::kNetworkCore, ServiceState::kFailed, ESP_ERR_INVALID_ARG, nullptr);
  ESP_LOGI("UG",
           "Boot complete; main stack minimum free: %u bytes",
           static_cast<unsigned>(uxTaskGetStackHighWaterMark(nullptr)));
  // Driver/setup success is not proof of a network link or physical correction
  // delivery. Per-worker progress and actual flow are reported separately.
}
