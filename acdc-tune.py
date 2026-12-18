#!/usr/bin/env python3
"""ACDC touch tuner: tweak scan rate + touch/tracker parameters live (RAM only, resets on power cycle).
Run: sudo acdc-tune.py                 (interactive menu)
     sudo acdc-tune.py list            (show values)
     sudo acdc-tune.py set <key> <val> (e.g. set index 0, set deadzone 0.5, set detect 90)
     sudo acdc-tune.py preset turbo|factory
"""
import os, sys, time, fcntl, struct, glob, math

IDX = 0x400003ac          # byte at +3 is timing profile index (0=fastest..6)
CFG70 = 0x40000070        # byte at +3 (bit24) gates noise-listen scan
THRESH = [                # runtime tracker thresholds (squared * 100)
    ("jump",     0x800032e0, "Jump/move threshold",     "far movement resets tracking"),
    ("near",     0x800032e4, "Slow/near threshold",     "small movement increases smoothing"),
    ("deadzone", 0x800032d8, "Stability deadzone",      "adjacent-frame jitter gate"),
]
CFG_DETECT = 0x4000006b   # u16 = 90 (threshold; also latched to 0x80003a96)
CFG_MINPEAK = 0x4000006d  # u16 = 105
CFG_DOWN = 0x4000006f     # u8 = 1 touch-down debounce frames
CFG_UP = 0x40000070       # u8 = 2 touch-up debounce frames
CFG_MAXPTS = 0x40000071   # u8 = 10 max points (1..10); latched to 0x40000196 and 0x80003a92

HIDIOCGFEATURE = lambda n: (3 << 30) | (n << 16) | (ord('H') << 8) | 0x07
HIDIOCSFEATURE = lambda n: (3 << 30) | (n << 16) | (ord('H') << 8) | 0x06

def is_acdc_touch(path):
    base = os.path.basename(path)
    try: txt = open(f"/sys/class/hidraw/{base}/device/uevent").read()
    except Exception: return False
    return "HID_ID=0003:000032D7:00000010" in txt and "/input0" in txt

class Dev:
    def __init__(self, path):
        self.fd = os.open(path, os.O_RDWR | os.O_NONBLOCK); self.seq = 1
    def nextseq(self):
        s = self.seq; self.seq = 1 if s == 0xff else s + 1; return s
    def rd32(self, a):
        s = self.nextseq()
        cmd = bytes([0x63, s, ord('r')]) + struct.pack('<I', a) + struct.pack('<H', 4) + b'\0\0\0'
        for _ in range(3):
            try: os.write(self.fd, cmd)
            except OSError: time.sleep(0.01); continue
            time.sleep(0.002); buf = bytearray(64); buf[0] = 0x64
            try: fcntl.ioctl(self.fd, HIDIOCGFEATURE(64), buf, True)
            except OSError: time.sleep(0.01); continue
            if buf[0] == 0x64 and buf[1] == s:
                return struct.unpack('<I', bytes(buf[2:6]))[0]
            time.sleep(0.01)
        return None
    def wr32(self, a, v):
        s = self.nextseq()
        cmd = bytes([0x63, s, ord('w')]) + struct.pack('<I', a) + struct.pack('<H', 4) + b'\0\0\0'
        fbuf = bytearray(64); fbuf[0] = 0x64; fbuf[1] = s; fbuf[2:6] = struct.pack('<I', v)
        os.write(self.fd, cmd); time.sleep(0.002)
        fcntl.ioctl(self.fd, HIDIOCSFEATURE(64), bytes(fbuf), True); time.sleep(0.01)
    def getbyte(self, a):
        return (self.rd32(a & ~3) >> ((a & 3) * 8)) & 0xff
    def setbyte(self, a, v):
        cur = self.rd32(a & ~3); sh = (a & 3) * 8
        self.wr32(a & ~3, (cur & ~(0xff << sh)) | ((v & 0xff) << sh))
    def getu16(self, a):
        return self.getbyte(a) | (self.getbyte(a + 1) << 8)
    def setu16(self, a, v):
        self.setbyte(a, v & 0xff); self.setbyte(a + 1, (v >> 8) & 0xff)
    def close(self): os.close(self.fd)

def open_dev():
    for p in sorted(glob.glob('/dev/hidraw*')):
        if not is_acdc_touch(p): continue
        try:
            d = Dev(p)
            if d.rd32(IDX) is not None:
                print(f"device: {p}"); return d
            d.close()
        except PermissionError:
            sys.exit("permission denied: run with sudo")
        except Exception:
            continue
    sys.exit("ACDC touch hidraw not found")

