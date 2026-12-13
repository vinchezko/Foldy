# Contributing to Foldy

## Build from source

Requires Windows and Python 3.11+.

```bat
git clone https://github.com/vinchezko/Foldy.git
cd Foldy
packaging\build.bat
```

That installs the dependencies, builds the tiny launcher, then builds the single-file **`dist\Foldy.exe`**
(`--onefile --noconsole`, icon and version info embedded, launcher included).

Run from source without building: `pip install PyQt6 pywin32`, then `python src\run_foldy.py`.

### Publishing a release

Build, then attach `dist\Foldy.exe` to a GitHub release. Keep the file name `Foldy.exe` so the website's download button and the in-app updater work.

For updates to be offered, tag the release with a version **higher than the one users run** (`v1.3.7` → `v1.4.0`, `v1.4.1`…) and publish it as a normal release (not a draft or pre-release). Bump `VERSION` in `src/foldy/constants.py` before building (the build copies it into `packaging/version_info.txt`).

**Automatic builds:** push a tag such as `v1.5.0` and GitHub Actions (`.github/workflows/build.yml`) runs the tests, checks the tag matches `VERSION`, builds `Foldy.exe` and attaches it to a *draft* release. Review it and press *Publish*: drafts are never offered as updates.

**Tests:** `python -m unittest discover -s tests` People on v1.0.0 have no updater yet, so they install v1.1.0 or newer once by hand.

The website's download counter adds up the `.exe` downloads of all releases (it includes updates downloaded by the app).

## Website

The site in [`docs/`](docs) is plain HTML/CSS/JS with no build step: parallax scrolling, a live port of the fan physics you can play with, a settings replica, install/uninstall demos and a download section.

1. Push the repo to GitHub.
2. **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/docs`.**
3. If your repository isn't `vinchezko/Foldy`, change `REPO` at the top of `docs/js/main.js` (and the `og:image`/links in `docs/index.html` if you like).

## Project layout

```
src/
  run_foldy.py          entry script (what PyInstaller bundles)
  foldy/                the app
    app.py              Foldy.exe entry: install hand-off, IPC
    hub.py              resident app: tray, IPC server, fan control, add/pin and uninstall flows
    fan.py              fan overlay: arc layout, springs, magnification, scrolling
    ctxmenu.py          the right-click menu of an item
    smartdialog.py      the "New smart stack" window
    keyhook.py          keyboard hook that feeds typing to the open fan
    thumbs.py           background thumbnails (images, videos, PDFs)
    render.py           cached icons, glass labels, folder listings
    winutil.py          Windows helpers: taskbar geometry, UI Automation, click tracker
    dropzone.py         files dropped on a pinned button: move/copy decision and transfer
    shortcuts.py        shortcut icons, .lnk creation, taskbar pinning, folder picker
    iconstyle.py        colours, textures and lettering of a stack's icon (drawn in code), saved per stack
    icon_editor.py      the "Customize icon" window
    updater.py          GitHub release check, verified download
    update_window.py    'Update now / Later' window and the drag-to-pin helper
    controls.py         animated switch and sliding segmented control
    settings.py, settings_window.py, installer.py, uninstaller.py, widgets.py, styles.py,
    dropzone.py, ipc.py, constants.py, util.py
  launcher/launcher.py  tiny stdlib-only launcher that pinned buttons run (built to fsl.exe)
packaging/              PyInstaller specs, launcher packer, build.bat, version info
assets/                 app icon (.png / .ico)
docs/                   the website (GitHub Pages)
```

## How it works

* Each pinned shortcut carries its own AppUserModelID, so Windows treats every folder as a separate taskbar button.
* A click runs `fsl.exe`, which hands the click to the resident app over a named pipe. The app has been recording where the mouse button was released (a lightweight 250 Hz sampler that only runs fast while the pointer is near an edge of the screen, where taskbars live), then asks UI Automation for the exact button and the taskbar's real size.
* Dropping files on a pinned button: Windows launches the shortcut's target with the dropped paths appended to its arguments. `fsl.exe` forwards them (plus the Ctrl/Shift state at that moment) to the resident app, which moves or copies them with the shell's file operation instead of opening the fan. Dropping onto taskbar buttons needs a Windows build that supports it (Windows 10, and Windows 11 22H2 with recent updates or newer).
* Dragging out of the fan is a normal OLE file drag (`QDrag` with the file's URL), so any app that accepts dropped files accepts it.
* The fan is a small click-through overlay window: it never takes focus, and clicks pass through to everything except the fan.
