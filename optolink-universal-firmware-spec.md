# OptoLink Universal — Firmware Development Specification

**Proposed GitHub repository:** `optolink-universal-firmware`  
**Target hardware:** Tenstar Robot ESP32-C3 Super Mini + existing infrared OptoLink head  
**Deliverable:** One production-ready firmware image supporting USB and Wi-Fi operation  
**Document status:** Development specification; hardware compatibility must be validated before release.

## 1. Project objective

Develop firmware for a universal, locally operated optical adapter for Viessmann heating controllers equipped with a compatible OptoLink interface. The hardware owner already develops and assembles the optical electronics, PCBs and enclosures. The developer is responsible for firmware, provisioning, integrations, tests, documentation and GitHub repository setup.

The end user must be able to configure a factory-flashed adapter using a smartphone or computer without installing a development environment, editing source code or reflashing the ESP32. The same firmware must support all operating modes and protocol choices. No cloud account, Internet connection or subscription shall be required for normal operation.

The product is an independent third-party adapter, not an official Viessmann product. Do not claim compatibility with every Viessmann appliance merely because it has an optical window.

### 1.1 Functional scope

- USB-to-UART transparent bridge (factory default).
- Wi-Fi access point and captive configuration portal.
- Connection to the customer's existing 2.4 GHz Wi-Fi network.
- Persistent runtime selection of USB or Wi-Fi operation.
- Runtime selection of OptoLink protocol: Auto (default), GWG, KW/VS1, P300/VS2.
- Wi-Fi telemetry and supported control through either generic MQTT or Home Assistant native integration (no MQTT broker required for the native option).
- Device identification, diagnostics, configuration recovery and secure firmware updates.
- GitHub repository, reproducible builds, release binaries and user/developer documentation.

## 2. Hardware and technical assumptions

| Item | Requirement |
| --- | --- |
| MCU | ESP32-C3 Super Mini (Tenstar Robot); actual board revision and flash capacity to be confirmed |
| Power | USB-C, from a computer or suitable regulated USB power supply |
| USB data | Native USB Serial/JTAG CDC-ACM interface on ESP32-C3 |
| Optical interface | Existing 3.3 V infrared transmitter and receiver circuit, connected to a hardware UART |
| UART | 4800 baud, 8 data bits, even parity, 2 stop bits (8E2), no hardware flow control, as the normal OptoLink configuration |
| Wi-Fi | 2.4 GHz; WPA2-Personal minimum; document other tested security modes |
| Controls | Dedicated configuration/reset GPIO button if hardware allows; existing reset/boot controls are not interchangeable with an application-level factory reset |
| Indicators | Optional existing board LED or external LED; do not assume GPIO assignments or active polarity |

Obtain the actual schematic, pinout, logic polarity and board revision from the hardware owner. Keep RX/TX, LED and button mappings in a versioned board configuration. Do not guess soldering pins, use native USB pins for optical UART, or assign conflicting strapping pins. Verify idle levels and whether RX/TX inversion is needed. Confirm optical emission is inactive during boot and reset where the hardware permits it.

### 2.1 Mandatory USB feasibility gate

ESP32-C3 has a fixed-function USB Serial/JTAG peripheral, not a fully programmable USB device controller. It provides a virtual serial port, but it does not behave exactly like a CP2102 or FTDI bridge. In particular, host CDC line-coding requests cannot be relied on to reconfigure the physical UART. Configure the optical UART explicitly in firmware, independently of the host serial settings.

Before implementing the complete product, build a small bidirectional USB bridge prototype on the exact board and verify:

- Enumeration and COM-port discovery on Windows 10/11, and serial access on Linux.
- Binary transparency, full byte range, 4800/8E2 electrical UART framing, and reliable transmission/reception with a logic analyzer or test fixture.
- Compatibility with open-source client software (e.g. vcontrold on Linux) and the agreed Viessmann Windows diagnostic client, if available to the owner.
- Behavior of host serial configuration, DTR/RTS, port open/close, USB reconnect and reboot/bootloader transitions.
- No application log output contaminates the binary stream; characterize unavoidable boot ROM messages, if any.
- Timing, buffering and Wi-Fi coexistence under load. Preserve protocol inter-byte timing where necessary; do not wait for full buffers before forwarding.

If a client requires dynamic USB line coding, proprietary VID/PID matching, unsupported control signals or USB behavior that cannot be provided by the ESP32-C3, document the incompatibility. Do not misrepresent the device as a CP2102. Submit a hardware change proposal (e.g. ESP32-S3 with programmable USB CDC, or a separately designed USB-UART bridge with appropriate switching) for owner approval before changing the board. A fixed-setting bridge is acceptable only for clients actually validated with it.