# --- timing / noise / tracker ---------------------------------------------
def get_index(d): return (d.rd32(IDX) >> 24) & 0xff
def set_index(d, v):
    if not 0 <= v <= 6: raise ValueError("index must be 0..6")
    cur = d.rd32(IDX); d.wr32(IDX, (cur & 0x00ffffff) | (v << 24))
def get_noise(d): return (d.rd32(CFG70) >> 24) & 1
def set_noise(d, v):
    if v not in (0, 1): raise ValueError("noise must be 0 (off) or 1 (on)")
    cur = d.rd32(CFG70); d.wr32(CFG70, (cur & ~0x01000000) | (v << 24))
def get_thresh(d, addr): return d.rd32(addr)
def set_thresh(d, addr, units):
    if not 0.0 <= units <= 10.0: raise ValueError("threshold must be 0.0..10.0 units")
    d.wr32(addr, int(round((units * 10.0) ** 2)))
def get_cfg8x(d):
    w = d.rd32(0x40000088)
    return (w >> 8) & 0xff, (w >> 16) & 0xff, (w >> 24) & 0xff
def set_cfg8x(d, which, v):
    w = d.rd32(0x40000088); sh = {0: 8, 1: 16, 2: 24}[which]
    d.wr32(0x40000088, (w & ~(0xff << sh)) | ((v & 0xff) << sh))

# --- touch detection / debounce / points ----------------------------------
def get_detect(d): return d.getu16(CFG_DETECT)
def set_detect(d, v):
    if not 1 <= v <= 1000: raise ValueError("detection threshold must be 1..1000")
    d.setu16(CFG_DETECT, v)
    d.setu16(0x80003a96, v)
def get_minpeak(d): return d.getu16(CFG_MINPEAK)
def set_minpeak(d, v):
    if not 1 <= v <= 1000: raise ValueError("min peak must be 1..1000")
    d.setu16(CFG_MINPEAK, v)
def get_down(d): return d.getbyte(CFG_DOWN)
def set_down(d, v):
    if not 0 <= v <= 10: raise ValueError("touch-down debounce must be 0..10 frames")
    d.setbyte(CFG_DOWN, v)
def get_up(d): return d.getbyte(CFG_UP)
def set_up(d, v):
    if not 0 <= v <= 10: raise ValueError("touch-up debounce must be 0..10 frames")
    d.setbyte(CFG_UP, v)
def get_maxpts(d): return d.getbyte(CFG_MAXPTS)
def set_maxpts(d, v):
    if not 1 <= v <= 10: raise ValueError("max touch points must be 1..10")
    d.setbyte(CFG_MAXPTS, v)
    d.setbyte(0x40000196, v)
    d.setu16(0x80003a92, v)

def show(d):
    mi, ma, dv = get_cfg8x(d)
    print("\n  Timing / scan")
    print(f"  [1] Timing profile index : {get_index(d)}    (0=fastest 112Hz, 4=factory 58Hz)")
    print(f"  [2] Noise-listen scan    : {'OFF' if not get_noise(d) else 'ON '}  (OFF = +7% rate, clears AFE bit24)")
    print("  Movement / smoothing")
    for i, (key, addr, label, note) in enumerate(THRESH, start=3):
        raw = get_thresh(d, addr); u = math.sqrt(max(raw, 0)) / 10.0
        print(f"  [{i}] {label:<23}: {raw:5d} raw = {u:4.1f} units  ({note})")
    print(f"  [6] Min smoothing taps   : {mi}     (0..8)")
    print(f"  [7] Max smoothing taps   : {ma}     (1..8; higher = more filtering when slow)")
    print(f"  [8] Speed divisor        : {dv}    (0..100; 0 disables speed-adaptive smoothing)")
    print("  Touch detection / debounce (active latched values in brackets)")
    print(f"  [9] Detection threshold  : {get_detect(d):4d}  [active {d.getu16(0x80003a96)}]   (1..1000; lower = more sensitive)")
    print(f"  [10] Min peak amplitude  : {get_minpeak(d):4d}         (1..1000; below this no touch)")
    print(f"  [11] Touch-down debounce : {get_down(d):4d}         (0..10 frames)")
    print(f"  [12] Touch-up debounce   : {get_up(d):4d}         (0..10 frames)")
    print(f"  [13] Max touch points    : {get_maxpts(d):4d}  [active {d.getu16(0x80003a92)}]  (1..10)")
    print("  [r] Restore factory defaults   [t] Apply turbo preset   [g] Apply German's Profile   [q] Quit")

