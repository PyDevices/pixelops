#!/bin/bash
# pixelops's tests against a native .mpy on a stock Unix port: the software
# path against its model, then the example. MICROPYTHON is the port and
# NATMOD_RUN the folder holding pixelops.mpy; the release workflow sets both.
set -euo pipefail
export MICROPYPATH="$NATMOD_RUN"
"$MICROPYTHON" -X heapsize=16M tests/test_pixelops.py
"$MICROPYTHON" examples/pixelops_simpletest.py
