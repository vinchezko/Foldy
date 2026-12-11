"""Per-folder shortcut icons, .lnk creation, taskbar pinning and the native folder picker."""
import hashlib, os, sys, time, traceback
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QWidget
from . import iconstyle
from .settings import log
from .winutil import data_dir, docs_path, pinned_dir, shortcut_cmd


def folder_id(folder):
    return hashlib.md5(os.path.normpath(folder).lower().encode()).hexdigest()[:10]


_SAVED = object()


def icons_dir():
    return os.path.join(data_dir(), "Icons")


def stack_style(fid):
    """The saved icon style of a stack (see iconstyle.py), or None for the automatic look."""
    return iconstyle.get(icons_dir(), fid)


def purge_icons(fid, keep=None):
    """Delete a stack's .ico files (every version of it), except the one called `keep`."""
    d = icons_dir()
    try:
        names = os.listdir(d)
    except OSError:
        return
    for n in names:
        low = n.lower()
        if low.endswith(".ico") and (low == fid + ".ico" or low.startswith(fid + "-")) and os.path.join(d, n) != keep:
            try:
                os.remove(os.path.join(d, n))
            except OSError:
                pass


def make_icon(folder, fid, style=_SAVED, tag=""):
    """Per-folder .ico: a folder with the stack's colour / texture and its lettering (by default a hue from the path hash
    and the folder's first letter). `tag` makes a new file name, because Windows keeps showing an icon it has cached under
    the old name."""
    if style is _SAVED:
        style = stack_style(fid)
    name = os.path.basename(folder.rstrip("\\/")) or folder
    path = os.path.join(icons_dir(), fid + tag + ".ico")
    with open(path, "wb") as fh:
        fh.write(iconstyle.ico_bytes(iconstyle.folder_image(name, fid, style)))
    return path


def _new_link():
    import pythoncom
    from win32com.shell import shell
    return pythoncom.CoCreateInstance(shell.CLSID_ShellLink, None, pythoncom.CLSCTX_INPROC_SERVER, shell.IID_IShellLink)


def lnk_desc(path):
    try:
        import pythoncom
        l = _new_link()
        l.QueryInterface(pythoncom.IID_IPersistFile).Load(path)
        return l.GetDescription(1024)
    except Exception:
        return None


def set_link_icon(folder, icon_path):
    """Point every shortcut of a stack (Documents\\Foldy and its pinned taskbar copy) at a new icon file. Needs COM on this
    thread. Returns (shortcuts changed, how many of those are taskbar pins)."""
    import pythoncom
    want = "Foldy stack: " + folder
    changed = pins = 0
    for d, is_pin in ((docs_path(), False), (pinned_dir(), True)):
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            path = os.path.join(d, f)
            if not f.lower().endswith(".lnk") or (lnk_desc(path) or "").strip() != want:
                continue
            try:
                link = _new_link()
                pf = link.QueryInterface(pythoncom.IID_IPersistFile)
                pf.Load(path, 2)
                link.SetIconLocation(icon_path, 0)
                pf.Save(path, 0)
                changed += 1
                pins += is_pin
            except Exception:
                log(f"icon: could not update {path}\n" + traceback.format_exc())
    return changed, pins


def migrate_shortcut(path, fast):
    """Older shortcuts ran the big one-file exe (slow start). Point them at the fast launcher, keeping their taskbar ID."""
    import pythoncom
    link = _new_link()
    pf = link.QueryInterface(pythoncom.IID_IPersistFile)
    pf.Load(path, 2)
    target = link.GetPath(0)[0]
    if target.lower().endswith("foldy.exe") and os.path.exists(fast):
        link.SetPath(fast)
        link.SetWorkingDirectory(os.path.dirname(fast))
        pf.Save(path, 0)


def make_shortcut(folder, icon_path):
    """Shortcut in Documents\\Foldy with its own AppUserModelID, so every folder is its own taskbar button."""
    import pythoncom
    from win32com.propsys import propsys, pscon
    fid = folder_id(folder)
    arg = folder + "\\" if folder.endswith("\\") else folder                   # keep drive roots quote-safe
    exe, args = shortcut_cmd(f'--folder "{arg}"')
    base = os.path.basename(folder.rstrip("\\/")) or folder.replace(":", "").replace("\\", "")
    desc = f"Foldy stack: {folder}"
    path = os.path.join(data_dir(), f"{base}.lnk")
    if os.path.exists(path) and lnk_desc(path) != desc:                        # same name, different folder
        path = os.path.join(data_dir(), f"{base} ({fid[:4]}).lnk")
    link = _new_link()
    link.SetPath(exe); link.SetArguments(args); link.SetWorkingDirectory(os.path.dirname(exe))
    link.SetIconLocation(icon_path, 0); link.SetDescription(desc)
    store = link.QueryInterface(propsys.IID_IPropertyStore)
    store.SetValue(pscon.PKEY_AppUserModel_ID, propsys.PROPVARIANTType("Foldy." + fid))
    store.Commit()
    link.QueryInterface(pythoncom.IID_IPersistFile).Save(path, 0)
    return path


