#!/bin/sh
set -e
if [ "$(id -u)" -ne 0 ]; then
  echo "Run as root: sudo ./install.sh" >&2
  exit 1
fi
HERE="$(cd "$(dirname "$0")" && pwd)"
install -m 0755 "$HERE/acdc-tune.py" /usr/local/bin/acdc-tune.py
ln -sf /usr/local/bin/acdc-tune.py /usr/local/bin/acdc-tune
install -m 0755 "$HERE/acdc-turbo.py" /usr/local/bin/acdc-turbo.py
install -m 0644 "$HERE/99-acdc-turbo.rules" /etc/udev/rules.d/99-acdc-turbo.rules
udevadm control --reload-rules
/usr/local/bin/acdc-turbo.py || true
echo "Installed. Log: /var/log/acdc-turbo.log"
echo "Menu: sudo acdc-tune.py"
