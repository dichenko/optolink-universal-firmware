# OptoLink Universal

Прошивка для адаптера OptoLink на плате ESP32‑C3 Super Mini. Доступна стендовая версия M0 с настройкой Wi‑Fi и проверкой USB. Подключение к котлу находится в разработке.

## Прошить плату

Понадобятся компьютер с Windows x64, интернет, ESP32‑C3 Super Mini с 4 МБ памяти и USB‑C кабель с передачей данных.

1. Скачайте и запустите **[флешер OptoLink](https://github.com/dichenko/optolink-universal-firmware/releases/download/flasher-v1.0.0/OptoLink-M0-Flasher.exe)**.
2. Подключите плату к компьютеру и дождитесь сообщения «Контроллер обнаружен».
3. Нажмите «Прошить» и дождитесь сообщения «Прошивка завершена».

Флешер автоматически скачает последнюю версию прошивки. Если плата не определяется, попробуйте другой USB‑порт или кабель.

## Скачать бинарники прошивки

Файлы каждой версии лежат на странице [Releases](https://github.com/dichenko/optolink-universal-firmware/releases) в выпусках `vX.Y.Z-m0`. Текущая версия — [v0.1.3-m0](https://github.com/dichenko/optolink-universal-firmware/releases/tag/v0.1.3-m0):

- [OptoLink-M0-ESP32-C3.factory.bin](https://github.com/dichenko/optolink-universal-firmware/releases/download/v0.1.3-m0/OptoLink-M0-ESP32-C3.factory.bin) — полный образ, записывается с адреса `0x0`.
- [OptoLink-M0-ESP32-C3.ota.bin](https://github.com/dichenko/optolink-universal-firmware/releases/download/v0.1.3-m0/OptoLink-M0-ESP32-C3.ota.bin) — только приложение, для обновления без перезаписи остального flash.
- [SHA256SUMS.txt](https://github.com/dichenko/optolink-universal-firmware/releases/download/v0.1.3-m0/SHA256SUMS.txt) — контрольные суммы.

## Подключить к Wi‑Fi

1. На телефоне подключитесь к сети вида **optolink-m0-aabbcc**. Последние шесть символов индивидуальны для каждой платы.
2. Введите пароль **12345678**.
3. Откройте [192.168.4.1](http://192.168.4.1/), выберите домашнюю сеть 2,4 ГГц, введите её пароль и нажмите «Подключить адаптер».
4. Верните телефон в домашнюю сеть.

Если телефон сообщает, что в сети адаптера нет интернета, выберите «Оставаться в этой сети». После успешного подключения к роутеру точка настройки закрывается. При повторной прошивке настройки сети сохраняются.