#!/usr/bin/env python3
"""Apply German's Profile to ACDC AM84B touchscreen on hidraw add (udev).
RAM writes only (vendor HID 0x63/0x64): no flash/firmware change."""
import os, sys, time, fcntl, struct, glob

IDX = 0x400003ac
CFG70 = 0x40000070
CFG88 = 0x40000088
LOG = "/var/log/acdc-turbo.log"

def HIDIOCGFEATURE(n): return (3 << 30) | (n << 16) | (ord('H') << 8) | 0x07
def HIDIOCSFEATURE(n): return (3 << 30) | (n << 16) | (ord('H') << 8) | 0x06

def log(msg):
    try:
        with open(LOG, "a") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass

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
    def close(self):
        try: os.close(self.fd)
        except Exception: pass

def apply(d):
    # timing / noise: entry 0 (fastest), noise-listen scan off
    cur = d.rd32(IDX); d.wr32(IDX, cur & 0x00ffffff)
    cur = d.rd32(CFG70); d.wr32(CFG70, cur & ~0x01000000)
    # tracker thresholds: jump, near, deadzone -> 0
    d.wr32(0x800032e0, 0); d.wr32(0x800032e4, 0); d.wr32(0x800032d8, 0)
    # smoothing: min taps 0, max taps 1, speed divisor 0
    w = d.rd32(CFG88)
    w = (w & 0x00ffffff) | (0 << 24)          # byte 0x8b = 0
    w = (w & 0xff00ffff) | (1 << 16)          # byte 0x8a = 1
    w = (w & 0xffff00ff) | (0 << 8)           # byte 0x89 = 0
    d.wr32(CFG88, w)
    # detection / debounce / points
    d.setu16(0x4000006b, 90); d.setu16(0x80003a96, 90)
    d.setu16(0x4000006d, 50)
    d.setbyte(0x4000006f, 1); d.setbyte(0x40000070, 2)
    d.setbyte(0x40000071, 10); d.setbyte(0x40000196, 10); d.setu16(0x80003a92, 10)

def verify(d):
    w = d.rd32(CFG88)
    vals = {
        "idx": (d.rd32(IDX) >> 24) & 0xff,
        "noise": (d.rd32(CFG70) >> 24) & 1,
        "jump": d.rd32(0x800032e0), "near": d.rd32(0x800032e4), "deadzone": d.rd32(0x800032d8),
        "mintaps": (w >> 8) & 0xff, "maxtaps": (w >> 16) & 0xff, "divisor": (w >> 24) & 0xff,
        "detect": d.getu16(0x4000006b), "detect_active": d.getu16(0x80003a96),
        "minpeak": d.getu16(0x4000006d), "down": d.getbyte(0x4000006f), "up": d.getbyte(0x40000070),
        "maxpts": d.getbyte(0x40000071), "maxpts_shadow": d.getbyte(0x40000196),
        "maxpts_active": d.getu16(0x80003a92),
    }
    want = {"idx": 0, "noise": 0, "jump": 0, "near": 0, "deadzone": 0,
            "mintaps": 0, "maxtaps": 1, "divisor": 0,
            "detect": 90, "detect_active": 90, "minpeak": 50, "down": 1, "up": 2,
            "maxpts": 10, "maxpts_shadow": 10, "maxpts_active": 10}
    return vals, want

def main():
    env = os.environ.get("DEVNAME")
    cands = [env] if env else sorted(glob.glob("/dev/hidraw*"))
    for path in cands:
        if not path or not is_acdc_touch(path):
            continue
        dev = None
        try:
            dev = Dev(path)
            orig = None
            for _ in range(50):
                orig = dev.rd32(IDX)
                if orig is not None: break
                time.sleep(0.1)
            if orig is None:
                log(f"{path}: vendor interface not responding")
                dev.close(); continue
            for attempt in range(3):
                apply(dev)
                time.sleep(0.25)
                vals, want = verify(dev)
                if vals == want:
                    log(f"{path}: applied German's Profile {vals} (orig idx={orig:#010x})")
                    dev.close(); return 0
            log(f"{path}: verify failed after retries {vals}")
            dev.close(); return 0
        except Exception as e:
            log(f"{path}: error {e}")
            if dev: dev.close()
    return 0

if __name__ == "__main__":
    sys.exit(main())
