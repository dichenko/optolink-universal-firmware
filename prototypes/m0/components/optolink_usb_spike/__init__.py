import esphome.codegen as cg
import esphome.config_validation as cv


DEPENDENCIES = ["esp32"]
OptolinkUsbSpike = cg.esphome_ns.namespace("optolink_usb_spike").class_(
    "OptolinkUsbSpike", cg.Component
)


def validate_pin_pair(config):
    tx, rx = config["tx_gpio"], config["rx_gpio"]
    if config["internal_loopback"] and (
        tx != -1 or rx != -1 or config["invert_tx"] or config["invert_rx"]
    ):
        raise cv.Invalid("Internal loopback requires unassigned GPIOs and disabled inversion")
    if tx == rx == -1:
        return config
    # Exclude strapping, flash and native USB pins. GPIO20/21 are the board's UART0 pins.
    usable = {0, 1, 3, 4, 5, 6, 7, 10, 20, 21}
    if tx not in usable or rx not in usable or tx == rx:
        raise cv.Invalid("Supply two distinct, verified ESP32-C3 UART GPIOs")
    return config


CONFIG_SCHEMA = cv.All(
    cv.Schema(
        {
            cv.GenerateID(): cv.declare_id(OptolinkUsbSpike),
            cv.Required("tx_gpio"): cv.int_,
            cv.Required("rx_gpio"): cv.int_,
            cv.Required("invert_tx"): cv.boolean,
            cv.Required("invert_rx"): cv.boolean,
            cv.Optional("internal_loopback", default=False): cv.boolean,
        }
    ).extend(cv.COMPONENT_SCHEMA),
    validate_pin_pair,
)


async def to_code(config):
    bridge = cg.new_Pvariable(
        config["id"],
        config["tx_gpio"],
        config["rx_gpio"],
        config["invert_tx"],
        config["invert_rx"],
        config["internal_loopback"],
    )
    await cg.register_component(bridge, config)
