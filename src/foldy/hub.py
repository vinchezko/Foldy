"""The resident app: tray icon, IPC server, fan control, add/pin flow and uninstall flow."""
import json, os, re, shutil, subprocess, sys, threading, time, traceback
from PyQt6.QtCore import QObject, QTimer, QUrl, Qt, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import QApplication, QFileDialog, QFileIconProvider, QMenu, QSystemTrayIcon
from . import dropzone, iconstyle, render, thumbs, updater
from .constants import APP, AUTHOR, DETACHED, FEEDBACK_URL, GITHUB, INSTALL_DIR, NO_WINDOW, PIPE, VERSION
from .dragwatch import DragWatch
from .fan import FanOverlay
from .render import _label_cache, entries_for, glass_label, icon_pixmap
from .settings import RUNTIME, S, load_settings, log, save_settings, settings_file
from .styles import themed
from .shortcuts import (folder_id, icons_dir, lnk_desc, make_icon, make_shortcut, migrate_shortcut, move_shortcut_folder,
                        pick_folder, pin_to_taskbar, purge_icons, set_link_icon, stack_style, warm_imports)
from .winutil import (_BTN_CACHE, asset, bar_loc, bring_to_front, data_dir, default_shortcuts_dir, docs_path, enum_taskbar_buttons, key_down, locate_button,
                      open_path, pick_button, pinned_dir, set_autostart, start_click_tracker, taskbar_rect)


def restart_explorer():
    """Windows only forgets a removed pin (or notices a changed pin icon) when Explorer restarts. Blocks: run it on a worker."""
    subprocess.run(["taskkill", "/f", "/im", "explorer.exe"], creationflags=NO_WINDOW, capture_output=True)
    for _ in range(40):
        time.sleep(0.15)
        out = subprocess.run(["tasklist", "/fi", "imagename eq explorer.exe", "/nh"], creationflags=NO_WINDOW,
                             capture_output=True, text=True).stdout
        if "explorer.exe" in out.lower():
            break
    else:
        subprocess.Popen(["explorer.exe"], creationflags=NO_WINDOW)


class Bridge(QObject):
    done = pyqtSignal(str, str, bool, str)       # folder, shortcut, pinned?, error
    stacks = pyqtSignal(list)                    # folders of the pinned stacks
    checked = pyqtSignal(bool, dict, bool)       # update check finished: reached GitHub?, newest release, asked by the user?
    removed = pyqtSignal(str, int)               # a stack was removed: folder, how many taskbar buttons went with it
    dropped = pyqtSignal(str, str, int, str)     # files dropped on a button: verb, folder, how many were done, error
    listed = pyqtSignal(str)                     # a stack's folder was listed in the background and is ready to be warmed
    styled = pyqtSignal(str, int, bool, str)     # a stack's icon was restyled: folder, taskbar pins changed, taskbar refreshed?, error
    moved = pyqtSignal(str, int, str)            # the shortcuts folder moved: new setting, shortcuts moved, error


