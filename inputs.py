"""Send key presses and mouse input. Windows/macOS use PyAutoGUI.
Linux uses a virtual keyboard/mouse (uinput), which works on both Wayland and X11."""
import sys
import time

LINUX = sys.platform.startswith("linux")

if not LINUX:
    import pyautogui

    pyautogui.PAUSE = 0
    pyautogui.FAILSAFE = False  # otherwise a pointer in a screen corner blocks the remote

    def hotkey(*keys):
        pyautogui.hotkey(*keys)

    def write(text):
        pyautogui.write(text)

    def move(dx, dy):
        pyautogui.moveRel(dx, dy)

    def click(button):
        pyautogui.click(button=button)

    def hold(down):
        (pyautogui.mouseDown if down else pyautogui.mouseUp)()

    def scroll(notches):
        # Windows counts 120 units per wheel notch
        pyautogui.scroll(notches * (120 if sys.platform == "win32" else 1))

else:
    from evdev import UInput, ecodes as e

    NAMES = {
        "ctrl": "LEFTCTRL", "alt": "LEFTALT", "shift": "LEFTSHIFT", "esc": "ESC",
        "enter": "ENTER", "backspace": "BACKSPACE", "tab": "TAB", "space": "SPACE",
        "left": "LEFT", "right": "RIGHT", "up": "UP", "down": "DOWN",
        "pageup": "PAGEUP", "pagedown": "PAGEDOWN", "home": "HOME", "end": "END",
        "f5": "F5", "f11": "F11", "=": "EQUAL", "-": "MINUS",
        "playpause": "PLAYPAUSE", "nexttrack": "NEXTSONG", "prevtrack": "PREVIOUSSONG",
        "volumeup": "VOLUMEUP", "volumedown": "VOLUMEDOWN", "volumemute": "MUTE",
    }
    NAMES.update({c: c.upper() for c in "abcdefghijklmnopqrstuvwxyz0123456789"})

    # Typing assumes a US keyboard layout
    PLAIN = {" ": "SPACE", "\n": "ENTER", "-": "MINUS", "=": "EQUAL", "[": "LEFTBRACE",
             "]": "RIGHTBRACE", "\\": "BACKSLASH", ";": "SEMICOLON", "'": "APOSTROPHE",
             "`": "GRAVE", ",": "COMMA", ".": "DOT", "/": "SLASH"}
    SHIFTED = dict(zip('!@#$%^&*()_+{}|:"~<>?', "1234567890-=[]\\;'`,./"))

    def code(name):
        return getattr(e, "KEY_" + NAMES[name])

    buttons = {"left": e.BTN_LEFT, "right": e.BTN_RIGHT}
    keys_used = {code(n) for n in NAMES} | {getattr(e, "KEY_" + n) for n in PLAIN.values()}
    try:
        device = UInput({e.EV_KEY: sorted(keys_used) + list(buttons.values()),
                         e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL]},
                        name="laptop-remote")
    except Exception as error:
        sys.exit(f"Cannot create the virtual keyboard: {error}\n"
                 "Run  bash setup_ubuntu.sh  once, then reboot if this still appears.")
    time.sleep(1)  # give the desktop a moment to notice the new device

    def press(codes):
        for c in codes:
            device.write(e.EV_KEY, c, 1)
            device.syn()
            time.sleep(0.008)
        for c in reversed(codes):
            device.write(e.EV_KEY, c, 0)
            device.syn()
        time.sleep(0.008)

    def hotkey(*keys):
        press([code(k) for k in keys])

    def write(text):
        for ch in text:
            shift = ch in SHIFTED or (ch.isascii() and ch.isupper())
            base = SHIFTED.get(ch, ch.lower() if shift else ch)
            if base in PLAIN:
                key = getattr(e, "KEY_" + PLAIN[base])
            elif base in NAMES and len(base) == 1:
                key = code(base)
            else:
                continue  # skip characters a US keyboard cannot type
            press([e.KEY_LEFTSHIFT, key] if shift else [key])

    def move(dx, dy):
        device.write(e.EV_REL, e.REL_X, dx)
        device.write(e.EV_REL, e.REL_Y, dy)
        device.syn()

    def click(button):
        press([buttons[button]])

    def hold(down):
        device.write(e.EV_KEY, e.BTN_LEFT, 1 if down else 0)
        device.syn()

    def scroll(notches):
        device.write(e.EV_REL, e.REL_WHEEL, notches)
        device.syn()
