from contextlib import redirect_stderr, redirect_stdout
from dataclasses import dataclass
from hashlib import sha256
from io import StringIO
from itertools import count
import json
from queue import Empty, Queue
import re
from threading import Thread
import tkinter as tk
from tkinter import ttk
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from esptool.cmds import attach_flash, connect_esp, detect_flash_size, reset_chip, run_stub, write_flash
from serial import SerialException
from serial.tools.list_ports import comports


REPOSITORY = "dichenko/optolink-universal-firmware"
FIRMWARE_ASSET = "OptoLink-M0-ESP32-C3.factory.bin"
FIRMWARE_TAG = re.compile(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)-m0")
FLASH_CAPACITY = 4 * 1024 * 1024
REQUEST_TIMEOUT = 15
ESPRESSIF_USB_SERIAL_JTAG = (0x303A, 0x1001)


@dataclass(frozen=True)
class Controller:
    port: str
    serial_number: str | None
    location: str | None


class FlashError(Exception):
    pass


def latest_firmware_release() -> dict:
    releases = []
    for page in count(1):
        request = Request(
            f"https://api.github.com/repos/{REPOSITORY}/releases?per_page=100&page={page}",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "OptoLink-M0-Flasher"},
        )
        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise FlashError("GitHub вернул некорректный список выпусков.")
        for release in batch:
            version = FIRMWARE_TAG.fullmatch(release["tag_name"])
            if version and not release["draft"]:
                releases.append((tuple(map(int, version.groups())), release))
        if len(batch) < 100:
            break
    if not releases:
        raise FlashError("На GitHub пока нет опубликованных прошивок OptoLink M0.")
    return max(releases, key=lambda item: item[0])[1]


def download_latest_firmware(results: Queue) -> tuple[str, bytes]:
    try:
        release = latest_firmware_release()
        tag = release["tag_name"]
        asset = next((item for item in release["assets"] if item["name"] == FIRMWARE_ASSET), None)
        if not asset or asset["state"] != "uploaded":
            raise FlashError(f"Образ прошивки {tag} ещё не опубликован на GitHub.")

        size = asset["size"]
        checksum = re.fullmatch(r"sha256:([0-9a-f]{64})", asset.get("digest") or "")
        if not isinstance(size, int) or not 0 < size <= FLASH_CAPACITY or not checksum:
            raise FlashError(f"GitHub не подтвердил размер или SHA-256 прошивки {tag}.")

        results.put(("progress", f"Скачиваю прошивку {tag}…"))
        url = f"https://github.com/{REPOSITORY}/releases/download/{tag}/{FIRMWARE_ASSET}"
        with urlopen(url, timeout=REQUEST_TIMEOUT) as response:
            image = response.read(size + 1)
    except HTTPError as error:
        if error.code == 429 or error.headers.get("X-RateLimit-Remaining") == "0":
            raise FlashError("GitHub ограничил число запросов. Повторите позже.") from error
        raise FlashError("GitHub не отдал прошивку. Повторите попытку позже.") from error
    except OSError as error:
        raise FlashError("Нет связи с GitHub. Проверьте интернет и повторите.") from error
    except (ValueError, KeyError, TypeError) as error:
        raise FlashError("GitHub вернул некорректные данные о выпуске.") from error

    if len(image) != size or sha256(image).hexdigest() != checksum[1]:
        raise FlashError(f"Проверка SHA-256 для {tag} не прошла. Скачайте прошивку повторно.")
    return tag, image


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
        results.put(("progress", "Проверяю последнюю версию на GitHub…"))
        tag, image = download_latest_firmware(results)
        if connected_controllers() != (controller,):
            raise FlashError("Контроллер изменился. Подключите одну плату и повторите.")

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
                    results.put(("progress", f"Записываю и проверяю {tag}…"))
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
        results.put(("done", f"Прошивка завершена · {tag}"))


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
        ttk.Label(panel, text="Последняя версия с GitHub. Нужен интернет.").grid(sticky="w")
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
