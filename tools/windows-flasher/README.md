# OptoLink M0 Flasher

Откройте `dist/OptoLink-M0-Flasher.exe` на Windows x64. Подключите одну ESP32-C3 Super Mini по USB-C, дождитесь сообщения «Контроллер обнаружен» и нажмите «Прошить». Сообщение «Прошивка завершена» появляется после проверки записанных данных и сброса платы. Python и отдельный файл прошивки на компьютере пользователя не требуются.

Программа содержит один стендовый образ OptoLink M0 с внутренней петлёй UART и тестовыми данными доступа. Он предназначен для локального стенда. Поддерживается ESP32-C3 с 4 МБ flash и родным USB Serial/JTAG (303A:1001). Запись с адреса 0x0 заменяет ранее установленную прошивку.

Проверено на Windows 11 и подключённой Super Mini на COM5. Готовый EXE обнаружил плату, записал образ и показал сообщение о завершении. После сброса проверка UART с блоком 1024 байта прошла побайтно.

## Сборка

Для сборки из свежего клона подготовьте и скомпилируйте локальный [стенд M0](../../prototypes/m0/README.md). Используйте параметр `-s usb_internal_loopback true` перед `compile` и сохраните выбранный путь `ESPHOME_BUILD_PATH`. Затем из корня проекта в PowerShell:

```powershell
uv pip install --python .venv/Scripts/python.exe -r tools/windows-flasher/requirements.txt
$image = Join-Path $env:ESPHOME_BUILD_PATH 'optolink-m0/build/firmware.factory.bin'
$checksum = (Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash
./tools/windows-flasher/build.ps1 -Firmware $image -ExpectedSha256 $checksum
```

Сборщик фиксирует один образ и его SHA-256 внутри каждого EXE. При запуске программу можно использовать для прошивки только этого образа. Снимки, файлы ключей и исполняемые файлы исключены из истории Git. Для предрелиза GitHub используются отдельные стендовые ключи.

Запись и проверку выполняет esptool 5.6.0 (GPL-2.0-or-later). Обнаружение порта использует pySerial 3.5, окно — Tkinter, упаковку — PyInstaller 6.22.3. [Документация Espressif](https://docs.espressif.com/projects/esptool/en/latest/esp32c3/esptool/scripting.html), [лицензия esptool](https://github.com/espressif/esptool/blob/v5.6.0/LICENSE)