class Hub:
    def __init__(self, server, first_run):
        self.overlay = FanOverlay()
        self.overlay.on_drop = lambda dest, paths, mods: self.drop_files(dest, paths, mods)
        self.drop_fan = FanOverlay()                                         # opens when a dragged file rests on a pinned button
        self.drop_fan.drop_mode = True
        self.drop_fan.on_drop = self.overlay.on_drop
        self.overlay.on_note = self.drop_fan.on_note = lambda text: self.note(text)
        self.server, self.first_run = server, first_run
        self.settings_win, self.picking, self.smart_win = None, False, None
        self.confirm_win = self.progress_win = None
        self.bridge = Bridge()
        self.bridge.done.connect(self.on_done)
        self.bridge.moved.connect(self.on_moved)
        self.bridge.stacks.connect(self.on_stacks)
        self.bridge.checked.connect(self.on_checked)
        self.bridge.dropped.connect(self.on_dropped)
        self.bridge.removed.connect(self.on_removed)
        self.bridge.styled.connect(self.on_styled)
        self.bridge.listed.connect(self._warm_items)
        self.update_info, self.update_prompt, self.update_win = None, None, None
        self._checking = False
        self._stacks, self._warm_queue = [], []
        self.warm_timer = QTimer(singleShot=True, interval=900)
        self.warm_timer.timeout.connect(self.rewarm)
        server.newConnection.connect(self.on_connect)
        self.save_timer = QTimer(singleShot=True, interval=300)
        self.save_timer.timeout.connect(save_settings)

        self.tray = QSystemTrayIcon(QIcon(asset("foldy.png")))
        m = QMenu()
        m.setWindowFlags(m.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        m.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        m.setStyleSheet(themed("""
            QMenu{background:rgba(40,41,46,245);border:1px solid rgba(255,255,255,40);border-radius:10px;padding:6px;}
            QMenu::item{color:#f2f2f4;padding:8px 26px 8px 16px;border-radius:6px;font:13px 'Segoe UI Variable Text','Segoe UI';}
            QMenu::item:selected{background:rgba(255,255,255,28);}
            QMenu::separator{height:1px;background:rgba(255,255,255,30);margin:5px 8px;}"""))
        self.act_update = m.addAction("", self.begin_update)             # appears only when an update is waiting
        self.act_update.setVisible(False)
        m.addAction("Settings…", self.open_settings)
        m.addAction("Add folder & pin to taskbar…", self.add_folder)
        m.addAction("Add smart stack…", self.add_smart)
        m.addAction("Open shortcuts folder", lambda: open_path(data_dir()))
        m.addAction("Copy diagnostics", self.copy_diagnostics)
        m.addAction("Send feedback…", lambda: QDesktopServices.openUrl(QUrl(FEEDBACK_URL)))
        m.addSeparator()
        m.addAction(f"by {AUTHOR}", lambda: QDesktopServices.openUrl(QUrl(GITHUB)))
        m.addAction("Quit Foldy", QApplication.quit)
        self.menu = m
        self.tray.setContextMenu(m); self.tray.setToolTip(f"Foldy · by {AUTHOR}")
        self.tray.activated.connect(self.on_tray)                            # one click is enough
        self.tray.show()
        QTimer.singleShot(1000, self.prebuild_settings)                      # build the window ahead of time: the first click is instant
        icon_pixmap(data_dir(), True, wait=True)                     # warm the folder-icon cache (the one lookup that waits)
        threading.Thread(target=warm_imports, daemon=True).start()
        threading.Thread(target=self._scan_stacks, daemon=True).start()
        threading.Thread(target=updater.cleanup_downloads, daemon=True).start()
        self.seed_timer = QTimer(interval=15000)
        self.seed_timer.timeout.connect(self.seed_buttons)
        self.seed_timer.start()
        QTimer.singleShot(5000, self.seed_buttons)
        self.smart_timer = QTimer(interval=20000)                           # smart stacks re-scan quietly, so opening one is instant
        self.smart_timer.timeout.connect(self.refresh_smart_stacks)
        self.smart_timer.start()
        self.dragwatch = DragWatch(self)                                     # drag a file over a pinned button -> its fan opens
        self.update_timer = QTimer(interval=6 * 3600 * 1000)               # look for a new version every 6 hours
        self.update_timer.timeout.connect(self.auto_check)
        self.update_timer.start()
        QTimer.singleShot(8000, self.auto_check)                            # ...and once shortly after start-up

    def status(self, text):
        if self.settings_win is not None:
            self.settings_win.set_status(text)

    def note(self, text):
        self.tray.showMessage(APP, text, QSystemTrayIcon.MessageIcon.Information, 5000)

    # ---- IPC
    def on_connect(self):
        s = self.server.nextPendingConnection()
        s.readyRead.connect(lambda s=s: self.on_data(s))
        s.disconnected.connect(s.deleteLater)

    def on_data(self, s):
        for line in bytes(s.readAll()).splitlines():
            try:
                self.handle(json.loads(line))
            except Exception:
                log(f"ipc: could not handle {line[:200]!r}", exc=True)

    def handle(self, msg):
        cmd = msg.get("cmd")
        if cmd == "quit":
            return QApplication.quit()
        if cmd == "settings":
            return self.open_settings()
        if cmd == "uninstall":
            return self.open_uninstall()
        if cmd == "add":
            return self.add_folder()
        if cmd == "smart":
            return self.add_smart()
        if cmd == "pin":                                             # Explorer right-click: Pin as Foldy stack
            d = os.path.normpath(msg.get("folder") or "")
            if not os.path.isdir(d):
                return self.note(f"“{d}” is not a folder.")
            if folder_id(d) in self.stack_ids():
                return self.note(f"“{os.path.basename(d.rstrip(chr(92) + '/')) or d}” is already a stack.")
            self.first_run = False
            return self.pin_folder(d)
        if cmd == "home":
            return self.add_folder() if self.first_run else self.open_settings()
        f = msg.get("folder")
        if not f or not os.path.isdir(f):
            return
        if msg.get("drop"):                                          # files were dropped onto this stack's taskbar button
            return self.drop_files(f, msg["drop"], int(msg.get("mods") or 0))
        ov = self.overlay
        if folder_id(f) not in self.stack_ids():                     # clicking its button proves it is a stack: drag-in must know it too
            self._stacks.append(f)
            log(f"stack learned from a click: {f}")
        if ov.is_open and ov.root == f:                              # pressing the button again closes it, even inside a sub-folder
            ov.close_fan()
        else:
            name = os.path.basename(f.rstrip("\\/")) or f
            loc = locate_button(msg.get("px"), msg.get("py"), "Foldy." + folder_id(f), name)
            log(f"open: {name}; button located exactly={loc.get('exact')}")
            ov.open_fan(f, loc)

    def copy_diagnostics(self):
        """Put the end of foldy.log on the clipboard, ready to paste into a bug report."""
        try:
            with open(os.path.join(os.path.dirname(settings_file()), "foldy.log"), encoding="utf-8", errors="replace") as f:
                text = "".join(f.readlines()[-80:])
        except OSError:
            text = "(no log yet)"
        QApplication.clipboard().setText(f"Foldy {VERSION}\n" + text)
        self.note("Diagnostics copied. Paste them into the chat.")

    def seed_buttons(self):
        """Remember where every Foldy button sits on the taskbar, so a dragged file reaching one opens its fan at once."""
        try:
            if not self._stacks or self.overlay.is_open or self.drop_fan.is_open or key_down(0x01):
                return
            tb = taskbar_rect()
            if not tb:
                if not getattr(self, "_seed_warned", False):
                    self._seed_warned = True
                    log("seed: no taskbar found")
                return
            buttons = enum_taskbar_buttons(tb)
            if not buttons:
                if not getattr(self, "_seed_warned2", False):
                    self._seed_warned2 = True
                    log("seed: UI Automation returned no taskbar buttons")
                return
            n = 0
            for fid, f in self.stack_ids().items():
                r = pick_button(buttons, "Foldy." + fid, os.path.basename(f.rstrip("\\/")).lower())
                if r:
                    _BTN_CACHE["foldy." + fid] = r
                    n += 1
            if not getattr(self, "_seed_logged", False):
                self._seed_logged = True
                log(f"seed: found {n} of {len(self._stacks)} Foldy buttons on the taskbar")
        except Exception:
            log(traceback.format_exc())

    def stack_ids(self):
        return {folder_id(f): f for f in self._stacks}

    # ---- files dropped onto a pinned button: move or copy them into that folder
    def drop_files(self, folder, files, mods):
        files = [p for p in files if isinstance(p, str) and os.path.exists(p)]
        if not files:
            return
        if render.smart_spec(folder):
            return self.note("A smart stack only shows files from other folders, so it can't receive files.")
        verb = dropzone.choose_verb(files, folder, S["dropmode"], mods)
        items = dropzone.usable(files, folder, verb)
        if not items:
            name = os.path.basename(folder.rstrip("\\/")) or folder
            return self.note(f"Already in “{name}”. Hold Ctrl to copy a duplicate.")
        threading.Thread(target=self._drop_worker, args=(folder, items, verb), daemon=True).start()

    def _drop_worker(self, folder, items, verb):
        done, err = 0, ""
        try:
            import pythoncom
            pythoncom.CoInitialize()
            try:
                done, err = dropzone.transfer(items, folder, verb)
            finally:
                pythoncom.CoUninitialize()
        except Exception:
            log(traceback.format_exc())
            err = traceback.format_exc().strip().splitlines()[-1]
        self.bridge.dropped.emit(verb, folder, done, err)

    def on_dropped(self, verb, folder, done, err):
        render._entries_cache.pop(folder, None)                      # the folder changed: its fan must be listed again
        self.warm_timer.start()
        if done or err:
            self.note(dropzone.describe(verb, done, folder, err))

    # ---- settings
    def on_tray(self, reason):
        R = QSystemTrayIcon.ActivationReason
        if reason in (R.Trigger, R.DoubleClick):                     # a single click opens; a double click must not toggle it away
            self.open_settings()

    def prebuild_settings(self):
        if self.settings_win is None and not RUNTIME["uninstalling"]:
            from .settings_window import SettingsWindow                # loaded on first open: a faster start-up
            self.settings_win = SettingsWindow(self)                 # non-modal: a modal window would block the fan
            if self.update_info:
                self.settings_win.set_update(self.update_info)

    def open_settings(self):
        self.prebuild_settings()
        w = self.settings_win
        w.sync()
        if w.isMinimized():
            w.showNormal()
        w.show(); w.raise_(); w.activateWindow()
        bring_to_front(w)                                            # Windows ignores activateWindow() from a tray app

    def settings_changed(self):
        _label_cache.clear()
        self.overlay.hide_now()
        self.drop_fan.hide_now()
        self.save_timer.start()
        self.warm_timer.start()

    def preview(self):
        folder = os.path.join(os.path.expanduser("~"), "Documents")
        loc = bar_loc()
        tb = loc.get("tb")
        side = loc.get("edge") in ("left", "right") and tb
        cx = (tb[0] + tb[2]) / 2 if side else QApplication.primaryScreen().geometry().center().x()
        if self.overlay.is_open:
            self.overlay.close_fan()
        else:
            self.overlay.open_fan(folder, {"cx": cx, "cy": None, "exact": False, **loc})

    # ---- speed: pre-load icons/labels for every pinned stack, and move old shortcuts onto the fast launcher
    def _scan_stacks(self):
        folders = []
        try:
            import pythoncom
            pythoncom.CoInitialize()
            try:
                fast = os.path.join(INSTALL_DIR, "launcher", "fsl.exe")
                for d in (docs_path(), pinned_dir()):
                    if not os.path.isdir(d):
                        continue
                    for f in os.listdir(d):
                        if not f.lower().endswith(".lnk"):
                            continue
                        path = os.path.join(d, f)
                        desc = lnk_desc(path) or ""
                        if desc.startswith("Foldy stack:"):
                            folders.append(desc.split(":", 1)[1].strip())
                            try:
                                migrate_shortcut(path, fast)
                            except Exception:
                                log(f"migrate: {path}", exc=True)
            finally:
                pythoncom.CoUninitialize()
        except Exception:
            log(traceback.format_exc())
        self.bridge.stacks.emit(sorted(set(folders)))

    def on_stacks(self, folders):
        self._stacks = list(folders)
        self.rewarm()
        if self.settings_win is not None:
            self.settings_win.refresh_stacks()

    def rewarm(self):
        self._warm_queue = list(self._stacks)
        QTimer.singleShot(300, self._warm_next)

    def _warm_next(self):
        if not self._warm_queue or RUNTIME["uninstalling"]:
            return
        folder = self._warm_queue.pop()
        if render.smart_spec(folder):                                # (these scan other folders: never on the GUI thread)
            threading.Thread(target=render.refresh_smart, args=(folder,), daemon=True).start()
            return QTimer.singleShot(60, self._warm_next)
        threading.Thread(target=self._list_worker, args=(folder,), daemon=True).start()   # reading a big folder never blocks the GUI

    def _list_worker(self, folder):
        try:
            entries_for(folder, S["sort"])                           # (fills the cache; the folder may hold thousands of files)
        except Exception:
            log(f"list: {folder}", exc=True)
        self.bridge.listed.emit(folder)

    def _warm_items(self, folder):
        try:
            dpr = QApplication.primaryScreen().devicePixelRatio()
            for mt, name, path, isd in entries_for(folder, S["sort"])[:int(S["maxvis"])]:   # (cached by now: instant)
                icon_pixmap(path, isd)                               # exact icons load on their own thread
                if thumbs.wants(path, isd):
                    thumbs.get().fetch(path, mt, dpr, False)         # thumbnails too: ready before the fan is opened
                glass_label(name, dpr)
            glass_label("Open in Explorer  ↗", dpr)
        except Exception:
            log("warm-up failed", exc=True)
        QTimer.singleShot(60, self._warm_next)

    def refresh_smart_stacks(self):
        if self.overlay.is_open or RUNTIME["uninstalling"]:
            return
        for f in self._stacks:
            if render.smart_spec(f):
                threading.Thread(target=render.refresh_smart, args=(f,), daemon=True).start()

    # ---- updates: ask GitHub, ask the user, download, hand over to the installer
    def auto_check(self):
        if S["autoupdate"] and not RUNTIME["uninstalling"]:
            self.check_updates()

    def check_updates(self, manual=False):
        if self._checking:
            return
        self._checking = True
        if manual:
            self.status("Checking for updates…")
        threading.Thread(target=self._check_worker, args=(manual,), daemon=True).start()

    def _check_worker(self, manual):
        info, ok = updater.latest_release()
        self.bridge.checked.emit(ok, info or {}, manual)

    def on_checked(self, ok, info, manual):
        self._checking = False
        if RUNTIME["uninstalling"]:
            return
        if not ok:
            if manual:
                self.status("Couldn't reach GitHub. Check your internet connection.")
        elif info and updater.is_newer(info["version"]):
            fresh = not self.update_info or self.update_info["version"] != info["version"]
            self.update_info = info
            self.act_update.setText(f"Update to v{info['version']}…")
            self.act_update.setVisible(True)
            self.tray.setToolTip(f"Foldy · update available (v{info['version']})")
            self.prebuild_settings()
            self.settings_win.set_update(info)
            if manual:
                self.status(f"Foldy v{info['version']} is available.")
            if fresh or manual:                                      # ask once per version, or whenever the user asks
                self.show_update_prompt()
        elif manual:
            self.status(f"You're on the latest version (v{VERSION}) ✓")

    def show_update_prompt(self):
        if self.update_info is None:
            return
        if self.update_prompt is not None and self.update_prompt.isVisible():
            self.update_prompt.raise_()
            return
        from .update_window import UpdatePrompt
        p = self.update_prompt = UpdatePrompt(self.update_info, can_install=bool(getattr(sys, "frozen", False)))
        p.now.connect(self.begin_update)                             # 'Later' needs no handler: the update button stays in Settings
        p.show(); p.raise_(); p.activateWindow()
        bring_to_front(p)

    def begin_update(self):
        info = self.update_info
        if not info or (self.update_win is not None and self.update_win.isVisible()):
            return
        if not getattr(sys, "frozen", False) or not info.get("url"):  # running from source: just open the release page
            QDesktopServices.openUrl(QUrl(info.get("page") or updater.RELEASES_PAGE))
            return
        dest = updater.update_path(info["version"])

        def download(report):
            updater.download(info, dest, report)

        def verify(report):
            if not os.path.exists(dest) or os.path.getsize(dest) < 1_000_000:
                raise OSError("The downloaded file doesn't look right.")
            report(1.0, "")

        def hand_over(report):                                       # the new exe is an installer: it closes us, swaps files, restarts
            subprocess.Popen([dest, "--update"], creationflags=DETACHED, close_fds=True)
            report(1.0, "Foldy will restart in a moment")

        steps = [(f"Downloading Foldy v{info['version']}", 8, download), ("Checking the download", 1, verify),
                 ("Starting the installer", 1, hand_over)]
        from .widgets import StepWindow
        self.update_win = StepWindow(f"Updating Foldy to v{info['version']}", [s[0] for s in steps], accent=(61, 220, 151),
                                     stop_on_error=True, done_title="Almost there", done_sub="Foldy is restarting as the new version…")
        self.update_win.show()
        self.update_win.begin(steps, lambda ok: self.update_win.close())

    # ---- uninstall: hold-to-confirm window -> progress window
    def open_uninstall(self):
        if self.confirm_win is None or not self.confirm_win.isVisible():
            from .uninstaller import UninstallConfirm
            self.confirm_win = UninstallConfirm(self)
        self.confirm_win.show(); self.confirm_win.raise_(); self.confirm_win.activateWindow()

    def begin_uninstall(self):
        RUNTIME["uninstalling"] = True                                         # from now on nothing may write settings/logs again
        self.save_timer.stop()
        self.overlay.hide_now()
        self.drop_fan.hide_now()
        self.tray.hide()
        self.server.close()
        if self.settings_win is not None:
            self.settings_win.hide()
        from .uninstaller import uninstall_steps
        from .widgets import StepWindow
        steps = uninstall_steps()
        self.progress_win = StepWindow("Uninstalling Foldy", [s[0] for s in steps], accent=(255, 92, 108),
                                       stop_on_error=False, done_title="Foldy has been uninstalled",
                                       done_sub="Everything was removed from this PC. Goodbye!")
        self.progress_win.show()
        self.progress_win.begin(steps, lambda ok: QApplication.quit())

    # ---- add + pin
    def add_folder(self):
        if self.picking:
            return
        self.picking = True
        try:
            path, err = pick_folder()
        finally:
            self.picking = False
        if err is not None:                                          # native picker unavailable -> Qt's own dialog
            log("native folder picker failed: " + err)
            path = QFileDialog.getExistingDirectory(None, "Pick a folder to pin to the taskbar", os.path.expanduser("~"))
        self.first_run = False
        if not path:
            return
        self.pin_folder(os.path.normpath(path))

    def pin_folder(self, d):
        """Make the button icon + shortcut for folder `d` and pin it (the slow shell work runs on a thread)."""
        self.status(f"Adding “{os.path.basename(d.rstrip(chr(92) + '/')) or d}”…")
        try:
            icon = make_icon(d, folder_id(d))                        # tiny; done here, the slow shell work is threaded
        except Exception as ex:
            log(traceback.format_exc())
            return self.note(f"Couldn't create the icon ({ex}).")
        threading.Thread(target=self._pin_worker, args=(d, icon), daemon=True).start()

    # ---- remove a stack: its taskbar button, shortcut and icon (and the rule folder of a smart stack). Never the folder itself.
    def remove_stack(self, folder):
        self.overlay.hide_now()
        self.drop_fan.hide_now()
        self.status(f"Removing “{os.path.basename(folder.rstrip(chr(92) + '/')) or folder}”…")
        threading.Thread(target=self._remove_worker, args=(folder,), daemon=True).start()

    def _remove_worker(self, folder):
        pins = 0
        try:
            import pythoncom
            pythoncom.CoInitialize()
            try:
                want = "Foldy stack: " + folder
                for d, is_pin in ((docs_path(), False), (pinned_dir(), True)):
                    if not os.path.isdir(d):
                        continue
                    for f in os.listdir(d):
                        fp = os.path.join(d, f)
                        if f.lower().endswith(".lnk") and (lnk_desc(fp) or "").strip() == want:
                            try:
                                os.remove(fp)
                                pins += is_pin
                            except OSError:
                                pass
            finally:
                pythoncom.CoUninitialize()
            purge_icons(folder_id(folder))                         # every version of its icon...
            try:
                iconstyle.forget(icons_dir(), folder_id(folder))   # ...and its customised look
            except Exception:
                pass
            parent = os.path.basename(os.path.dirname(os.path.abspath(folder)))
            if render.smart_spec(folder) and parent.lower() == "smart":     # only ever Foldy's own Smart\\<rule> folder
                shutil.rmtree(folder, ignore_errors=True)          # only ever Foldy's own rule folder, never a real one
            if pins:                                               # Windows only forgets a removed pin when Explorer restarts
                restart_explorer()
        except Exception:
            log(traceback.format_exc())
        self.bridge.removed.emit(folder, pins)

    def on_removed(self, folder, pins):
        self._stacks = [f for f in self._stacks if f != folder]
        _BTN_CACHE.pop("foldy." + folder_id(folder), None)
        render._entries_cache.pop(folder, None)
        name = os.path.basename(folder.rstrip("\\/")) or folder
        self.status(f"Removed “{name}”. Your folder and files were not touched.")
        if self.settings_win is not None:
            self.settings_win.refresh_stacks()

    # ---- customise a stack's icon (colour, text / emoji, texture): new .ico, shortcuts re-pointed, taskbar refreshed
    def apply_icon_style(self, folder, style, refresh=True):
        fid = folder_id(folder)
        name = os.path.basename(folder.rstrip(chr(92) + "/")) or folder
        self.status(f"Updating the icon of “{name}”…")
        try:
            iconstyle.put(icons_dir(), fid, style)
            tag = "-" + format(int(time.time()), "x")               # a new file name: Windows would keep showing the cached old icon
            ico = make_icon(folder, fid, stack_style(fid), tag)
        except Exception as ex:
            log(traceback.format_exc())
            return self.note(f"Couldn't update the icon ({ex}).")
        threading.Thread(target=self._style_worker, args=(folder, fid, ico, refresh), daemon=True).start()

    def _style_worker(self, folder, fid, ico, refresh):
        pins, refreshed, err = 0, False, ""
        try:
            import pythoncom
            pythoncom.CoInitialize()
            try:
                _, pins = set_link_icon(folder, ico)
            finally:
                pythoncom.CoUninitialize()
            purge_icons(fid, keep=ico)                              # the old versions are no longer referenced
            if pins and refresh:
                restart_explorer()
                refreshed = True
        except Exception:
            log(traceback.format_exc())
            err = traceback.format_exc().strip().splitlines()[-1]
        self.bridge.styled.emit(folder, pins, refreshed, err)

    def on_styled(self, folder, pins, refreshed, err):
        name = os.path.basename(folder.rstrip("\\/")) or folder
        if err:
            self.status(f"Couldn't update the icon of “{name}”: {err}")
        elif pins and not refreshed:
            self.status(f"Icon of “{name}” saved. Restart Explorer (or sign out) to see it on the taskbar.")
        else:
            self.status(f"Icon of “{name}” updated.")
        if self.settings_win is not None:
            self.settings_win.refresh_stacks()

    # ---- move the shortcuts folder (Settings > Stacks): shortcuts and icons move, every pin keeps working
    def change_shortcuts_dir(self, path):
        """`path` "" = back to Documents\\Foldy."""
        setting = os.path.normpath(path) if path else ""
        old, new = data_dir(), setting or default_shortcuts_dir()
        if os.path.normcase(os.path.abspath(old)) == os.path.normcase(os.path.abspath(new)):
            return self.on_moved(setting, 0, "")
        if os.path.normcase(os.path.abspath(new)).startswith(os.path.normcase(os.path.abspath(os.path.join(old, "Icons"))) + os.sep):
            return self.note("Pick a folder outside Foldy's Icons folder.")
        self.status("Moving the shortcuts…")
        threading.Thread(target=self._move_worker, args=(old, new, setting), daemon=True).start()

    def _move_worker(self, old, new, setting):
        n, err = 0, ""
        try:
            import pythoncom
            pythoncom.CoInitialize()
            try:
                n = move_shortcut_folder(old, new)
            finally:
                pythoncom.CoUninitialize()
        except Exception:
            log("move shortcuts folder failed", exc=True)
            err = traceback.format_exc().strip().splitlines()[-1]
        self.bridge.moved.emit(setting, n, err)

    def on_moved(self, setting, n, err):
        if err:
            self.status(f"Couldn't move the shortcuts: {err}")
        else:
            S["shortcuts_dir"] = setting
            save_settings()
            self.status(f"Shortcuts folder: {data_dir()}" + (f" ({n} shortcut{'s' if n != 1 else ''} moved)" if n else ""))
        if self.settings_win is not None:
            self.settings_win.show_shortcuts_dir()

    # ---- smart stacks: a small folder holding a rule; everything else (pinning, icon, opening) works like any stack
    def add_smart(self):
        if self.smart_win is None or not self.smart_win.isVisible():
            from .smartdialog import SmartDialog
            self.smart_win = SmartDialog()
            self.smart_win.created.connect(self.create_smart)
        w = self.smart_win
        if w.isMinimized():
            w.showNormal()
        w.show(); w.raise_(); w.activateWindow()
        bring_to_front(w)

    def create_smart(self, spec):
        name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", spec.get("name") or "").strip(" .")[:60] or "Smart stack"
        base = os.path.join(data_dir(), "Smart")
        d, n = os.path.join(base, name), 2
        while os.path.exists(d):
            d = os.path.join(base, f"{name} ({n})"); n += 1
        try:
            os.makedirs(d)
            spec = dict(spec, name=os.path.basename(d))
            with open(os.path.join(d, render.SMART_FILE), "w", encoding="utf-8") as f:
                json.dump(spec, f, indent=1)
            if os.name == "nt":
                subprocess.run(["attrib", "+h", os.path.join(d, render.SMART_FILE)], creationflags=NO_WINDOW,
                               check=False)                              # hidden: it is plumbing, not something to browse
        except OSError as ex:
            log(traceback.format_exc())
            return self.note(f"Couldn't create the smart stack ({ex}).")
        self.first_run = False
        log(f"smart stack created: {d} {spec}")
        self.pin_folder(d)

    def _pin_worker(self, d, icon):
        lnk, pinned, err = "", False, ""
        try:
            import pythoncom
            pythoncom.CoInitialize()
            try:
                lnk = make_shortcut(d, icon)
                pinned = pin_to_taskbar(lnk)
            finally:
                pythoncom.CoUninitialize()
        except Exception:
            log(traceback.format_exc())
            err = traceback.format_exc().strip().splitlines()[-1]
        self.bridge.done.emit(d, lnk, pinned, err)

    def on_done(self, d, lnk, pinned, err):
        name = os.path.basename(d.rstrip("\\/")) or d
        if pinned:
            msg = f"Pinned “{name}” to the taskbar. Use the tray icon to add more."
            self._stacks.append(d); self.warm_timer.start()
            if self.settings_win is not None:
                self.settings_win.refresh_stacks()
        elif lnk:
            subprocess.Popen(["explorer", "/select,", lnk])          # the shortcuts folder, with the new shortcut selected
            msg = f"Windows doesn't let apps pin by themselves. In the folder that opened, right-click “{name}” → Show more options → Pin to taskbar (or drag it onto the taskbar)."
        else:
            msg = f"Couldn't add “{name}”: {err or 'unknown error'} (details: %APPDATA%\\Foldy\\foldy.log)"
        self.status(msg)
        self.note(msg)


def run(msg):
    def _hook(et, ev, tb):                                        # PyQt aborts the whole process on an unhandled error in a slot/event:
        log("".join(traceback.format_exception(et, ev, tb)))      # log it instead, so one bug never takes Foldy down
    sys.excepthook = _hook
    log(f"Foldy {VERSION} starting")
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)                             # tray app: closing settings must not quit
    app.setApplicationName(APP)
    app.setWindowIcon(QIcon(asset("foldy.png")))
    render.ICONS = QFileIconProvider()
    start_click_tracker()
    load_settings()
    QLocalServer.removeServer(PIPE)
    server = QLocalServer()
    if not server.listen(PIPE):                                      # lost a startup race to another hub
        sock = QLocalSocket(); sock.connectToServer(PIPE)
        if sock.waitForConnected(500):
            sock.write(json.dumps(msg).encode() + b"\n"); sock.waitForBytesWritten(500)
        return
    marker = os.path.join(data_dir(), "Icons", ".initialized")
    first = not os.path.exists(marker)
    if first:                                                        # first run: start with Windows so clicks stay instant
        set_autostart(True)
        open(marker, "w").close()
    hub = Hub(server, first)
    import gc
    gc.collect(); gc.freeze()                                        # start-up objects live forever: keep the collector away from them
    gc.set_threshold(20000, 20, 50)                                  # ...and run it rarely, so no collection pause lands inside an animation frame
    QTimer.singleShot(0, lambda: hub.handle(msg))
    sys.exit(app.exec())
