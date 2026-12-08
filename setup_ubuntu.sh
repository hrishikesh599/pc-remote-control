#!/usr/bin/env bash
# Run once on Ubuntu:  bash setup_ubuntu.sh
set -e
sudo apt update
sudo apt install -y python3-flask python3-evdev python3-qrcode python3-pil
# Let the logged-in user create a virtual keyboard/mouse
echo 'KERNEL=="uinput", SUBSYSTEM=="misc", TAG+="uaccess", OPTIONS+="static_node=uinput"' |
  sudo tee /etc/udev/rules.d/60-laptop-remote.rules >/dev/null
echo uinput | sudo tee /etc/modules-load.d/laptop-remote.conf >/dev/null
sudo modprobe uinput
sudo udevadm control --reload-rules
sudo udevadm trigger --subsystem-match=misc --sysname-match=uinput
echo "Done. Start with:  /usr/bin/python3 server.py"
