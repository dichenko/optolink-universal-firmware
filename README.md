# OptoLink Universal

OptoLink Universal is a firmware project for a Viessmann-compatible optical adapter based on the ESP32-C3 Super Mini. The current M0 prototype exercises the native USB Serial/JTAG bridge and a local Wi-Fi setup portal. The firmware and Windows flasher are intended for bench testing.

## Windows flasher

Get `OptoLink-M0-Flasher.exe` from the [M0 prerelease](https://github.com/dichenko/optolink-universal-firmware/releases/tag/v0.1.1-m0). Connect one ESP32-C3 Super Mini with 4 MB flash via a USB-C data cable. Open the executable, wait for the board to appear, and click **Прошить**. The tool verifies the write and resets the board.

The bundled M0 image uses the ESP32-C3 internal UART loopback and leaves the external optical pins unassigned. The bench access point is `OptoLink M0` with password `12345678`. Flashing replaces the existing application on the controller.

- [Development specification](optolink-universal-firmware-spec.md)
- [Work plan and verification status](optolink-universal-firmware-work-plan.md)
- [M0 bench firmware, build instructions, and results](prototypes/m0/README.md)
- [Windows flasher source and build instructions](tools/windows-flasher/README.md)
