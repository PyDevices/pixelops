# AGENTS.md

- Tests need a MicroPython with pixelops in it, built from v1.29.0 with `USER_C_MODULES=<this folder>` and `MODULE_API_DIR` ([README](README.md#build-it-into-firmware)). Run `tests/test_pixelops.py` with `-X heapsize=16M`; on unix it checks the software path against a Python model, on an ESP32-P4 the PPA against the software path. `tests/check_api.py` checks the `_api` table's header.
- The software path copies the PPA's arithmetic ([README](README.md#software-and-hardware-agree)). Only `tests/test_pixelops.py` on an ESP32-P4 compares a change to `src/ppa_sw.c` with the PPA; unix checks it against the Python model alone.
- A folder named `pixelops` in the current directory imports as an empty package, so run tests from somewhere that has none.
- `src/mod_pixelops.c` is both the firmware binding and the native module's: keep what only firmware has (`_api`) under `#if !MICROPY_ENABLE_DYNRUNTIME`, and see the [kit's traps](https://github.com/PyDevices/micropython-natmod) before adding statics.

- On a board, a frozen `pixelops` wins over `/lib` on MicroPython.
- Releases are tagged `vX.Y.Z` and each new one is marked latest.

