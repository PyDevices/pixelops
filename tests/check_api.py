# SPDX-FileCopyrightText: 2026 Brad Barnett
#
# SPDX-License-Identifier: MIT

"""Check the C function table pixelops publishes as `pixelops._api`.

Other C modules in the same firmware look the table up with the natmod kit's
module_api.h. It starts with that header's magic, the table's version and its
size in bytes. Run it on a MicroPython with pixelops built in: the native .mpy
has no table.
"""

import struct

import pixelops

VERSION = 1  # PIXELOPS_API_VERSION in src/ppa_mod.h

magic, version, size = struct.unpack_from("<IHH", pixelops._api)
assert magic == 0x4950414D, hex(magic)
assert version == VERSION, version
assert size == len(pixelops._api), (size, len(pixelops._api))
print("pixelops._api: version %d, %d bytes" % (version, size))
