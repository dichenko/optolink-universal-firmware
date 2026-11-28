#include "optolink_usb_spike.h"

#include "esphome/components/optolink_mode/mode.h"
#include "driver/uart.h"
#include "driver/usb_serial_jtag.h"
#include "esphome/core/log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

namespace esphome::optolink_usb_spike {
namespace {
constexpr char TAG[] = "optolink_usb_spike";
constexpr uart_port_t OPTICAL_UART = UART_NUM_1;
constexpr int DRIVER_BUFFER_SIZE = 256;
constexpr int USB_RX_BUFFER_SIZE = 2048;

struct PendingBytes {
  char data[64]{};
  int remaining{0};
  int offset{0};

  void advance(int written) {
    if (written > 0) {
      offset += written;
      remaining -= written;
    }
  }
};
}  // namespace

void OptolinkUsbSpike::setup() {
  if (optolink_mode::wifi_configured()) {
    ESP_LOGI(TAG, "Wi-Fi configured: USB-UART bridge disabled");
    return;
  }
  if (tx_ < 0 && !internal_loopback_)
    return;

  uart_config_t uart{};
  uart.baud_rate = 4800;
  uart.data_bits = UART_DATA_8_BITS;
  uart.parity = UART_PARITY_EVEN;
  uart.stop_bits = UART_STOP_BITS_2;
  uart.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
  uart.source_clk = UART_SCLK_DEFAULT;
  const uint32_t inversion =
      (invert_tx_ ? UART_SIGNAL_TXD_INV : 0U) | (invert_rx_ ? UART_SIGNAL_RXD_INV : 0U);

  usb_serial_jtag_driver_config_t usb{
      .tx_buffer_size = DRIVER_BUFFER_SIZE,
      .rx_buffer_size = USB_RX_BUFFER_SIZE,
  };
  if (uart_param_config(OPTICAL_UART, &uart) != ESP_OK ||
      uart_set_line_inverse(OPTICAL_UART, inversion) != ESP_OK ||
      (!internal_loopback_ &&
       uart_set_pin(OPTICAL_UART, tx_, rx_, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE) != ESP_OK) ||
      uart_driver_install(OPTICAL_UART, DRIVER_BUFFER_SIZE, 0, 0, nullptr, 0) != ESP_OK) {
    ESP_LOGE(TAG, "Could not initialize the optical UART");
    mark_failed();
    return;
  }
  // Forward isolated bytes and continuous input without waiting for a batch.
  if (uart_set_rx_full_threshold(OPTICAL_UART, 1) != ESP_OK ||
      uart_set_rx_timeout(OPTICAL_UART, 2) != ESP_OK ||
      (internal_loopback_ && uart_set_loop_back(OPTICAL_UART, true) != ESP_OK)) {
    uart_driver_delete(OPTICAL_UART);
    ESP_LOGE(TAG, "Could not configure optical UART receive mode");
    mark_failed();
    return;
  }
  if (usb_serial_jtag_driver_install(&usb) != ESP_OK) {
    uart_driver_delete(OPTICAL_UART);
    ESP_LOGE(TAG, "Could not initialize native USB Serial/JTAG");
    mark_failed();
    return;
  }
  if (xTaskCreate(
          [](void *context) { static_cast<OptolinkUsbSpike *>(context)->forward_bytes_(); },
          "optolink_usb", 3072, this, tskIDLE_PRIORITY + 2, nullptr) != pdPASS) {
    usb_serial_jtag_driver_uninstall();
    uart_driver_delete(OPTICAL_UART);
    ESP_LOGE(TAG, "Could not start the bridge task");
    mark_failed();
  }
}

void OptolinkUsbSpike::forward_bytes_() {
  PendingBytes to_uart;
  PendingBytes to_usb;
  while (true) {
    if (!usb_serial_jtag_is_connected()) {
      to_uart = {};
      to_usb = {};
      uart_flush_input(OPTICAL_UART);
      usb_serial_jtag_read_bytes(to_uart.data, sizeof(to_uart.data), 0);
      vTaskDelay(1);
      continue;
    }

    if (to_uart.remaining == 0) {
      const int count = usb_serial_jtag_read_bytes(to_uart.data, sizeof(to_uart.data), 0);
      to_uart.offset = 0;
      to_uart.remaining = count > 0 ? count : 0;
    }
    if (to_uart.remaining > 0)
      to_uart.advance(uart_tx_chars(OPTICAL_UART, to_uart.data + to_uart.offset, to_uart.remaining));

    if (to_usb.remaining == 0) {
      const int count = uart_read_bytes(OPTICAL_UART, to_usb.data, sizeof(to_usb.data), 0);
      to_usb.offset = 0;
      to_usb.remaining = count > 0 ? count : 0;
    }
    if (to_usb.remaining > 0)
      to_usb.advance(usb_serial_jtag_write_bytes(to_usb.data + to_usb.offset, to_usb.remaining, 0));

    vTaskDelay(1);
  }
}

}  // namespace esphome::optolink_usb_spike