## 3. Operating modes and ownership of the optical UART

| Mode | Optical UART owner | Protocol engine | Network services |
| --- | --- | --- | --- |
| USB-UART (default) | USB bridge | External PC application | Configuration web server when networking is available; no autonomous boiler polling |
| Wi-Fi + MQTT | Internal OptoLink engine | Selected/detected protocol | Configuration portal or LAN UI, MQTT client |
| Wi-Fi + Home Assistant | Internal OptoLink engine | Selected/detected protocol | Configuration portal or LAN UI, native Home Assistant transport |

USB and Wi-Fi are mutually exclusive **data-plane** modes. Wi-Fi configuration can remain available in USB mode, but it must not initiate optical traffic. Never let a PC application and the internal poller exchange boiler commands concurrently. Do not automatically switch modes merely because USB-C is connected to a computer or charger.

When a user changes mode, stop the old owner, reject new transactions, finish or safely abort the in-flight transaction, clear stale buffers, restore the UART configuration, then start the new owner. A controlled reboot is acceptable if needed by the chosen framework; the web UI must explain it. Persist the requested mode only after configuration validation and preserve recovery access on failure.

### 3.1 USB-UART behavior

- Implement a bidirectional, low-latency, binary-safe bridge between native USB CDC and the optical hardware UART.
- Do not interpret or modify protocol frames, echo commands, append newlines, inject probes, send status messages or autonomously poll the controller.
- The PC software owns GWG, KW or P300 negotiation. The protocol preference in the web UI applies only to Wi-Fi operation. If USB mode is active, show it as saved but inactive; explain why.
- Use bounded buffers, backpressure where supported and explicit overrun counters; never silently claim a lossless bridge if bytes are dropped.
- On USB host disconnect, leave the device in USB mode; do not silently start Wi-Fi polling. Ensure stale host bytes cannot be forwarded on a later connection.
- Route logs to a bounded in-memory diagnostic buffer or a separate development channel, not the bridge COM port.

## 4. Factory provisioning and device identity

Every manufactured device must have a stable unique device ID derived from a suitable hardware identifier or assigned serial number, independent of Wi-Fi credentials and reset operations.

Factory provisioning shall generate and store a unique, random setup password (at least 12 characters, WPA2-compatible) and a unique setup SSID, e.g. `OptoLink-A3F219`. Do not derive the password solely from a public MAC address or serial number. Provide a manufacturing script or documented process that outputs a per-device label record:

- Serial number and device ID.
- Setup SSID and password.
- Wi-Fi QR code content/image, using standard Wi-Fi QR encoding.
- Firmware version and optional hardware revision.

Keep manufacturing secrets out of the public repository, CI logs and ordinary release images. The generic firmware binary must not include a shared production password. Preserve factory credentials across customer configuration resets. If factory provisioning is missing, provide a documented service recovery procedure rather than falling back to an unsecured AP.

### 4.1 Factory defaults

| Setting | Default |
| --- | --- |
| Operating mode | USB-UART |
| Protocol preference | Auto |
| Detected protocol | Unknown / not yet detected |
| Customer Wi-Fi credentials | Empty |
| Setup AP | Available on first boot |
| Smart home integration | Not configured; user chooses when enabling Wi-Fi mode |
| Boiler write operations in Wi-Fi mode | Disabled |
| Hostname | `optolink-<device-id>.local` (mDNS, where supported) |
| Cloud/remote services | None |

## 5. Wi-Fi setup and recovery

### 5.1 Initial setup workflow

1. Customer powers the unit through USB-C. USB mode is ready immediately, even when no router is available.
2. The unit starts a password-protected setup access point. Customer connects using the label or QR code.
3. A captive portal directs the customer to the local configuration page. The fallback address is `http://192.168.4.1/`.
4. The customer may keep USB-only operation, choose Wi-Fi mode, scan for networks, select or manually enter an SSID, and enter the Wi-Fi password.
5. The ESP32 attempts connection to the customer network in AP+STA mode while keeping the setup portal reachable. Display progress and the actual failure reason when available.
6. Only after successful association and IP acquisition, commit the new credentials to persistent storage. Do not discard the previous working configuration on a failed attempt.
7. Display or otherwise provide the assigned IP and LAN hostname. Give the user a short transition period, then stop the setup AP and captive DNS if setup is complete.
8. The customer returns to the home Wi-Fi and accesses the configuration page through the local IP or mDNS hostname.