def pin_to_taskbar(lnk):
    """Windows has no public pin API. Delegate to Explorer's own 'Pin to taskbar' handler through a temporary verb
    (Windows 10 1809+ and most Windows 11 builds), then fall back to the classic verb if one exists.
    Success is verified by the pin appearing in User Pinned\\TaskBar. Runs on a worker thread, never blocks the UI."""
    import pythoncom, winreg
    from win32com.client import Dispatch
    pinned = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar",
                          os.path.basename(lnk))
    if os.path.exists(pinned):
        return True
    if getattr(sys, "getwindowsversion", None) and sys.getwindowsversion().build >= 22000:
        return False                     # Windows 11 blocks every app-side pin route: skip the wait, open the shortcuts folder

    def wait(sec):
        end = time.time() + sec
        while time.time() < end:
            if os.path.exists(pinned):
                return True
            pythoncom.PumpWaitingMessages(); time.sleep(0.04)
        return os.path.exists(pinned)

    try:
        item = Dispatch("Shell.Application").NameSpace(os.path.dirname(lnk)).ParseName(os.path.basename(lnk))
    except Exception:
        log("pin: Shell.Application failed\n" + traceback.format_exc())
        return False
    kp = r"Software\Classes\*\shell\taskbarpin"
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, kp) as k:
            winreg.SetValueEx(k, "ExplorerCommandHandler", 0, winreg.REG_SZ, "{90AA3A4E-1CBA-4233-B8BB-535773D48449}")
        item.InvokeVerb("taskbarpin")
        if wait(2.5):
            return True
    except Exception:
        log("pin: handler route failed\n" + traceback.format_exc())
    finally:
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, kp)
        except OSError:
            pass
    try:
        verbs = item.Verbs()
        for n in range(verbs.Count):
            name = verbs.Item(n).Name.replace("&", "").lower()
            if "pin" in name and "taskbar" in name and "unpin" not in name:
                verbs.Item(n).DoIt()
                if wait(1.5):
                    return True
    except Exception:
        pass
    return False


def move_shortcut_folder(old, new):
    """Move the stacks' shortcuts and icons from `old` to `new`, and point every Foldy shortcut (the taskbar's own copies
    too) at the moved icons. Only Foldy's own files move. Smart stacks keep their rule folder where it is, because its path
    is what the taskbar button opens. Needs COM on this thread. Returns how many shortcuts were moved."""
    import pythoncom, shutil
    new_icons, old_icons = os.path.join(new, "Icons"), os.path.join(old, "Icons")
    os.makedirs(new_icons, exist_ok=True)
    moved = 0
    for f in (os.listdir(old) if os.path.isdir(old) else []):
        src = os.path.join(old, f)
        if f.lower().endswith(".lnk") and (lnk_desc(src) or "").startswith("Foldy stack:"):
            dst = os.path.join(new, f)
            if os.path.exists(dst):
                dst = os.path.join(new, f"{f[:-4]} ({folder_id(src)[:4]}).lnk")
            shutil.move(src, dst)
            moved += 1
    if os.path.isdir(old_icons) and os.path.normcase(old_icons) != os.path.normcase(new_icons):
        for f in os.listdir(old_icons):
            os.replace(os.path.join(old_icons, f), os.path.join(new_icons, f))
        try:
            os.rmdir(old_icons)
        except OSError:
            pass
    prefix = os.path.normcase(old_icons) + os.sep
    for d in (new, pinned_dir()):
        for f in (os.listdir(d) if os.path.isdir(d) else []):
            path = os.path.join(d, f)
            if not f.lower().endswith(".lnk") or not (lnk_desc(path) or "").startswith("Foldy stack:"):
                continue
            try:
                link = _new_link()
                pf = link.QueryInterface(pythoncom.IID_IPersistFile)
                pf.Load(path, 2)
                ico, idx = link.GetIconLocation(1024)
                if os.path.normcase(ico).startswith(prefix):
                    link.SetIconLocation(os.path.join(new_icons, ico[len(prefix):]), idx)
                    pf.Save(path, 0)
            except Exception:
                log(f"move: could not re-point the icon of {path}", exc=True)
    try:
        os.rmdir(old)                                               # only if nothing else is left in it
    except OSError:
        pass
    return moved


def pick_folder():
    """Native folder picker on the main thread -> (path, error). Owned by an invisible always-on-top window so it can
    never open behind other apps. It is NOT a Qt-modal dialog, so the fan keeps working while it is open."""
    owner = None
    try:
        import pythoncom
        from win32com.shell import shell, shellcon
        if not (hasattr(shell, "CLSID_FileOpenDialog") and hasattr(shell, "IID_IFileOpenDialog")):
            return "", "this pywin32 has no IFileOpenDialog (Qt's own folder dialog is used instead; harmless)"
        owner = QWidget(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        c = QApplication.primaryScreen().geometry().center()
        owner.setGeometry(c.x(), c.y(), 1, 1)
        owner.setWindowOpacity(0.01)
        owner.show()
        hwnd = int(owner.winId())
        try:
            import ctypes
            ctypes.windll.user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
        except Exception:
            pass
        fod = pythoncom.CoCreateInstance(shell.CLSID_FileOpenDialog, None, pythoncom.CLSCTX_INPROC_SERVER,
                                         shell.IID_IFileOpenDialog)
        fod.SetOptions(fod.GetOptions() | shellcon.FOS_PICKFOLDERS | shellcon.FOS_FORCEFILESYSTEM)
        fod.SetTitle("Pick a folder to pin to the taskbar")
        fod.Show(hwnd)
        return fod.GetResult().GetDisplayName(shellcon.SIGDN_FILESYSPATH), None
    except Exception as ex:
        if ex.args and ex.args[0] == -2147023673:                   # HRESULT 0x800704C7: user cancelled
            return "", None
        return "", repr(ex)
    finally:
        if owner is not None:
            owner.close()


def warm_imports():
    """Import the slow COM modules in the background at startup so the first 'Add folder' is instant."""
    try:
        import win32com.client, win32com.shell.shell, win32com.propsys.propsys  # noqa: F401
    except Exception:
        pass
