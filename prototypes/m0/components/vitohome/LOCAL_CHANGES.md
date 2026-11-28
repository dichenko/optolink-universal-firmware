# Локальные изменения относительно upstream (GPLv3)

Upstream: https://github.com/SoulSolistice/esphome_vitohome, коммит 8ac2dafc44e05fba4300acaffa168103d087f016.

1. `vitohome.cpp`: `VitoHomeComponent::setup()` сразу возвращается, пока Wi-Fi не настроен (`optolink_mode::wifi_configured()`), чтобы оптическим портом владел только мост USB-UART. Подключён заголовок `esphome/components/optolink_mode/mode.h`.