Handle phones that refuse to open captive portals automatically, warn that the setup network has no Internet, or drop the temporary network. Provide manual instructions. Test AP+STA channel changes on the target hardware; temporary disconnection during radio channel switching must not destroy the setup session or stored settings.

### 5.2 Network behavior and recovery

- Use DHCP by default; optional static IP configuration is a future enhancement.
- Keep an authenticated LAN web UI in either operating mode once connected. Do not require the setup AP for routine changes.
- Save credentials only when verified; allow the user to forget or replace the network.
- Reconnect automatically after power loss, router reboot or temporary network loss with bounded retries/backoff. Do not block USB bridging or watchdog servicing.
- If no configured network is reachable for a proposed 120 seconds, allow recovery through the protected AP; retry STA connectivity periodically. Allow the AP to stop after recovery, not run indefinitely when STA is healthy.
- On a factory-new or USB-only device without router credentials, keep setup available for a proposed 10-minute window or until explicitly disabled. Document how to reopen it. The bridge must remain usable without configuration.
- A dedicated button held for approximately 5 seconds should clear customer Wi-Fi credentials and reopen setup; a separately documented, confirmed factory reset restores all customer defaults. Button actions must be implementable on the actual board. If no spare application button exists, agree a physical recovery mechanism with the hardware owner before production.
- Never expose the recovery AP as an Internet router or bridge traffic between AP and STA clients.
- Persist configuration in NVS (or equivalent), with schema versioning, validation, atomic commit/recovery and bounded write frequency. No repeated flash writes for unchanged state.

## 6. Web interface

Provide a responsive local web application suitable for a smartphone screen, with assets embedded in firmware and no external CDN or Internet dependency. English is mandatory; Russian localization is desirable and should be supported through a translation-ready UI architecture.

| Screen | Content and actions |
| --- | --- |
| Overview | Device ID, firmware/hardware revision, operating mode, Wi-Fi status, IP, protocol preference and detected protocol, controller connection, integration status, recent error |
| Operating mode | USB-UART or Wi-Fi; USB default; explicit Save/Apply and warning when changing an active connection |
| Wi-Fi | SSID scan, manual/hidden SSID entry, password, test connection, change/forget network, current signal/IP, reopen setup AP |
| OptoLink | Auto, GWG, KW (VS1), P300 (VS2); detection status, controller ID, profile, retry detection; show inactive settings in USB mode |
| Smart home | MQTT or Home Assistant (native, brokerless); relevant settings only; enable/disable integration and supported write operations |
| Diagnostics | Uptime, memory, UART counters, protocol errors, connection retries, last successful read, stale-data status, redacted log export |
| System | Firmware version, signed update, reboot, Wi-Fi reset, factory reset with explicit confirmation |

First-run UI should prioritize a simple mode selection and Wi-Fi setup rather than showing all advanced fields at once. All settings must be validated server-side; reject invalid lengths, unsupported values, ports and malformed addresses. Use POST/appropriate mutating methods for changes, never GET. Escape untrusted input, including scanned SSIDs. Never return saved passwords or private keys in UI/API responses. Provide understandable feedback and prevent duplicate submissions. Document web endpoints and configuration schema, but do not expose raw boiler command endpoints to unauthenticated clients.

## 7. OptoLink protocol support

### 7.1 Runtime selection

Support the following options in Wi-Fi mode without rebuilding or reflashing:

- `AUTO` — default; detect a usable protocol safely.
- `GWG` — legacy protocol.
- `KW` — VS1 protocol.
- `P300` — VS2 protocol.

Use a protocol abstraction with common operations for initialization, non-blocking read, optionally supported write, error reporting and teardown. Evaluate VitoWiFi as the primary protocol library; upstream documents all three protocols. Its public API uses protocol-specific template types, so implement a runtime adapter/factory or another tested abstraction rather than assuming a built-in runtime selector. Evaluate the ESPHome VitoHome external component as an alternative if the ESPHome architecture is selected. Pin the exact dependency revisions and preserve third-party licenses.

### 7.2 Automatic detection

Auto detection is a project feature, not an assumed feature of the upstream library.