def factory(d):
    set_index(d, 4); set_noise(d, 1)
    for (_, addr, _, _), u in zip(THRESH, (1.0, 2.0, 1.0)): set_thresh(d, addr, u)
    set_cfg8x(d, 0, 1); set_cfg8x(d, 1, 8); set_cfg8x(d, 2, 10)
    set_detect(d, 90); set_minpeak(d, 105); set_down(d, 1); set_up(d, 2); set_maxpts(d, 10)
def turbo(d):
    set_index(d, 0); set_noise(d, 0)
def german(d):
    # German's Profile: 112Hz + raw tracker, min peak 50
    set_index(d, 0); set_noise(d, 0)
    for (_, addr, _, _) in THRESH: d.wr32(addr, 0)
    set_cfg8x(d, 0, 0); set_cfg8x(d, 1, 1); set_cfg8x(d, 2, 0)
    set_detect(d, 90); set_minpeak(d, 50); set_down(d, 1); set_up(d, 2); set_maxpts(d, 10)

def prompt_val(d, choice):
    if choice == '1':
        v = int(input("  new timing index 0..6: ")); set_index(d, v); print("  -> index", get_index(d))
    elif choice == '2':
        v = int(input("  noise scan 0=off 1=on: ")); set_noise(d, v); print("  -> noise", get_noise(d))
    elif choice in ('3', '4', '5'):
        key, addr, label, _ = THRESH[int(choice) - 3]
        v = float(input(f"  {label} in units 0.0..10.0 (current {math.sqrt(max(get_thresh(d, addr),0))/10:.1f}): "))
        set_thresh(d, addr, v); print("  -> raw", get_thresh(d, addr))
    elif choice == '6':
        v = int(input("  min taps 0..8: ")); set_cfg8x(d, 0, v); print("  -> min", get_cfg8x(d)[0])
    elif choice == '7':
        v = int(input("  max taps 1..8: ")); set_cfg8x(d, 1, v); print("  -> max", get_cfg8x(d)[1])
    elif choice == '8':
        v = int(input("  speed divisor 0..100 (0=off): ")); set_cfg8x(d, 2, v); print("  -> divisor", get_cfg8x(d)[2])
    elif choice == '9':
        v = int(input("  detection threshold 1..1000: ")); set_detect(d, v); print("  -> detect", get_detect(d), "active", d.getu16(0x80003a96))
    elif choice == '10':
        v = int(input("  min peak amplitude 1..1000: ")); set_minpeak(d, v); print("  -> min peak", get_minpeak(d))
    elif choice == '11':
        v = int(input("  touch-down debounce frames 0..10: ")); set_down(d, v); print("  -> down", get_down(d))
    elif choice == '12':
        v = int(input("  touch-up debounce frames 0..10: ")); set_up(d, v); print("  -> up", get_up(d))
    elif choice == '13':
        v = int(input("  max touch points 1..10: ")); set_maxpts(d, v); print("  -> max points", get_maxpts(d), "active", d.getu16(0x80003a92))

def interactive(d):
    while True:
        show(d)
        c = input("\n  choice: ").strip().lower()
        if c in ('q', ''): break
        if c == 'r': factory(d); print("  restored factory defaults"); continue
        if c == 't': turbo(d); print("  turbo preset applied"); continue
        if c == 'g': german(d); print("  German's Profile applied"); continue
        try: prompt_val(d, c)
        except (ValueError, EOFError, KeyboardInterrupt) as e: print("  error:", e)

def main():
    d = open_dev()
    try:
        if len(sys.argv) < 2:
            interactive(d); return
        cmd = sys.argv[1]
        if cmd in ('list', 'show'):
            show(d)
        elif cmd == 'preset':
            {'turbo': turbo, 'factory': factory, 'german': german}[sys.argv[2]](d); show(d)
        elif cmd == 'set':
            key, val = sys.argv[2], sys.argv[3]
            if key == 'index': set_index(d, int(val))
            elif key == 'noise': set_noise(d, int(val))
            elif key in [t[0] for t in THRESH]:
                set_thresh(d, next(t[1] for t in THRESH if t[0] == key), float(val))
            elif key == 'mintaps': set_cfg8x(d, 0, int(val))
            elif key == 'maxtaps': set_cfg8x(d, 1, int(val))
            elif key == 'divisor': set_cfg8x(d, 2, int(val))
            elif key == 'detect': set_detect(d, int(val))
            elif key == 'minpeak': set_minpeak(d, int(val))
            elif key == 'touchdown': set_down(d, int(val))
            elif key == 'touchup': set_up(d, int(val))
            elif key == 'maxpoints': set_maxpts(d, int(val))
            else: sys.exit("unknown key")
            show(d)
        else:
            sys.exit(__doc__)
    finally:
        d.close()

if __name__ == '__main__':
    main()
