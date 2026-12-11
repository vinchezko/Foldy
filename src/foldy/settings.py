"""Persistent user settings, runtime flags and the log file."""
import json, os, time


RUNTIME = {"uninstalling": False}               # set while uninstalling so nothing re-creates what we just deleted


DEFAULTS = {"density": 1.0, "speed": 1.0, "glass": 0.9, "magnify": 0.45, "curve": 0.75,
            "maxvis": 14, "sort": "newest", "labels": True, "natural": False, "subfolders": True, "autoupdate": True,
            "dropmode": "smart", "thumbs": True, "typefilter": True,
            "theme": "auto", "layout": "auto", "grid_at": 16, "shortcuts_dir": ""}      # shortcuts_dir "" = Documents\\Foldy


S = dict(DEFAULTS)                             # live settings


def settings_file():
    return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Foldy", "settings.json")


def load_settings():
    try:
        with open(settings_file(), encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return
    except Exception:
        log("settings.json unreadable, using defaults", exc=True)
        return
    for k, v in d.items():
        if k in DEFAULTS:
            try:
                S[k] = type(DEFAULTS[k])(v)
            except Exception:
                pass


def save_settings():
    if RUNTIME["uninstalling"]:
        return
    try:
        os.makedirs(os.path.dirname(settings_file()), exist_ok=True)
        with open(settings_file(), "w", encoding="utf-8") as f:
            json.dump(S, f, indent=1)
    except OSError:
        pass


def log(msg, exc=False):
    """Append to %APPDATA%\\Foldy\\foldy.log so failures are never silent. exc=True adds the current traceback."""
    if RUNTIME["uninstalling"]:
        return
    if exc:
        import traceback
        msg += "\n" + traceback.format_exc().rstrip()
    try:
        p = os.path.join(os.path.dirname(settings_file()), "foldy.log")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            if os.path.getsize(p) > 400_000:                        # keep the last ~400 KB (plus one older copy), never more
                os.replace(p, p + ".1")
        except OSError:
            pass
        with open(p, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + msg + "\n")
    except OSError:
        pass
