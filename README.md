# OptoLink Universal

Прошивка для адаптера OptoLink на ESP32‑C3 Super Mini (4 МБ flash). Предрелиз M0 добавляет USB‑мост и чтение параметров Vitodens с Vitotronic 200 (P300) по Wi‑Fi. Холодный старт с подключённой оптической головкой ещё не проверен на котле.

## Скачать

- [Флешер для Windows](https://github.com/dichenko/optolink-universal-firmware/releases/download/flasher-v1.0.0/OptoLink-M0-Flasher.exe)
- Прошивка v0.1.4-m0
  - [ota.bin](https://github.com/dichenko/optolink-universal-firmware/releases/download/v0.1.4-m0/OptoLink-M0-ESP32-C3.ota.bin) — для обновления через веб-интерфейс адаптера.
  - [factory.bin](https://github.com/dichenko/optolink-universal-firmware/releases/download/v0.1.4-m0/OptoLink-M0-ESP32-C3.factory.bin) — полный образ для ручной записи через esptool с адреса `0x0`. Флешер скачивает его сам.
  - [SHA256SUMS](https://github.com/dichenko/optolink-universal-firmware/releases/download/v0.1.4-m0/SHA256SUMS.txt) — контрольные суммы.

## Прошить

**Windows.** Запустите флешер, подключите плату, нажмите «Прошить». Он сам скачает последнюю прошивку.

**Без Windows.** Подключитесь к Wi‑Fi `optolink-m0-aabbcc` (пароль `12345678`), откройте [192.168.4.1](http://192.168.4.1/), в блоке «Сервисное обновление прошивки» выберите `ota.bin` и нажмите «Загрузить обновление». При переходе с v0.1.3 или более ранней версии используйте флешер или `factory.bin`, чтобы также обновить загрузчик.

## Подключить к Wi‑Fi

1. Подключитесь к сети `optolink-m0-aabbcc` (последние 6 символов у каждой платы свои), пароль `12345678`.
2. Откройте [192.168.4.1](http://192.168.4.1/), выберите домашнюю сеть 2,4 ГГц, введите пароль и нажмите «Подключить адаптер».
3. Верните телефон в домашнюю сеть.

Если телефон пишет, что в сети нет интернета, выберите «Оставаться в этой сети».

## Сменить сеть Wi‑Fi

Когда прежняя домашняя сеть недоступна, адаптер снова открывает точку `optolink-m0-aabbcc`. Подключитесь к ней и выберите новую сеть.

Прошивка распространяется по GPLv3 и включает код VitoHome. [Исходники этой версии](https://github.com/dichenko/optolink-universal-firmware/releases/download/v0.1.4-m0/OptoLink-M0-v0.1.4-source.zip) · [VitoHome](https://github.com/SoulSolistice/esphome_vitohome/tree/8ac2dafc44e05fba4300acaffa168103d087f016) · [Лицензии компонентов](https://github.com/SoulSolistice/esphome_vitohome/blob/8ac2dafc44e05fba4300acaffa168103d087f016/components/vitohome/optolink/THIRD_PARTY.md)
