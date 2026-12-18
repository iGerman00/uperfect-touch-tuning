# UPERFECT UTouch E6 Pro (ACDC AM84B) touchscreen 112Hz + German's Profile

Linux tooling for the `ACDC Co., Ltd. ACDC Touch Input Device` (`32d7:0010`, firmware `AM-084B_FW`) touchscreen controller. Tested on the **UPERFECT UTouch E6 Pro** (my unit). Other ACDC AM84B based panels or monitors might work, but that is untested.

The stock firmware (Mar 20 2025 build) polls at about 58 Hz with heavy tracking smoothing and a movement deadzone. This package uses the controller's HID memory read/write backdoor to raise the scan rate to about 111.9 Hz and optionally applies "German's Profile" for raw, low-latency pointer tracking.

Nothing is flashed. All changes are RAM writes and reset on power cycle. The udev rule reapplies the profile when the touchscreen is connected.

## Results measured on the test unit

| Configuration | Report rate | Median gap |
|---|---|---|
| Factory (timing profile 4, noise scan on) | 58.1 Hz | 17.00 ms |
| Noise-listen scan off (cfg 0x73 = 0) | 62.2 Hz | 16.00 ms |
| Timing profile 0 (fastest table entry) | 100.1 Hz | 10.00 ms |
| Both (German's Profile) | 111.9 Hz | 9.00 ms |

Full-panel coordinates and multi-touch (up to 10 contacts) were verified at the fast rate.

## Files

- `acdc-tune.py`: interactive text tuner and CLI for live RAM settings.
- `acdc-turbo.py`: udev helper that applies German's Profile on hidraw add.
- `99-acdc-turbo.rules`: udev rule (matches USB VID 32d7, PID 0010).
- `acdc_config_map.md`: reverse-engineered config block and timing table map.
- `install.sh`: copies the above into `/usr/local/bin` and `/etc/udev/rules.d`.
- `LICENSE`: MIT.

## Install

```sh
sudo ./install.sh
```

or manually:

```sh
sudo install -m 0755 acdc-tune.py /usr/local/bin/acdc-tune.py
sudo ln -sf /usr/local/bin/acdc-tune.py /usr/local/bin/acdc-tune
sudo install -m 0755 acdc-turbo.py /usr/local/bin/acdc-turbo.py
sudo install -m 0644 99-acdc-turbo.rules /etc/udev/rules.d/99-acdc-turbo.rules
sudo udevadm control --reload-rules
sudo /usr/local/bin/acdc-turbo.py
```

Check `/var/log/acdc-turbo.log` for `applied German's Profile`.

## German's Profile

- Timing profile index: `0` (fastest AFE timing entry, ~106 us/slot instead of ~198 us/slot)
- Noise-listen scan: `off` (cfg 0x73 = 0, removes ~1.07 ms synchronous 3-channel scan)
- Movement thresholds: jump `0`, slow/near `0`, stability deadzone `0`
- Smoothing: min taps `0`, max taps `1`, speed divisor `0` (speed-adaptive smoothing effectively disabled)
- Detection threshold: `90` (factory)
- Min peak amplitude: `50` (lowered from 105; 10 was tried but too noisy for reliable use)
- Touch-down debounce: `1` frame, touch-up debounce: `2` frames
- Max touch points: `10`

The profile is applied live by `acdc-tune.py preset german` and automatically on device add by the udev helper.

## Tuner usage

```sh
sudo acdc-tune.py                 # interactive menu
sudo acdc-tune.py list            # show current values
sudo acdc-tune.py preset german   # apply German's Profile
sudo acdc-tune.py preset turbo    # only timing index 0 + noise scan off
sudo acdc-tune.py preset factory  # factory defaults (returns to ~58 Hz)
sudo acdc-tune.py set deadzone 0.5
sudo acdc-tune.py set minpeak 50
sudo acdc-tune.py set detect 90
```

Menu items:

- [1] Timing profile index 0..6 (0 fastest, 4 factory)
- [2] Noise-listen scan on/off
- [3] Jump/move threshold (units)
- [4] Slow/near threshold (units)
- [5] Stability deadzone (units)
- [6] Min smoothing taps 0..8
- [7] Max smoothing taps 1..8
- [8] Speed divisor 0..100 (0 disables speed-adaptive smoothing)
- [9] Detection threshold 1..1000
- [10] Min peak amplitude 1..1000
- [11] Touch-down debounce 0..10 frames
- [12] Touch-up debounce 0..10 frames
- [13] Max touch points 1..10
- [r] Factory defaults, [t] turbo preset, [g] German's Profile

## How it works (short version)

The firmware exposes an undocumented HID vendor tunnel: output report `0x63` sets a target address/length and feature report `0x64` reads or writes up to 60 bytes of RAM/MMIO. There is no flash programming via this path; flash writes are ignored.

At boot the controller copies flash `0x20007c00` into RAM `0x40000000`. The scan timing profile is selected by a byte in a runtime struct at `0x400003af`; factory config `cfg[0x7b]=2`, `cfg[0x7c]=44` picks table entry 4 at flash `0x20008110 + 4*0x4c` (198 us burst). Setting the index to 0 selects entry 0 (106 us burst), cutting frame time from ~17.24 ms to ~10.0 ms. Clearing config byte `0x73` skips the synchronous noise-listen scan (~1.07 ms) for ~8.93 ms frames.

Tracker thresholds live in derived globals `0x800032e0` (jump), `0x800032e4` (slow/near), `0x800032d8` (stability), with smoothing config bytes `0x40000089..0x8b` and detection config `0x4000006b/0x6d/0x6f/0x70/0x71`. The tuner writes both config fields and latched runtime globals where needed.

See `acdc_config_map.md` for the full config block map.

## Safety and caveats

- Only run this on the ACDC 32d7:0010 AM84B touch interface. The scripts check the USB ID and the touch HID interface (`/input0`).
- RAM only; a power cycle restores factory behavior. If the udev rule is installed it will reapply German's Profile at the next add event.
- `minpeak` 50 was chosen for stability. `10` also worked on the test unit but is more prone to phantom touches from chargers/noise; raise it if you see ghost touch.
- UART mode commands `0xa0/0xa1` can force a 60 Hz rate cap unless `cfg[0x13b] == 0`; avoid that mode.
- This was reverse engineered for the AM-084B firmware built Mar 20 2025. Other panels/firmware revisions may use different offsets. Do not flash random Hanasis `.fw` files.
- No warranty; use at your own risk.

## AI disclosure

Most of this work was performed autonomously by an AI agent (Hermes Agent) with human supervision, testing, and guidance from German (iGerman00). The reverse engineering, firmware analysis, scripts, and documentation were produced iteratively by the agent while the human ran tests on the real hardware, verified behavior, and made the final calls on what to keep.

## License

MIT. See `LICENSE`.

## Uninstall

```sh
sudo rm -f /usr/local/bin/acdc-tune.py /usr/local/bin/acdc-tune /usr/local/bin/acdc-turbo.py
sudo rm -f /etc/udev/rules.d/99-acdc-turbo.rules
sudo udevadm control --reload-rules
```

Unplug/replug both USB cables to clear the RAM changes.
