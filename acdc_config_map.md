# ACDC AM84B config block map (0x40000000 / flash 0x7c00)

Source: flash 0x20007c00..0x20007d43, copied to RAM 0x40000000 at boot by FUN_200162ec. Every runtime function that calls FUN_ram_2000e160() gets base 0x40000000.

Corrections applied from the second analysis: section C was wrong. In Image B (AM-084B_FW), the AFE register table is in flash at 0x20008110 + idx*0x4c and is loaded by FUN_200092fc. The old 0x40000054 references belong to Image A (factory-test binary, FUN_20000f92). Bytes 0x48..0x90 are live configuration fields in AM-084B_FW, no AFE overlap.

## Hexdump (live snapshot = factory flash defaults)
```
0000  41 4d 2d 30 38 34 42 5f 46 57 5f 00 00 00 01 01  AM-084B_FW_.....
0010  48 50 5f 5f 0b 85 01 06 00 30 38 34 41 31 5f 01  HP__.....084A1_.
0020  06 5f 03 03 5f 4d 61 72 20 32 30 20 32 30 32 35  ._.._Mar 20 2025
0030  20 31 31 3a 30 38 3a 32 31 00 01 aa 00 d2 00 e6   11:08:21.......
0040  00 7d 73 6e 01 00 00 00 00 21 ff ff 00 31 ff ff  .}sn.....!...1..
0050  ff 7f ff 7f 99 07 7c 0d 00 00 00 00 00 00 00 00  ......|.........
0060  00 00 00 00 00 01 f4 01 03 00 01 5a 00 69 00 01  ...........Z.i..
0070  02 0a 00 01 32 00 00 1e 02 00 00 02 2c 50 32 d0  ....2.......,P2.
0080  07 0a 0a 02 02 64 00 64 00 01 08 0a 00 00 0a 00  .....d.d........
0090  0f b8 0b 00 2d 00 28 23 00 00 08 00 00 64 c8 00  ....-.(#.....d..
00a0  00 01 01 14 00 00 50 00 03 03 23 01 01 0a 0f 50  ......P...#....P
00b0  03 00 01 01 1e 02 96 00 c4 09 05 d7 32 10 00 41  ............2..A
00c0  43 44 43 20 43 6f 2e 2c 20 4c 74 64 2e 00 41 43  CDC Co., Ltd..AC
00d0  44 43 20 54 6f 75 63 68 20 49 6e 70 75 74 20 44  DC Touch Input D
00e0  65 76 69 63 65 00 00 00 00 00 00 00 d0 07 14 10  evice...........
00f0  10 02 01 01 01 01 05 01 05 01 46 00 06 00 0a 03  ..........F.....
0100  01 00 7f 00 01 00 00 00 02 00 00 00 01 00 00 00  ................
0110  f4 01 0a 00 00 00 14 00 00 00 0f 00 00 00 1e 00  ................
0120  00 00 0f 00 00 00 f4 01 01 01 01 01 00 14 0a 00  ................
0130  04 05 3c 1e 28 00 01 00 01 00 01 02 60 00 00 00  ..<.(.......`...
0140  00 00 00 00                                      ....
```

## A. Header, identity, USB descriptors

| off | bytes | value | meaning |
|---|---|---|---|
| 0x000 | 414d2d303834425f46575f00 |  | ASCII "AM-084B_FW_" firmware name |
| 0x00c | 00000101 | u32=0x1010000 i32=16842752 | 00 00 01 01 identity/version bytes |
| 0x010 | 48505f5f | ASCII | ASCII "HP__" panel/project code |
| 0x014 | 0b8501 |  | 0b 85 01 project bytes |
| 0x017 | 0600 | u16=0x6 (6) | 0x0006 USB bcdDevice |
| 0x019 | 30383441315f | ASCII | ASCII "084A1_" model code |
| 0x01f | 01065f03035f |  | 01 06 5f 03 03 5f model/build separator fields |
| 0x025 | 4d617220323020323032352031313a30383a3231 | ASCII | ASCII "Mar 20 2025 11:08:21" build timestamp |
| 0x039 | 00 | 0x0 (0) | 00 NUL terminator |
| 0x03a | 01 | 0x1 (1) | flag copied into runtime struct +0xa (FUN_20015efc): 1 |
| 0x03b | aa00 | u16=0xaa (170) | 170 -> runtime 0x8000004c / 0x80000094 viewport/axis constant |
| 0x03d | d200 | u16=0xd2 (210) | 210 -> low part of runtime 0x80000064 |
| 0x03f | e600 | u16=0xe6 (230) | 230 -> low part of runtime 0x8000007c |
| 0x041 | 7d | 0x7d (125) | 125 -> runtime 0x80000050 / 0x80000098 |
| 0x042 | 73 | 0x73 (115) | 115 -> runtime 0x80000068 |
| 0x043 | 6e | 0x6e (110) | 110 -> runtime 0x80000080 |
| 0x044 | 01 | 0x1 (1) | 1 -> runtime 0x8000004e / 0x80000096 |
| 0x045 | 00 | 0x0 (0) | 0 -> high byte of runtime 0x80000064 |
| 0x046 | 00 | 0x0 (0) | 0 -> high byte of runtime 0x8000007c |
| 0x047 | 00 | 0x0 (0) | 0 -> copied to runtime struct +0x13 by FUN_20015efc |

## B. Live panel / scan / AFE-facing config fields (0x48..0x90)

| off | bytes | value | meaning |
|---|---|---|---|
| 0x048 | 0021ffff | u32=0xffff2100 i32=-57088 | TX channel ranges (FUN_20015e68 -> FUN_20009ba4): TX1 = 0..33 (34 lines), TX2 disabled (ff ff) |
| 0x04c | 0031ffff | u32=0xffff3100 i32=-52992 | RX channel ranges: RX1 = 0..49 (50 lines), RX2 disabled (ff ff) |
| 0x050 | ff7f | u16=0x7fff (32767) | Y max = 32767 (0x7fff) -> 0x80003a8a (TX axis) |
| 0x052 | ff7f | u16=0x7fff (32767) | X max = 32767 (0x7fff) -> 0x80003a8c (RX axis) |
| 0x054 | 9907 | u16=0x799 (1945) | 1945 physical panel size -> 0x80003a8e (0.5/0.1 mm units; distance conversion) |
| 0x056 | 7c0d | u16=0xd7c (3452) | 3452 physical panel size -> 0x80003a90 |
| 0x058 | 00 | 0x0 (0) | axis XY swap flag (FUN_20011248) |
| 0x059 | 00 | 0x0 (0) | axis X invert flag |
| 0x05a | 00 | 0x0 (0) | axis Y invert flag |
| 0x05b | 0000000000000000 |  | four int16 linear warp/offsets (X_off, X_end_off, Y_off, Y_end_off; 0=identity) |
| 0x063 | 000001f4010300 |  | 00 01 f4 01 03 00 01 copied into 0x4000018c..0x40000192 (FUN_2001622a) |
| 0x06a | 01 | 0x1 (1) | raw signal right-shift divisor = 1 (>>1), used in FUN_2001bf6e / 16772 / 1bcb2 |
| 0x06b | 5a00 | u16=0x5a (90) | 90 touch detection threshold (FUN_200162ec -> 0x80003a96) |
| 0x06d | 6900 | u16=0x69 (105) | 105 minimum peak amplitude to confirm/hold a touch (FUN_2000f57c / 12f6e) |
| 0x06f | 01 | 0x1 (1) | 1 touch-down debounce frames (FUN_2000eed2) |
| 0x070 | 02 | 0x2 (2) | 2 touch-up debounce frames (FUN_2000f21c) |
| 0x071 | 0a | 0xa (10) | 10 max simultaneous touch points (clamped 1..10 -> 0x80003a92) |
| 0x072 | 00 | 0x0 (0) | 0 poll rate cap Hz used when cfg[0x13b]==0 (FUN_2001003a) |
| 0x073 | 01 | 0x1 (1) | 1 enable synchronous 3-channel noise-listen scan (FUN_20017dfa -> 1734e) |
| 0x074 | 3200 | u16=0x32 (50) | 50 noise-floor threshold to trigger frequency hop |
| 0x076 | 00 | 0x0 (0) | 0 preferred/fallback frequency index 0..2 (FUN_2001734e) |
| 0x077 | 1e | 0x1e (30) | 30 noise-band hysteresis half-width (FUN_20016772) |
| 0x078 | 02 | 0x2 (2) | 2 raw/unused |
| 0x079 | 00 | 0x0 (0) | 0 -> runtime struct +0x39 (FUN_20016e5c) |
| 0x07a | 00 | 0x0 (0) | 0 -> runtime struct +0x3b (FUN_20016ade) |
| 0x07b | 02 | 0x2 (2) | 2 timing profile mode: 0=static flash byte 0x20008be0, 1=ones digit cfg[0x7c] (dynamic stepping ON), 2=tens digit cfg[0x7c] (static lock) |
| 0x07c | 2c | 0x2c (44) | 44 two-digit decimal profile selector; mode2 takes tens digit 4 |
| 0x07d | 50 | 0x50 (80) | 80 dynamic step-up threshold (FUN_20016ade; unused while cfg[0x7b]==2) |
| 0x07e | 32 | 0x32 (50) | 50 dynamic step-down threshold (unused while cfg[0x7b]==2) |
| 0x07f | d0 | 0xd0 (208) | 0xd0 raw/unused |
| 0x080 | 07 | 0x7 (7) | 7 raw/unused (or part of edge settings) |
| 0x081 | 0a | 0xa (10) | 10 edge linearity compensation: 1.0% border expansion X (FUN_20010870) |
| 0x082 | 0a | 0xa (10) | 10 edge linearity compensation: 1.0% border expansion Y |
| 0x083 | 02 | 0x2 (2) | 2 edge linearity inner border zone X (FUN_20010b9a) |
| 0x084 | 02 | 0x2 (2) | 2 edge linearity inner border zone Y |
| 0x085 | 6400 | u16=0x64 (100) | 100 edge pull gain X percent with divider /100 (FUN_20010b9a) |
| 0x087 | 6400 | u16=0x64 (100) | 100 edge pull gain Y percent |
| 0x089 | 01 | 0x1 (1) | 1 min FIR smoothing taps (FUN_2000e6d6) |
| 0x08a | 08 | 0x8 (8) | 8 max FIR smoothing taps (FUN_2000e6d6) |
| 0x08b | 0a | 0xa (10) | 10 speed divisor for IIR/displacement weight (FUN_2000e60c) |
| 0x08c | 00 | 0x0 (0) | 0 raw |
| 0x08d | 00 | 0x0 (0) | 0 adaptive extra touch-down debounce disable flag (FUN_2000eed2 / 0f57c) |
| 0x08e | 0a | 0xa (10) | 10 adaptive debounce parameter/counter (FUN_2000eed2) |
| 0x08f | 00 | 0x0 (0) | 0 adaptive debounce parameter |
| 0x090 | 0f | 0xf (15) | 15 adaptive debounce threshold (live value 0x0f; note supplement wrote 0x00 here) |

## C. Runtime DSP / filter / tracker configuration (0x91..0x140)

| off | bytes | value | meaning |
|---|---|---|---|
| 0x091 | b80b | u16=0xbb8 (3000) | 3000 ms holdoff timer after noisy/wet frame (FUN_20010596 > 10), copied to runtime +0x67/+0x68 and counted down in FUN_2001024c |
| 0x093 | 00 | 0x0 (0) | 0 cluster/blob flag (FUN_200150c6) |
| 0x094 | 2d | 0x2d (45) | 45 raw |
| 0x095 | 00 | 0x0 (0) | 0 coordinate transform check (==1) in FUN_20011248 |
| 0x096 | 28 | 0x28 (40) | 40 -> 80003a44 = 40^2*100 cluster/split radius |
| 0x097 | 23 | 0x23 (35) | 35 -> 80003a48 = 35^2*100 |
| 0x098 | 00 | 0x0 (0) | 0 -> 80003a4c |
| 0x099 | 00 | 0x0 (0) | 0 -> 80003a50 |
| 0x09a | 08 | 0x8 (8) | 8 dilation parameter FUN_200136cc |
| 0x09b | 00 | 0x0 (0) | 0 flag FUN_200136cc |
| 0x09c | 00 | 0x0 (0) | 0 enable flag FUN_2000f83e |
| 0x09d | 64 | 0x64 (100) | 100 -> 80003a54 = 100^2*100 |
| 0x09e | c800 | u16=0xc8 (200) | 200 threshold FUN_2000f83e |
| 0x0a0 | 00 | 0x0 (0) | 0 -> 80003a58 |
| 0x0a1 | 01 | 0x1 (1) | 1 enable flag FUN_2001432e / 14608 |
| 0x0a2 | 01 | 0x1 (1) | 1 enable flag FUN_2001432e |
| 0x0a3 | 14 | 0x14 (20) | 20 -> 80003a5c = 20^2*100 |
| 0x0a4 | 00 | 0x0 (0) | 0 count threshold FUN_2001418c |
| 0x0a5 | 00 | 0x0 (0) | 0 flag FUN_200150c6 |
| 0x0a6 | 5000 | u16=0x50 (80) | 80 palm/water size threshold FUN_20014e80 |
| 0x0a8 | 03 | 0x3 (3) | 3 palm dilation parameter FUN_20014e80 |
| 0x0a9 | 03 | 0x3 (3) | 3 mask parameter FUN_2001470a |
| 0x0aa | 23 | 0x23 (35) | 35 /10 threshold FUN_20014e80 |
| 0x0ab | 01 | 0x1 (1) | 1 flag FUN_2001470a |
| 0x0ac | 01 | 0x1 (1) | 1 tracker enable flag FUN_2000fab6 |
| 0x0ad | 0a | 0xa (10) | 10 -> 800032fc = 10^2*100 close-point clustering threshold |
| 0x0ae | 0f | 0xf (15) | 15 -> 80003300 = 15^2*100 far close-point threshold |
| 0x0af | 50 | 0x50 (80) | 80 percent saddle-split threshold FUN_200115c6 |
| 0x0b0 | 03 | 0x3 (3) | 3 common-mode line-noise cancellation shift/strength FUN_2001031a |
| 0x0b1 | 00 | 0x0 (0) | 0 filter enable byte FUN_20010544 |
| 0x0b2 | 01 | 0x1 (1) | 1 filter enable byte FUN_200104f2 |
| 0x0b3 | 01 | 0x1 (1) | 1 enable auto baseline drift FUN_20015d5c |
| 0x0b4 | 1e | 0x1e (30) | 30 water/gradient check flag/threshold FUN_20017fd6 |
| 0x0b5 | 02 | 0x2 (2) | 2 water gradient divisor FUN_20017e84 |
| 0x0b6 | 9600 | u16=0x96 (150) | 150 water/gradient threshold FUN_20017e84 |
| 0x0b7 | 00 | 0x0 (0) | 0 copied into runtime +0x52 |
| 0x0b8 | c409 | u16=0x9c4 (2500) | 2500 ms rebaseline/recovery timer loaded into runtime +0x4b/+0x4c (FUN_20015efc / 0fef6) |
| 0x0ba | 05 | 0x5 (5) | 5 click/gesture synthesis mode copied to 0x40000180+0x18 (FUN_200189e4/0d17c/19544) |
| 0x0bb | d732 | u16=0x32d7 (13015) | 0x32d7 USB idVendor |
| 0x0bd | 1000 | u16=0x10 (16) | 0x0010 USB idProduct |
| 0x0bf | 4143444320436f2e2c204c74642e00 |  | ASCII "ACDC Co., Ltd." USB manufacturer string |
| 0x0ce | 4143444320546f75636820496e7075742044657669636500 |  | ASCII "ACDC Touch Input Device" USB product string |
| 0x0ec | d007 | u16=0x7d0 (2000) | 2000 ms frequency-hop cooldown loaded into runtime +0x3d/+0x3e (FUN_20015efc / 1734e) |
| 0x0ee | 14 | 0x14 (20) | 20 max allowed frame peak-to-peak jitter to commit baseline update FUN_20015730 |
| 0x0ef | 10 | 0x10 (16) | 16 frames averaged for initial baseline capture |
| 0x0f0 | 10 | 0x10 (16) | 16 accumulation window (shift=4, 16 frames per update) |
| 0x0f1 | 02 | 0x2 (2) | 2 high-jitter retry limit before forced baseline reset |
| 0x0f2 | 01 | 0x1 (1) | 1 enable flag FUN_20010dea/1102c |
| 0x0f3 | 01 | 0x1 (1) | 1 flag FUN_200150c6 |
| 0x0f4 | 01 | 0x1 (1) | 1 flag FUN_200150c6 |
| 0x0f5 | 01 | 0x1 (1) | 1 param FUN_200150c6 |
| 0x0f6 | 05 | 0x5 (5) | 5 param FUN_200150c6 |
| 0x0f7 | 01 | 0x1 (1) | 1 param FUN_200150c6 |
| 0x0f8 | 05 | 0x5 (5) | 5 param FUN_200150c6 |
| 0x0f9 | 01 | 0x1 (1) | 1 flag FUN_200150c6 |
| 0x0fa | 4600 | u16=0x46 (70) | 70 threshold FUN_20012f6e |
| 0x0fc | 0600 | u16=0x6 (6) | 6 threshold FUN_20012f6e |
| 0x0fe | 0a | 0xa (10) | 10 percent parameter FUN_20012f6e |
| 0x0ff | 03 | 0x3 (3) | 3 percent threshold FUN_20011912 |
| 0x100 | 01 | 0x1 (1) | 1 enable flag FUN_2000eda6/0f21c |
| 0x101 | 00 | 0x0 (0) | 0 param FUN_2000eda6 |
| 0x102 | 7f00 | u16=0x7f (127) | 127 squared-distance threshold FUN_2000eda6 |
| 0x104 | 01000000 | u32=0x1 i32=1 | int 1 -> 800032e0=100 movement/jump distance threshold FUN_2000e882 |
| 0x108 | 02000000 | u32=0x2 i32=2 | int 2 -> 800032e4=400 slow/near threshold FUN_2000e6d6 |
| 0x10c | 01000000 | u32=0x1 i32=1 | int 1 -> 800032d8=100 adjacent-frame stability/jitter threshold FUN_2000e882 |
| 0x110 | f401 | u16=0x1f4 (500) | 500 -> 800032dc jump fallback constant |
| 0x112 | 0a000000 | u32=0xa i32=10 | int 10 -> 800032e8 = 10^2*100 |
| 0x116 | 14000000 | u32=0x14 i32=20 | int 20 -> 800032ec = 20^2*100 |
| 0x11a | 0f000000 | u32=0xf i32=15 | int 15 -> 800032f0: Hungarian tracker jump-rejection min jump distance FUN_2000e554 |
| 0x11e | 1e000000 | u32=0x1e i32=30 | int 30 -> 800032f4: velocity gate normalized by frame time FUN_2000e554 |
| 0x122 | 0f000000 | u32=0xf i32=15 | int 15 -> 800032f8: max first-frame jump FUN_2000e554 |
| 0x126 | f401 | u16=0x1f4 (500) | 500 -> 80003304 = 500^2*100 large-distance limit |
| 0x128 | 01 | 0x1 (1) | 1 snapback/offset decay enable FUN_2000e882 |
| 0x129 | 01 | 0x1 (1) | 1 snapback/offset decay enable flag |
| 0x12a | 01 | 0x1 (1) | 1 flag |
| 0x12b | 01 | 0x1 (1) | 1 flag |
| 0x12c | 00 | 0x0 (0) | 0 stationary pin-in anchor reset DISABLED (checked as *(iVar6+300) in FUN_2000e882) |
| 0x12d | 14 | 0x14 (20) | 20 snapback divisor |
| 0x12e | 0a | 0xa (10) | 10 snapback cap |
| 0x130 | 04053c1e | u32=0x1e3c0504 i32=507249924 | 04 05 3c 1e raw (also 0x133=30,0x134=40) |
| 0x135 | 00 | 0x0 (0) | 0 runtime scratch zeroed by FUN_20015efc |
| 0x136 | 01 | 0x1 (1) | 1 raw |
| 0x137 | 00 | 0x0 (0) | 0 runtime scratch |
| 0x138 | 01 | 0x1 (1) | 1 raw |
| 0x139 | 00 | 0x0 (0) | 0 runtime scratch |
| 0x13a | 01 | 0x1 (1) | 1 gesture/cluster enable FUN_200181dc/18270/183fe |
| 0x13b | 02 | 0x2 (2) | 2 UART/reporting mode: %100==2 enables 21/13-byte UV viewport UART mode; selects rate-cap source (0=cfg[0x72], nonzero=cfg[0x13e]) |
| 0x13c | 6000 | u16=0x60 (96) | 96 UART baud * 100 = 9600 bps (FUN_20009102; 0 or 0x13b%100==0 forces 500000) |
| 0x13d | 00 | 0x0 (0) | 0 |
| 0x13e | 00 | 0x0 (0) | 0 runtime poll-rate cap Hz (0=uncapped, 0x3c=60 forced if UART 0xa0/a1 mode); written by FUN_200189e4 |
| 0x13f | 00 | 0x0 (0) | 0 I2C slave enable/status byte (%100==2 enables slave) |
| 0x140 | 00 | 0x0 (0) | 0 I2C slave parameter FUN_2000ac80 |

## D. Timing table and 58/100/112 Hz mechanism

- AFE register/timing profile table is in flash at 0x20008110 + idx*0x4c (0x4c stride); FUN_200092fc loads it. First u32 per entry: 0x19e10, 0x1dc90, 0x21b10, 0x25990, 0x30570, 0x46500, 0x87be0 ns.
- cfg[0x7b]=2 and cfg[0x7c]=44 -> runtime index 4 (tens digit 4) -> entry timing 0x30570 (198 us/slot) -> ~17.24 ms/frame = 58 Hz.
- Mode 2 is a static lock: FUN_2001734e never calls FUN_20016ade to step down to a faster profile. Entry 0 (0x19e10, 106 us) cuts ~7.2 ms -> 100 Hz. Clearing cfg[0x73] removes ~1.07 ms synchronous noise-listen scan -> ~8.93 ms = 112 Hz.
- Runtime struct 0x4000036c is zeroed by FUN_20015efc; writing 0x400003ac=0 clears runtime +0x43/+0x44 (timing index) from 4 to 0. Writing only byte 0x400003af is cleaner (0x800032e0 etc are separate tracker thresholds).
- Caveat: if UART command 0xa0/0xa1 is sent, FUN_200189e4 forces cfg[0x13e]=0x3c (60 Hz) unless cfg[0x13b]==0 -> then cfg[0x72] is used (currently 0). Avoid UART 0xa0/0xa1 mode or keep 0x13b=0.
- Discrepancy note: supplement listed 0x8d..0x90 as 00 0a 00 00; actual live bytes are 00 0a 00 0f (cfg[0x90]=15, used as threshold in FUN_2000eed2).
