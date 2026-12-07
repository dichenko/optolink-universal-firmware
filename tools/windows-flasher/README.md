# OptoLink M0 Flasher

Откройте [OptoLink-M0-Flasher.exe](https://github.com/dichenko/optolink-universal-firmware/releases/download/flasher-v1.0.0/OptoLink-M0-Flasher.exe) на Windows x64 с доступом к интернету. Подключите одну ESP32-C3 Super Mini по USB-C, дождитесь сообщения «Контроллер обнаружен» и нажмите «Прошить». Программа скачает прошивку автоматически. Сообщение «Прошивка завершена» с номером версии появится после проверки записи и сброса платы.

Флешер устанавливает актуальную прошивку OptoLink M0 на ESP32-C3 с 4 МБ flash и USB Serial/JTAG (303A:1001). Сверьте распиновку адаптера с [описанием текущего выпуска](../../README.md#распиновка-оптической-головки). Запись с адреса 0x0 заменяет ранее установленную прошивку. Сеть настройки называется `optolink-m0-aabbcc`, где `aabbcc` — последние шесть символов MAC-адреса платы. Пароль — `12345678`.

Проверено на Windows 11 и подключённой Super Mini на COM5. Готовый EXE обнаружил плату, записал образ и показал сообщение о завершении. После сброса проверка UART с блоком 1024 байта прошла побайтно.

## Сборка

Создайте окружение `.venv` с Python 3.13 и выполните из корня проекта в PowerShell.

```powershell
uv pip install --python .venv/Scripts/python.exe -r tools/windows-flasher/requirements.txt
./tools/windows-flasher/build.ps1
```

## Публикация прошивки

Соберите [M0](../../prototypes/m0/README.md). Home Assistant назначает отдельный ключ API каждой плате при первом подключении. Сборка с оптической головкой использует выводы из `ha-usb.yaml` и `usb_internal_loopback: "false"`.

Прикрепите к выпуску с тегом `vX.Y.Z-m0` файлы `firmware.factory.bin` и `firmware.ota.bin` под именами `OptoLink-M0-ESP32-C3.factory.bin` и `OptoLink-M0-ESP32-C3.ota.bin`. Добавьте контрольные суммы SHA-256 и соответствующие исходники. Флешер при каждом нажатии выбирает наибольшую версию M0 из опубликованных выпусков, включая предрелизы. Перед записью он сверяет размер и SHA-256 заводского образа по данным GitHub. [Справка GitHub о файлах выпусков](https://docs.github.com/en/rest/releases/assets)

Запись и проверку выполняет esptool 5.6.0 (GPL-2.0-or-later). Обнаружение порта использует pySerial 3.5, окно — Tkinter, упаковку — PyInstaller 6.22.3. [Документация Espressif](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/esptool/scripting.html), [лицензия esptool](https://github.com/espressif/esptool/blob/v5.6.0/LICENSE)
