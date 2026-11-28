#pragma once

#include "esphome/components/wifi/wifi_component.h"

namespace esphome::optolink_mode {

// Вызывается из setup() после того, как ESPHome загрузил настройки Wi-Fi.
inline bool wifi_configured() {
  return wifi::global_wifi_component->has_sta();
}

}  // namespace esphome::optolink_mode
