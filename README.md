# Laptop Remote

Control your laptop from your phone's browser. No app to install on the phone.

## Windows
Install Python 3.9+ from python.org, then double-click `run_windows.bat`.
If Windows Firewall asks, allow Python on Private networks.

## Ubuntu
Once:        `bash setup_ubuntu.sh`
Every time:  `/usr/bin/python3 server.py`
If you use the ufw firewall: `sudo ufw allow 5000/tcp`

The setup lets programs running under your login create a virtual keyboard and mouse.
To undo it: `sudo rm /etc/udev/rules.d/60-laptop-remote.rules /etc/modules-load.d/laptop-remote.conf` and reboot.

## Use it
1. Put phone and laptop on the same Wi-Fi (or connect the laptop to the phone's hotspot).
2. Open the address shown on the laptop and enter the PIN.
3. On the Slides tab pick your app. Click the presentation window on the laptop so it gets the keys.

## Extras
- Screen preview (Slides tab): refreshes about once a second. Works on Windows and Ubuntu X11, not Ubuntu Wayland.
  With a projector in "extend" mode it shows only the main screen.
- Speaker notes: kept on the phone; they do not change with the slides.
- Pen: choose PowerPoint, start the show, tap Pen, then turn on Draw mode in Touchpad.
- Send file (Media tab): saved to Downloads/LaptopRemote.

## Notes
- Keys go to whichever window is active.
- Typing from the phone supports English (US keyboard layout).
- Traffic is plain HTTP. Use only on a network you trust, and stop the server when done.
