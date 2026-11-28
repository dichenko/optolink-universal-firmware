#include "optolink_portal.h"
#include "esphome/core/application.h"
#include <algorithm>
#include <cctype>

namespace esphome::optolink_portal {

void Portal::handleRequest(AsyncWebServerRequest *request) {
  char path[AsyncWebServerRequest::URL_BUF_SIZE];
  if (request->url_to(path) == "/wifisave") {
    if (request->method() != HTTP_POST) {
      request->send(400, "text/plain", "Use POST");
      return;
    }
    httpd_req_t *raw = *request;
    if (httpd_req_get_url_query_len(raw) || !request->hasArg("psk")) {
      request->send(400);
      return;
    }
    const auto ssid = request->arg("ssid");
    const auto psk = request->arg("psk");
    const bool valid_key = psk.empty() || (psk.size() >= 8 && psk.size() <= 63) ||
                           (psk.size() == 64 && std::all_of(psk.begin(), psk.end(),
                               [](unsigned char c) { return std::isxdigit(c); }));
    if (ssid.empty() || ssid.size() > 32 || !valid_key) {
      request->send(400);
      return;
    }
    captive_portal::global_captive_portal->handle_wifisave(request);
    // Режим выбирается при старте: после сохранения сети перезагружаемся, чтобы USB-UART мост
    // уступил оптический порт протокольному движку. Задержка даёт отправить ответ и записать настройки.
    this->set_timeout("reboot_after_wifisave", 2500, []() { App.safe_reboot(); });
    return;
  }
  auto *response = request->beginResponse(200, "text/html; charset=utf-8", page_, size_);
  response->addHeader("Content-Encoding", "gzip");
  response->addHeader("Cache-Control", "no-store");
  request->send(response);
}

}  // namespace esphome::optolink_portal
