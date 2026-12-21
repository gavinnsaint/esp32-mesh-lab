# ESP-IDF projects

These projects adapt the [ESP-IDF v6.1.1 BLE Mesh vendor examples](https://github.com/espressif/esp-idf/tree/v6.1.1/examples/bluetooth/esp_ble_mesh/vendor_models). They expect an ESP-IDF installation with the example components under IDF_PATH. Original copyright and license notices remain in the files. Use the example credentials only on an isolated lab network. The example receiver may log a lab application key.

| Board | Project | Purpose | Advertising TX |
|---|---|---|---|
| A | A_sender | Provision nodes and probe the first configured echo server | −12 dBm |
| B | BC_relay_minus6 | Forward mesh messages | −6 dBm |
| C | BC_relay_minus6 | Forward mesh messages | −6 dBm |
| D | D_receiver | Echo the probe ID and observed TTL | −12 dBm |

## Hardware procedure

Use an original ESP32 target. Select each project in the ESP-IDF VS Code extension or use an ESP-IDF terminal at the chosen project root. The command below builds the project. The flash command replaces the application on the selected board, so verify the serial port and physical board first.

```sh
idf.py set-target esp32
idf.py build
idf.py -p "$PORT" flash monitor
```

Set PORT to the connected device first. Use the monitor at 115200 baud. Control + ] exits the monitor. Probes continue on a powered A.

1. Flash the appropriate firmware to each board separately. Leave B and C off when starting the network.
2. Start A, then power D in direct range of A. Check the target and confirm a 1,1 reply. Add B and C one at a time. Check each configuration event. Move the powered boards only after they join.
3. Keep the antenna ends clear. Place the relays around obstructions so adjacent links work. Use both TTL counts to verify the achieved depth. The boards may also hear shortcuts.
4. Capture complete A logs. For repeat tests, mark actual power changes using an independent timestamp and probe ID. Keep physical positions fixed. A returning relay may require direct provisioning again because settings persistence is disabled in its defaults.

## Source provenance

These are the available project sources and sdkconfig defaults. The exact generated sdkconfig files, dependency locks and flashed binaries were not collected from the Mac. The provided A version matches the observed local error message. A later experimental revision is outside this project. No hardware build is implied by the Python reproduction test.
