from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import ttk

from esptool.cmds import attach_flash, connect_esp, detect_flash_size, reset_chip, run_stub, write_flash
from serial import SerialException
from serial.tools.list_ports import comports


FIRMWARE = Path(__file__).with_name("firmware.factory.bin")
FIRMWARE_CHECKSUM = FIRMWARE.with_suffix(".sha256")
ESPRESSIF_USB_SERIAL_JTAG = (0x303A, 0x1001)


@dataclass(frozen=True)
class Controller:
    port: str
    serial_number: str | None
    location: str | None


class FlashError(Exception):
    pass


def connected_controllers() -> tuple[Controller, ...]:
    return tuple(
        Controller(port.device, port.serial_number, port.location)
        for port in comports()
        if (port.vid, port.pid) == ESPRESSIF_USB_SERIAL_JTAG
    )


def flash_controller(controller: Controller, results: Queue) -> None:
    try:
        if connected_controllers() != (controller,):
            raise FlashError("Подключите один контроллер и повторите.")
        try:
            image = FIRMWARE.read_bytes()
            expected_hash = FIRMWARE_CHECKSUM.read_text(encoding="ascii").strip()
        except OSError as error:
            raise FlashError("Встроенный образ недоступен.") from error
        if sha256(image).hexdigest() != expected_hash:
            raise FlashError("Встроенный образ повреждён.")

        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            with connect_esp(port=controller.port) as chip:
                device = chip
                try:
                    if chip.CHIP_NAME != "ESP32-C3":
                        raise FlashError("Подключите ESP32-C3 Super Mini.")
                    if chip.secure_download_mode or chip.get_secure_boot_enabled() or chip.get_flash_encryption_enabled():
                        raise FlashError("На плате включена защита загрузки или flash.")
                    device = run_stub(chip)
                    attach_flash(device)
                    if detect_flash_size(device) != "4MB":
                        raise FlashError("Требуется плата с 4 МБ flash.")
                    results.put(("progress", "Записываю и проверяю прошивку…"))
                    # esptool checks the flashed data before returning.
                    write_flash(device, [(0, image)], no_progress=True)
                finally:
                    reset_chip(device)
    except FlashError as error:
        results.put(("error", str(error)))
    except SerialException:
        results.put(("error", "Порт занят или отключён. Проверьте USB."))
    except Exception:
        results.put(("error", "Не удалось прошить. Проверьте USB и повторите."))
    else:
        results.put(("done", "Прошивка завершена"))


class FlasherApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.controllers: tuple[Controller, ...] | None = None
        self.results: Queue = Queue()
        self.flashing = False

        root.title("OptoLink M0 — Прошивка")
        root.resizable(False, False)
        root.protocol("WM_DELETE_WINDOW", self.close)
        panel = ttk.Frame(root, padding=(24, 22))
        panel.grid()
        ttk.Label(panel, text="OptoLink M0 · ESP32-C3 Super Mini").grid(sticky="w")
        self.status = tk.StringVar()
        ttk.Label(
            panel, textvariable=self.status, font=("Segoe UI", 12), wraplength=390, width=42
        ).grid(sticky="w", pady=(14, 10))
        ttk.Label(panel, text="Запись заменит текущую прошивку.").grid(sticky="w")
        self.button = ttk.Button(panel, text="Прошить", command=self.start, width=18)
        self.button.grid(sticky="w", pady=(14, 0))
        self.progress = ttk.Progressbar(panel, mode="indeterminate", length=155)
        self.progress.grid(sticky="w", pady=(8, 0))
        self.progress.grid_remove()
        self.refresh()
        self.read_results()

    def refresh(self) -> None:
        if not self.flashing:
            try:
                controllers = connected_controllers()
            except OSError:
                self.controllers = None
                self.status.set("Не удалось проверить USB-порты.")
                self.button.state(["disabled"])
            else:
                if controllers != self.controllers:
                    self.controllers = controllers
                    self.button.state(["disabled"])
                    if len(controllers) == 1:
                        self.status.set(f"Контроллер обнаружен · {controllers[0].port}")
                        self.button.state(["!disabled"])
                        self.button.focus_set()
                    elif controllers:
                        self.status.set("Оставьте подключённым один контроллер.")
                    else:
                        self.status.set("Подключите контроллер по USB.")
        self.root.after(450, self.refresh)

    def start(self) -> None:
        if self.flashing or not self.controllers or len(self.controllers) != 1:
            return
        self.flashing = True
        self.button.state(["disabled"])
        self.status.set("Проверяю контроллер…")
        self.progress.grid()
        self.progress.start(15)
        Thread(target=flash_controller, args=(self.controllers[0], self.results)).start()

    def read_results(self) -> None:
        try:
            while True:
                kind, message = self.results.get_nowait()
                self.status.set(message)
                if kind != "progress":
                    self.flashing = False
                    self.progress.stop()
                    self.progress.grid_remove()
                    if kind == "error":
                        self.button.state(["!disabled"])
        except Empty:
            pass
        self.root.after(100, self.read_results)

    def close(self) -> None:
        if not self.flashing:
            self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    FlasherApp(window)
    window.mainloop()