- Run only in Wi-Fi mode, with exclusive ownership of the optical UART. Use documented, non-mutating protocol initialization and identification/read requests. Never write parameters while detecting.
- Proposed trial order: P300/VS2, KW/VS1, GWG, subject to validation against actual protocol specifications and hardware. Reset/re-synchronize the session between attempts; respect timing constraints.
- Verify a complete protocol-appropriate response, including integrity checks where available and a plausible identification or repeatable read. A received byte or generic acknowledgement is insufficient.
- If multiple protocols work, prefer the validated modern protocol unless a known model/profile requires a different one; document the policy.
- Use bounded attempts and timeouts (target initial result within 60 seconds under normal conditions). On failure show `Unknown / Detection failed`, allow manual selection and retry with backoff. Do not invent a successful result.
- Cache the last working protocol separately from the user's Auto preference. Revalidate it after restart or repeated failures; perform a fresh scan if necessary.
- In manual mode use only the selected protocol; never silently fall back to another one.

### 7.3 Controller identification and data profiles

Protocol compatibility does not imply datapoint compatibility. Read controller identification using the protocol-specific documented operation; select an explicit versioned controller profile. A profile must define supported addresses/commands, lengths, signedness, scaling, units, read/write access, polling intervals and allowed write values. Do not use a universal hardcoded register map for all models.

Initial profile coverage must be agreed with the owner after inventorying actual test controllers. Provide a machine-readable profile format, source references and validation tests. For unknown controllers, show identification and diagnostic status only, and allow explicit selection of a verified compatible profile; do not guess values or enable writes.

Expose supported parameters only, for example:

- Boiler/controller temperature, outdoor temperature, domestic hot water temperature, supply/return temperatures when available.
- Heating circuit state, burner state, pump state, operating mode and reported fault status.
- Setpoints, operating hours and counters where the controller profile confirms support.
- Device identity, firmware version, active protocol, communication health, last successful update and Wi-Fi RSSI.

Each entity must carry meaningful units, type and validity. Do not publish zero as a substitute for missing or stale data.

### 7.4 Polling and control

- Schedule one optical transaction at a time; use bounded queues, timeouts, retries and backoff. Configure profile-specific polling periods (proposed normal range 15–60 seconds; adjust to the actual bus budget).
- Do not let HTTP, MQTT or native API handlers block the protocol service loop. Maintain a shared typed state cache and timestamped validity.
- Mark stale readings unavailable after a documented threshold; expose separate network and boiler connectivity status.
- Wi-Fi mode is read-only by default. Implement write support only for owner-approved, verified profile parameters, such as supported ordinary heating/DHW setpoints. Do not implement arbitrary memory writes, installer/service parameters, combustion settings, safety interlocks or fault-reset commands in the first release.
- Validate type, range and write permission; serialize writes with reads, verify by reading the value back, and report success/failure. Never queue commands offline for later unexpected execution; never retry an uncertain non-idempotent write automatically.
- Preserve the boiler's own safety functions. Loss of network or adapter power must not disable normal boiler operation.
- USB bridge is intentionally transparent and cannot enforce the Wi-Fi write allowlist; document that the connected PC software is responsible for commands it sends.

## 8. Smart home integrations

Provide two explicit choices in the web UI. Home Assistant is a platform, whereas MQTT is a transport; the two choices below refer to distinct integration methods. Both use the same normalized controller state and command validation. Only the selected backend may publish or accept commands. Switching must not create concurrent pollers or duplicate entities.

### 8.1 Generic MQTT

Configuration fields: broker hostname/IP, port (1883 or 8883 as appropriate), TLS on/off, CA certificate or supported trust configuration, optional username/password, client ID (unique default), topic prefix, discovery toggle (off by default for generic use), connection test, status.

Suggested versioned topic contract (`<id>` is a stable device ID):

| Topic | Purpose |
| --- | --- |
| `optolink/<id>/availability` | Adapter online/offline; retained Last Will |
| `optolink/<id>/boiler/availability` | Boiler communication online/offline |
| `optolink/<id>/state/<parameter>` | Typed measurement or confirmed current value |
| `optolink/<id>/set/<parameter>` | Optional authorized control request; non-retained |
| `optolink/<id>/result/<parameter>` | Command outcome / read-back result |
| `optolink/<id>/diagnostics` | Firmware, protocol and communication diagnostics |

Document payload schemas, QoS, retain policy, broker ACL examples and status behavior. Use QoS 1 for availability and accepted commands where appropriate; deduplicate requests as necessary and reject retained command messages. Reconnect without data loss claims, restore subscriptions, and republish availability and latest valid state. Do not publish secrets. Use validated TLS when enabled; no silent certificate verification bypass. Plain MQTT is a clearly documented trusted-LAN option, not an Internet deployment mode.

Optional Home Assistant MQTT Discovery should allow users who already have a broker to obtain entities automatically. Publish stable unique IDs, device metadata, correct classes/units, state and availability topics; handle Home Assistant's birth message and stale discovery removal on profile changes or deliberate decommissioning. Document cleanup when the old broker cannot be reached. This is separate from the brokerless native option.

