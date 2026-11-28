#pragma once

#include "esphome/core/component.h"

namespace esphome::optolink_usb_spike {

class OptolinkUsbSpike final : public Component {
 public:
  OptolinkUsbSpike(int tx, int rx, bool invert_tx, bool invert_rx, bool internal_loopback)
      : tx_(tx), rx_(rx), invert_tx_(invert_tx), invert_rx_(invert_rx),
        internal_loopback_(internal_loopback) {}
  void setup() override;
  float get_setup_priority() const override { return setup_priority::AFTER_WIFI; }

 private:
  void forward_bytes_();
  int tx_;
  int rx_;
  bool invert_tx_;
  bool invert_rx_;
  bool internal_loopback_;
};

}  // namespace esphome::optolink_usb_spike
