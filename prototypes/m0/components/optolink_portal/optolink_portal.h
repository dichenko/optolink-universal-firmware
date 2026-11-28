#pragma once

#include "esphome/components/captive_portal/captive_portal.h"

namespace esphome::optolink_portal {

class Portal final : public Component, public AsyncWebHandler {
 public:
  Portal(const uint8_t *page, size_t size) : page_(page), size_(size) {}
  // Register before Wi-Fi starts the stock catch-all handler.
  float get_setup_priority() const override { return setup_priority::WIFI + 2.0f; }
  void setup() override { web_server_base::global_web_server_base->add_handler(this); }
  bool canHandle(AsyncWebServerRequest *request) const override {
    if (!captive_portal::global_captive_portal->is_active())
      return false;
    char path[AsyncWebServerRequest::URL_BUF_SIZE];
    const auto url = request->url_to(path);
    return (request->method() == HTTP_GET && url != "/config.json") ||
           (request->method() == HTTP_POST && url == "/wifisave");
  }
  void handleRequest(AsyncWebServerRequest *request) override;

 protected:
  const uint8_t *page_;
  size_t size_;
};

}  // namespace esphome::optolink_portal