### 8.2 Home Assistant native (brokerless)

Required user experience: connect the adapter to Wi-Fi, select Home Assistant, then discover/add the device locally in Home Assistant. No MQTT broker, cloud service, customer YAML edits or ESP reflashing should be needed.

Preferred route: native ESPHome API via a maintained ESPHome-based firmware architecture and custom OptoLink/USB/provisioning components, **provided** runtime mode selection, runtime Wi-Fi setup and dynamic/verified entity profiles work on the target. Use API encryption and a per-device pairing key accessible to an authenticated owner. Support mDNS discovery and manual IP/hostname setup. Document how to add the device using the ESPHome integration.

Alternative route, if the ESPHome approach is not viable: implement a documented authenticated local API and a maintained Home Assistant custom integration with UI-based config flow, discovery (where possible), stable IDs, reconnection, availability, entities and supported commands. This alternative requires installing the integration in Home Assistant once, and must be approved by the owner before implementation. Do not claim it is an official HA integration or that it is available through HACS until actually accepted/verified.

Do not implement an unverified clone of the ESPHome wire protocol or label MQTT Discovery as brokerless native integration. In the initial architecture spike, prove the chosen path on the exact ESP32-C3 board with the other product requirements. Document supported Home Assistant versions and any entity registration limitations. If runtime profile changes cannot be represented dynamically, propose and validate a solution (e.g. approved restart/re-registration) before release.

For both methods, expose profile-supported entities with stable IDs, correct units/device classes, diagnostic entities and unavailable state when optical data is stale. Use read-only entities by default and expose only explicitly enabled verified control entities. Handle Home Assistant restart, device reboot, IP changes and integration reconfiguration without duplicate devices.

## 9. Architecture and implementation approach

Use modular C/C++ firmware with reproducible builds. The developer shall evaluate ESPHome with external components versus PlatformIO/Arduino or ESP-IDF with an appropriate native integration. Do not commit to a framework until the USB, protocol and Home Assistant feasibility spikes have passed. Prefer maintained libraries over rebuilding working components, and document trade-offs in architecture decision records (ADRs).

```mermaid
flowchart LR
    PC[PC application] <-->|USB CDC| USB[USB bridge]
    USB <--> OWN[Exclusive UART owner]
    ENG[OptoLink protocol engine] <--> OWN
    OWN <--> UART[Hardware UART 4800 8E2]
    UART <--> IR[Infrared head]
    IR <--> BOILER[Viessmann controller]
    ENG <--> CACHE[Typed state and command validation]
    CACHE <--> MQTT[MQTT backend]
    CACHE <--> HA[Home Assistant native backend]
    UI[Local configuration web UI] --> CFG[Configuration and mode manager]
    CFG --> OWN
    CFG --> ENG
    CFG --> MQTT
    CFG --> HA
    CFG <--> NVS[Persistent configuration]
    WIFI[AP and STA manager] --> UI
```

Suggested logical modules (adapt directory layout to the chosen framework): board configuration, USB bridge, UART ownership, Wi-Fi manager, configuration store, web server, protocol engine/detector, controller profiles, polling/state cache, MQTT backend, Home Assistant backend, diagnostics, update manager and manufacturing provisioning.

Use non-blocking state machines or well-defined RTOS tasks with bounded queues and watchdog supervision. Keep protocol processing independent of slow clients, network operations, scans and updates. Profile actual flash/RAM usage, stack high-water marks and worst-case connection overhead, particularly TLS and native API. Confirm OTA partition capacity on the actual board. Avoid unnecessary Bluetooth, captive DNS in STA-only operation and unused services.

## 10. Security, reliability and update requirements

