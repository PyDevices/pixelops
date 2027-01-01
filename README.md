![A 4x2 picture of eight colours, and the same picture doubled and turned a quarter turn](assets/turned.png)

# pixelops

pixelops is the part of OmniPython that scales, rotates, mirrors, crops,
converts, fills and blends pictures in memory, on MicroPython-compatible
boards. On the ESP32-P4 the chip's Pixel Processing Accelerator (PPA) does the
work, 6 to 30 times faster than the CPU. Everywhere else the same calls run in
portable C.

OmniPython firmware has pixelops built in. On stock MicroPython 1.29:

```python
import omip
omip.install("pixelops")
```

`omip` installs the native `.mpy` that fits your board. Run
`mip.install("github:PyDevices/omnipython/lib/omip.py")` once to put it on the
board. Plain `mip` can't choose a native file.

See [pixelops in the native module catalogue](https://pydevices.github.io/native-modules/#pixelops)
for the boards and platforms it has been tested on.

```python
import pixelops

# A 4x2 picture in RGB565: red, green, blue, white over yellow, cyan, magenta, black.
colors = (0xF800, 0x07E0, 0x001F, 0xFFFF, 0xFFE0, 0x07FF, 0xF81F, 0x0000)
src = b"".join(c.to_bytes(2, "little") for c in colors)

# Double its size, then turn it a quarter turn counter-clockwise.
big = bytearray(pixelops.size(pixelops.RGB565, 8, 4))
pixelops.srm(src, 4, 2, big, 8, 4)
turned = bytearray(pixelops.size(pixelops.RGB565, 4, 8))
on_ppa = pixelops.srm(big, 8, 4, turned, 4, 8, rotate=90)
print("on the PPA" if on_ppa else "in software", len(turned), "bytes")
# One value for each 2x2 block of the turned picture.
for y in range(0, 8, 2):
    print(" ".join("%04X" % int.from_bytes(turned[(y * 4 + x) * 2:][:2], "little") for x in (0, 2)))
```

```text
in software 64 bytes
FFFF 0000
001F F81F
07E0 07FF
F800 FFE0
```

The picture at the top of this page is the 4x2 picture and the turned one.

[API](#api) · [Examples](examples/) · [Roadmap](ROADMAP.md)

At 1280x720 on the P4, a scale from 320x240 takes 11 ms on the PPA against
176 ms in software. A quarter turn takes 32 ms against 1050 ms, an RGB565 to
YUV 4:2:0 conversion 32 ms against 199 ms, and a fill 7 ms.
[`examples/pixelops_simpletest.py`](examples/pixelops_simpletest.py) scales
and turns a tiny picture and prints where each pixel went.

## API

Buffers are anything with the buffer protocol: `bytearray`, `memoryview`, a
displaydev framebuffer. Every function checks a buffer's length against the
picture it is said to hold and raises `ValueError` when it is short.

### `pixelops.srm(src, src_w, src_h, dst, dst_w, dst_h, *, src_fmt=RGB565, dst_fmt=RGB565, src_rect=None, x=0, y=0, w=0, h=0, rotate=0, mirror_x=False, mirror_y=False, swap=False, limited=False, approx=False, hardware=None) -> bool`

Scale, rotate and mirror in one operation, converting the format on the way.
The whole source (or the `src_rect=(x, y, w, h)` block of it) is scaled to fill
the `x, y, w, h` block of the destination (`w=0` and `h=0` mean the whole
picture). Pixels outside that block are left alone, which is how you put a
picture in the middle of a bigger one.

`rotate` is 0, 90, 180 or 270 degrees, counter-clockwise, as the PPA turns.
Scaling happens first, then the rotation, then the mirror. With a quarter turn
the destination block is the turned shape: a 320x240 source turned 90 fills a
240x320 block. Scaling is nearest-neighbour.

`swap=True` reads RGB565 as big-endian, the order an SPI panel's bytes are
often in. `limited=True` makes YUV studio range (16 to 235), what a video
encoder expects. Without it, YUV is full range (0 to 255), what a JPEG holds.

Returns whether the PPA did it. `hardware=None` uses the PPA when it can,
`False` never does, and `True` insists, raising `OSError` with the reason when
it can't.

### `pixelops.convert(src, w, h, dst, src_fmt, dst_fmt, *, swap=False, limited=False, hardware=None) -> bool`

`srm` at the same size, for a format change alone.

### `pixelops.fill(dst, dst_w, dst_h, color, *, x=0, y=0, w=0, h=0, fmt=RGB565)`

Fills a block with one colour, given as `0xRRGGBB` (or `0xAARRGGBB` for
BGRA8888). Takes RGB565, BGR888 and BGRA8888. The P4 only: elsewhere it raises
`OSError`, and so does a `dst` that breaks the alignment rule below.

### `pixelops.blend(bg, fg, dst, w, h, alpha)`

Draws one RGB565 picture over another at `alpha` from 0 (all `bg`) to 255 (all
`fg`), into `dst`. The P4 only, with `dst` aligned as below.

### `pixelops.size(fmt, w, h) -> int`

The bytes a `w` x `h` picture takes in a format.

### `pixelops.HARDWARE`

`True` when this chip has a PPA.

### Formats

`RGB565` is 16-bit and native byte order, what displaydev framebuffers hold.
`BGR888` is three bytes (B, G, R), `BGRA8888` four (B, G, R, A), `GS8` one.
The numbers are framebuf's, so `pixelops.RGB565 == framebuf.RGB565` and
`pixelops.GS8 == framebuf.GS8`; IDF and LVGL call BGR888 and BGRA8888 RGB888
and ARGB8888, after the little-endian word rather than the bytes.
`YUY2` (Y0 U Y1 V) and `UYVY` (U Y0 V Y1) are 4:2:2, two bytes a pixel, what
webcams and USB video send. `YUV420` is the P4's packed 4:2:0 (U Y Y on the
first line of each pair, V Y Y on the second), 12 bits a pixel, what its H.264
encoder reads. BT.601 throughout.

## When the PPA says no

The PPA has rules, and a call it can't do runs in software unless you asked
for `hardware=True`. The PPA's rules are these:

- It scales in steps of 1/16, so 320 to 640 (2) and 320 to 200 (10/16) are
  fine, but 320 to 213 isn't. `approx=True` lets the PPA take the next step
  up instead and read a slightly smaller block from the middle of the source,
  so the destination block is still filled to its edges with nothing
  stretched. cameraio's `capture_scaled` does this, since a frame that loses a
  few pixels at its edges is better than one ten times slower.
- The destination buffer must start on a 64-byte boundary, a cache line, and
  a `bytearray`'s data is only 16-byte aligned. Allocate 64 bytes extra and
  hand over a `memoryview` slice that starts on the boundary, as
  [`tests/test_pixelops.py`](tests/test_pixelops.py)'s `aligned()` does. The PPA also writes whole cache
  lines, so the buffer must hold the picture rounded up to the next 64
  bytes. An unaligned or short buffer still works, but in software.
- On a P4 before chip revision 3 (the Waveshare 4" panel), the PPA has no
  YUY2, UYVY or GS8. Conversion from RGB565 to one of those still goes
  through the PPA for the scale, and then through software for the format,
  which is quick. Reading one of those formats is software only. Revision 3
  boards, like the P4 WIFI6 DEV-KIT, do YUY2 and UYVY on the PPA.
- GS8 is BT.601 luma on every chip, so the PPA scales and software makes the
  grey, even on revision 3. The PPA's own GRAY8 is close to the plain mean of
  R, G and B: pure blue comes out 82 where luma is 28.

## Software and hardware agree

The software path copies the PPA's arithmetic, so a program sees the same
picture either way. RGB565 widens by zero-filling (31 becomes 248, not 255),
colour conversion truncates rather than rounds, YUY2 and UYVY take U from the
left pixel of each pair and V from the right, and YUV 4:2:0 takes U from the
top-left pixel of each 2x2 block and V from the bottom-left. Rotations, mirrors
and integer scales are byte-identical between the two. YUV 4:2:0 is within 2
in any byte, and so is a revision 3 PPA's full-range YUY2 (its limited range
is identical).

## For C

[`src/ppa_mod.h`](src/ppa_mod.h) is the same thing for native code: `ppa_mod_open()`,
`ppa_mod_srm()`, `ppa_mod_used_hw()`, `ppa_mod_close()`. Each caller opens its
own client. h264enc's colour conversion and cameraio's `capture_scaled` and
`capture_yuy2` use it. They reach it through `pixelops._api`, a `pixelops_api_t`:
look that up with `module_api_find()` in [`module_api.h`](https://github.com/PyDevices/micropython-natmod/blob/v0.2.1/natmod/include/module_api.h),
which gives `NULL` in a firmware without pixelops.

## A native .mpy for stock MicroPython

[`natmod/`](natmod) builds `pixelops.mpy` from this repository's C. It uses
the [native module build kit](https://github.com/PyDevices/micropython-natmod),
which the first build clones into `natmod/` at the tag `NATMOD_KIT_REF`
names (set `NATMOD_DIR` to use your own checkout). Point `MPY_DIR` at a
checkout of the MicroPython release the board runs, with `mpy-cross` built,
since a native file's format is tied to it:

```bash
git clone --branch v1.29.0 https://github.com/micropython/micropython
make -C micropython/mpy-cross
make -C natmod MPY_DIR="$PWD/micropython" ARCH=xtensawin
```

Copy `natmod/pixelops.mpy` onto the board as `/lib/pixelops.mpy`.

| `ARCH` | Chips | Size |
|---|---|---|
| `xtensawin` | ESP32, ESP32-S3 | 7.6 KB |
| `rv32imc` | ESP32-C3, ESP32-C6, ESP32-P4 | 8.9 KB |
| `armv6m` | RP2040 | 8.2 KB |
| `armv7emsp` | RP2350, STM32 | 7.6 KB |
| `x64` | the unix port on a PC | 9.3 KB |

The build needs pyelftools and `ar` in the Python that Make runs, and that
architecture's GCC on `PATH`: Espressif's `xtensa-esp-elf` for `xtensawin`,
`riscv64-unknown-elf-gcc` with picolibc for `rv32imc`, and `arm-none-eabi-gcc`
with newlib for `armv6m` and `armv7emsp`.

The native file uses the software paths, even on a P4: `HARDWARE` is false,
and `fill`, `blend` and `hardware=True` raise `OSError`. It leaves out
`pixelops._api`, which only firmware modules use. On MicroPython a package
folder, or a `.py`, wins over a `.mpy` of the same name in the same folder.

## Build it into firmware

pixelops is a MicroPython user C module, and this repository is its folder. It
publishes `pixelops._api` through two headers from the
[native module build kit](https://github.com/PyDevices/micropython-natmod),
`module_api.h` and `module_api_head.h` in its `natmod/include` folder. Clone
the kit beside pixelops, then put pixelops in `USER_C_MODULES`.

```bash
git clone https://github.com/PyDevices/pixelops
kit_ref=$(sed -n 's/^NATMOD_KIT_REF ?= //p' pixelops/natmod/Makefile)
git clone https://github.com/PyDevices/micropython-natmod
git -C micropython-natmod checkout "$kit_ref"
make -C micropython/ports/unix submodules
make -C micropython/ports/unix USER_C_MODULES="$PWD/pixelops"
```

The build also finds a sibling checkout named `.micropython-natmod`. If the
kit is elsewhere, set `MODULE_API_DIR` to its `natmod/include` folder. The
same settings apply to CMake ports such as `rp2` and `esp32`. The PPA is
used only in an ESP32-P4 build.

## Tests

[`tests/test_pixelops.py`](tests/test_pixelops.py) runs anywhere. On unix it proves the software path against
a Python model of each operation. On a P4 it adds the PPA against the software
path, the PPA's refusals, and the timings above.

```bash
micropython -X heapsize=16M tests/test_pixelops.py
```

OmniPython is made by [PyDevices](https://pydevices.com).
