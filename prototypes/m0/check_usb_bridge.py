import argparse
from contextlib import nullcontext
from time import perf_counter

import serial


def open_port(name: str, baudrate: int, parity: str, stopbits: float) -> serial.Serial:
    port = serial.Serial(
        baudrate=baudrate, parity=parity, stopbits=stopbits, timeout=3, write_timeout=3
    )
    port.port = name
    port.dtr = False
    port.rts = False
    port.open()
    return port


def check_transfer(sender: serial.Serial, receiver: serial.Serial, payload: bytes) -> None:
    start = perf_counter()
    sender.write(payload)
    received = receiver.read(len(payload))
    if received != payload:
        mismatch = next(
            (i for i, (expected, actual) in enumerate(zip(payload, received)) if expected != actual),
            min(len(payload), len(received)),
        )
        raise RuntimeError(
            f"{sender.port} -> {receiver.port}: expected {len(payload)} bytes, "
            f"received {len(received)}, matching prefix {mismatch} bytes"
        )
    elapsed_ms = (perf_counter() - start) * 1000
    print(f"{sender.port} -> {receiver.port}: {len(payload)} bytes, {elapsed_ms:.1f} ms")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check the bridge using an external fixture or internal loopback.")
    parser.add_argument("cdc", help="native Espressif USB Serial/JTAG serial port")
    parser.add_argument("uart", nargs="?", help="external UART fixture port; omit for the internal-loopback build")
    parser.add_argument("--cdc-baud", type=int, default=4800)
    parser.add_argument("--burst-bytes", type=int, default=0, help="also send a burst in one CDC write")
    args = parser.parse_args()
    if args.uart and args.cdc.casefold() == args.uart.casefold():
        parser.error("CDC and UART ports must be different")
    if args.burst_bytes < 0:
        parser.error("--burst-bytes must be non-negative")

    with open_port(args.cdc, args.cdc_baud, serial.PARITY_EVEN, serial.STOPBITS_TWO) as cdc:
        cdc.reset_input_buffer()
        fixture = (
            open_port(args.uart, 4800, serial.PARITY_EVEN, serial.STOPBITS_TWO)
            if args.uart
            else nullcontext(cdc)
        )
        with fixture as uart:
            if args.uart:
                uart.reset_input_buffer()
            all_bytes = bytes(range(256))
            for payload in (b"\x00", b"\xff\x05\x06", all_bytes[:63], all_bytes[:64], all_bytes[:65], all_bytes):
                check_transfer(cdc, uart, payload)
                if args.uart:
                    check_transfer(uart, cdc, payload)
            if args.burst_bytes:
                burst = (all_bytes * ((args.burst_bytes + 255) // 256))[: args.burst_bytes]
                uart.timeout = max(3, 1 + len(burst) * 12 / 4800)
                check_transfer(cdc, uart, burst)
            for port in ((cdc, uart) if args.uart else (cdc,)):
                port.timeout = 0.2
                extra = port.read(1)
                if extra:
                    raise RuntimeError(f"{port.port}: unexpected trailing byte {extra.hex()}")


if __name__ == "__main__":
    main()