- Authenticate configuration and mutating endpoints in AP and LAN modes. Use unique owner credentials or a secure first-run setup flow, not a universal admin password. Apply session expiry, rate limits and CSRF protection as appropriate. Do not allow arbitrary CORS origins.
- Define the local web transport threat model. HTTPS is preferred for credential/configuration exchange where a usable certificate/bootstrap strategy can be delivered. If HTTP is used for the captive portal or LAN, explicitly document its limitations; protect the setup AP with a unique password, avoid exposing secrets, and never describe HTTP as encrypted end-to-end.
- Store secrets with appropriate protection, evaluate NVS encryption/flash encryption and secure boot against the manufacturing/recovery workflow. Production security eFuse changes require owner approval and documented recovery procedures; do not burn irreversible eFuses on prototypes without consent.
- No inbound Internet exposure, UPnP port forwarding, telemetry, mandatory vendor server or hardcoded cloud endpoints. Disable unused interfaces/services; document relevant local ports.
- Provide authenticated, signed OTA firmware updates with version/target validation and safe rollback where supported. Use an A/B layout if the actual flash capacity allows; if not, obtain approval for a documented safe alternative before claiming OTA support. Reject tampered or wrong-target images. Preserve configuration across updates and support USB recovery. If signatures/rollback are not yet implemented, disable OTA in production rather than shipping an insecure upload endpoint.
- Handle power loss during configuration writes and firmware updates, invalid NVS records, Wi-Fi or broker outages, noisy optical signals, missing boiler and repeated USB connects without boot loops.
- Never print Wi-Fi passwords, broker credentials, pairing keys or production signing material in logs, exported diagnostics, CI or repository history.
- Document known limitations, vulnerability reporting and update support policy. Include third-party dependency inventory (SBOM preferred).

## 11. Test plan and acceptance criteria

The developer must deliver automated tests, a hardware-in-the-loop (HIL) procedure and a signed-off compatibility matrix. Simulator tests are necessary but are not proof of compatibility with actual Viessmann controllers. Use the owner's planned optical boiler emulator with a variable telemetry value (e.g. simulated temperature) as a fixture when available; if unavailable, implement a serial test double/fixture and document the limitation.

| ID | Acceptance test | Required outcome |
| --- | --- | --- |
| A01 | Factory boot from USB-C with no Wi-Fi | USB bridge ready; protected setup AP available; Auto stored; no autonomous boiler commands |
| A02 | Connect to AP via phone / label QR | Captive page or manual IP works on Android/iOS; unique credentials validated |
| A03 | Enter wrong router password | Clear error; AP remains/reopens; previous good credentials preserved |
| A04 | Enter valid router credentials | DHCP acquired; hostname/IP shown; AP stops after transition; settings persist after reboot |
| A05 | USB-only use | Works without router, broker, HA or Internet; no configuration needed |
| A06 | USB bridge compatibility | Byte-for-byte transfer, 4800/8E2 verified, no injected logs/probes; agreed PC clients pass |
| A07 | Switch operating mode repeatedly | Exclusive optical UART ownership; no mixed traffic; selected mode persists |
| A08 | Auto and manual protocol selection | GWG, KW and P300 tested against appropriate fixtures; valid detection or clear failure, no writes |
| A09 | Unknown controller / optical head unplugged | No fabricated data or writes; meaningful errors; recovery without reboot when possible |
| A10 | Known controller profiles | Correct identity, parameter decoding, signedness, scaling, units and polling behavior |
| A11 | MQTT integration | Correct topics, broker auth/TLS as applicable, Last Will, reconnect, stale-data handling, rejected retained commands |
| A12 | HA native integration | Brokerless discovery/manual add, stable entities, correct values and availability after restart |
| A13 | MQTT Discovery (optional path) | Stable discovery IDs, birth-message handling, no duplicate entities |
| A14 | Supported writes | Disabled by default; explicit enable; invalid ranges rejected; verified read-back; no unsafe commands |
| A15 | Router/broker outage and recovery | Bounded reconnect, no watchdog loop, USB remains unaffected in USB mode |
| A16 | Wi-Fi reset / factory reset | Recovery AP works without reflash; stable factory identity and unique AP password retained; proper defaults restored |
| A17 | Configuration/update interruption | Valid previous config or documented recovery; corrupt/wrong-target firmware rejected; rollback/recovery verified |
| A18 | Authentication and secret handling | Unauthorized mutations rejected; no credentials in API responses or diagnostic exports |
| A19 | Soak and stress | At least 48 hours per USB and Wi-Fi mode; no unplanned reset, sustained memory leak, deadlock or silent data corruption |
| A20 | Multi-device installation | Distinct SSIDs, identities, MQTT client IDs, topics and HA devices; no cross-device commands |
| A21 | Fresh checkout and release image | CI builds from documented commands; flashed release binary works without source changes |

Record firmware commit, board revision, operating system/client versions, controller ID/model, tested protocol, fixture vs. real hardware, results and observed timing. For USB latency, throughput, heap headroom and retry/detection times, establish measured baselines during the prototype, agree numerical thresholds with the owner and enforce them in the release checklist. Include failure injection: malformed frames, disconnect mid-transaction, power cycling, invalid SSIDs, unavailable broker, simultaneous web traffic and USB transfer, mode changes during active polling.

