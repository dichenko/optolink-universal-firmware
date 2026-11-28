import gzip
from pathlib import Path

import esphome.codegen as cg
import esphome.config_validation as cv
from esphome.const import CONF_ID

DEPENDENCIES = ["captive_portal"]
portal_ns = cg.esphome_ns.namespace("optolink_portal")
Portal = portal_ns.class_("Portal", cg.Component)
CONFIG_SCHEMA = cv.Schema({
    cv.GenerateID(): cv.declare_id(Portal),
    cv.GenerateID("page_id"): cv.declare_id(cg.uint8),
}).extend(cv.COMPONENT_SCHEMA)


async def to_code(config):
    page = gzip.compress(Path(__file__).with_name("index.html").read_bytes(), mtime=0)
    data = cg.progmem_array(config["page_id"], list(page))
    portal = cg.new_Pvariable(config[CONF_ID], data, len(page))
    await cg.register_component(portal, config)