Release readiness requires real-controller confirmation for every advertised protocol/model combination. If GWG hardware or proprietary Windows software is unavailable, state that explicitly and label the corresponding combination experimental or unverified. Do not mark an untested compatibility claim as passed.

## 12. GitHub repository creation and project presentation

Create a new repository under the owner's GitHub account or organization using the proposed name **`optolink-universal-firmware`** (check availability within that namespace). Confirm owner, visibility and licensing before creation/publication. Default recommendation: private during development, public only after explicit owner approval. Do not assume that free distribution of a 3D enclosure implies that firmware must be open source.

Suggested description: `Universal ESP32-C3 firmware for Viessmann OptoLink adapters: USB serial bridge, Wi-Fi provisioning, MQTT and Home Assistant integration.`

Suggested topics: `esp32`, `esp32-c3`, `optolink`, `viessmann`, `vitotronic`, `vitodens`, `vitopend`, `vitoconnect`, `vitowifi`, `vcontrold`, `home-assistant`, `mqtt`, `uart`, `embedded`, `iot`, `firmware`. Use brand names descriptively and do not imply endorsement.

### 12.1 Repository structure

```text
optolink-universal-firmware/
├── README.md
├── LICENSE                     # Owner-approved license only
├── CHANGELOG.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── THIRD_PARTY_NOTICES.md
├── .gitignore
├── .gitattributes
├── .editorconfig
├── .github/
│   ├── workflows/              # Build, lint, test, release
│   ├── ISSUE_TEMPLATE/         # Bug, feature, compatibility report
│   ├── pull_request_template.md
│   └── dependabot.yml          # Supported ecosystems only
├── firmware/                   # Framework project and source modules
├── boards/                     # Verified board pin definitions
├── profiles/                   # Versioned controller datapoint profiles
├── web/                        # Local UI assets and localization
├── tests/                      # Unit, integration, fixtures, HIL tools
├── scripts/                    # Flash, provision, build, label generation
├── examples/                   # MQTT / HA setup examples, no real secrets
└── docs/
    ├── architecture.md
    ├── hardware.md
    ├── quickstart.md
    ├── wifi-setup.md
    ├── usb-mode.md
    ├── mqtt.md
    ├── home-assistant.md
    ├── protocols.md
    ├── compatibility.md
    ├── security.md
    ├── manufacturing.md
    ├── troubleshooting.md
    ├── testing.md
    ├── release-process.md
    └── adr/
```

Adjust framework-specific filenames/layout as needed; include the actual build manifest (e.g. `platformio.ini`, ESPHome YAML, or ESP-IDF CMake/sdkconfig defaults) and pinned dependency information. If a custom HA integration is approved, include it in a dedicated directory or explicitly linked companion repository with its own tests and installation instructions.

### 12.2 README and documentation quality

Write a polished English README with real screenshots of the implemented web interface, product overview, features, quick-start instructions, supported hardware, a verified compatibility table, wiring/pinout, architecture diagram, integration choices, build/flash instructions, troubleshooting, safety/independence disclaimer and attribution. Add meaningful badges only for actual CI/release/license status. Optional Russian quick-start is desirable for the product's customer base.

Include a first-time customer guide covering USB-only operation, QR setup, switching to Wi-Fi, choosing the controller protocol, adding MQTT or Home Assistant, recovery and update. Document which Wi-Fi settings are needed, what the lights indicate (if implemented), how to find the device IP, and what to do if the boiler does not respond. Keep placeholders out of public release documentation or explicitly label incomplete sections.

### 12.3 Engineering workflow

- Default branch `main`; protect it where repository plan permits, require passing CI and review for merges. Use feature branches and focused pull requests. No direct unreviewed production changes.
- Use meaningful Conventional Commits (e.g. `feat: add AP provisioning`) or an agreed equivalent. Track milestones, bugs, features and compatibility reports through Issues; link PRs and acceptance criteria.
- CI must compile all supported board targets, run host/unit tests, profile schema validation, formatting/static analysis and applicable web tests. Publish build size and fail on partition overflow. Hardware tests run separately on a documented fixture or self-hosted runner; do not imply they ran in normal CI if they did not.
- Pin toolchain/dependencies and action versions (prefer immutable commit SHAs for CI actions), use least-privilege workflow permissions and secret scanning where available. Do not commit customer credentials, private signing keys, real manufacturing records or proprietary protocol dumps without authorization.
- Apply Semantic Versioning, maintain changelog, create annotated tags and GitHub Releases. Mark development releases as pre-release. Release assets should include appropriate factory/OTA binaries, flashing instructions and offsets, SHA-256 checksums, target/partition metadata, release notes and signed manifests/images as applicable. Release binaries must contain no per-customer secrets.
- Include an owner-approved firmware license (MIT/Apache-2.0 are candidates only if the owner chooses open source), dependency license notices, contribution policy and private security-reporting path. Verify all reused code and controller-profile data licenses before redistribution. Do not copy proprietary Viessmann software or imply official affiliation.
- Use the owner's account/organization, not the developer's personal namespace unless agreed. Transfer full maintainership, CI/release access and documentation to the owner. Never request that GitHub tokens be embedded in source.

## 13. Implementation milestones

| Milestone | Deliverable / exit gate |
| --- | --- |
| M0 — Discovery | Confirm schematic, flash size, supported clients/controllers, license/visibility. Prototype native USB bridge; validate protocol library and native HA route; record ADRs and blockers. |
| M1 — Core firmware | Exclusive UART owner, USB bridge, stable device identity, manufacturing provisioning, reset and persistent configuration. USB acceptance tests pass. |
| M2 — Wi-Fi and UI | AP/captive portal, STA setup, recovery, mode switching, local authenticated UI and diagnostics. |
| M3 — OptoLink | GWG/KW/P300 runtime selection, read-only auto detection, controller profiles, polling/state cache, simulator tests. |
| M4 — Integrations | MQTT and brokerless HA path, optional MQTT Discovery, validated entities and approved limited writes. |
| M5 — Production | Security/update/recovery, actual-controller testing, 48-hour soak tests, release packaging, documentation and manufacturing handover. |

Create initial GitHub issues/milestones at project start. Present the architecture and M0 evidence to the owner before proceeding with any hardware substitution or materially different HA integration. Each milestone must be independently reviewable; report failed and unverified tests as well as successful ones.

## 14. Definition of done and handover

The work is complete when the owner receives:

- Repository URL in the agreed GitHub namespace, with full access, source code and build configuration.
- A single verified firmware release for the agreed hardware, with flashing instructions, release binaries/checksums and a factory provisioning/label generator.
- A working demonstration of first-boot USB bridging, protected Wi-Fi AP, phone setup, saved configuration, USB/Wi-Fi mode change, Auto/manual protocol selection, MQTT and brokerless Home Assistant integration.
- Test report, actual-controller compatibility matrix and known limitations; any exceptions to this specification explicitly approved by the owner.
- Customer documentation, developer documentation, manufacturing instructions, recovery instructions, architecture records and third-party license notices.
- A documented maintenance process for new controller profiles, firmware updates, dependency changes and security reports.

## 15. Decisions requiring owner confirmation

1. Actual ESP32-C3 board revision, available flash, UART pins/polarity, and reset/LED hardware.
2. Required PC software (including exact Viessmann diagnostic software/version if any) and actual controllers available for validation; initial datapoint coverage.
3. Whether a hardware redesign is permitted if the USB feasibility gate fails.
4. Whether a custom HA integration is acceptable if the ESPHome native route fails.
5. Approved Wi-Fi control parameters and whether read/write functionality is required for the first commercial release beyond the proposed limited set.
6. GitHub namespace, repository visibility, firmware licensing, product branding and security/update support policy.
7. Proposed setup timeout, recovery delay, poll intervals and numerical performance targets after prototype measurement.

These open decisions do not prevent the developer from starting the feasibility prototypes and repository planning. They do prevent unsupported compatibility claims or unilateral changes to the hardware, distribution rights or safety scope.

## 16. Technical references

Use these starting points and verify the exact versions and licenses selected for the project:

- Espressif ESP32-C3 USB Serial/JTAG documentation: https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/usb-serial-jtag-console.html
- ESP32-C3 technical reference manual (USB Serial/JTAG chapter, CDC line-coding behavior): https://documentation.espressif.com/esp32-c3_technical_reference_manual_en.pdf
- VitoWiFi protocol library (GWG, VS1, VS2): https://github.com/bertmelis/VitoWiFi
- OpenV protocol and controller documentation: https://github.com/openv/openv/wiki
- VitoHome ESPHome external component, alternative for evaluation: https://github.com/SoulSolistice/esphome_vitohome
- ESPHome native API: https://esphome.io/components/api/
- ESPHome MQTT component: https://esphome.io/components/mqtt/
- Home Assistant ESPHome integration: https://www.home-assistant.io/integrations/esphome/
- Home Assistant MQTT and Discovery: https://www.home-assistant.io/integrations/mqtt/
- Home Assistant developer documentation: https://developers.home-assistant.io/

