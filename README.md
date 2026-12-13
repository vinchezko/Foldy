<p align="center"><img src="assets/foldy.png" width="120" alt="Foldy"></p>

<h1 align="center">Foldy</h1>
<p align="center"><b>macOS-style fan stacks for your Windows taskbar.</b><br>
Pin any folder. Click it. Its contents spring out above the button.</p>

<p align="center">
  <a href="https://github.com/vinchezko/Foldy/releases/latest"><img src="https://img.shields.io/github/v/release/vinchezko/Foldy?label=version" alt="Latest version"></a>
  <a href="https://github.com/vinchezko/Foldy/releases"><img src="https://img.shields.io/github/downloads/vinchezko/Foldy/total" alt="Downloads"></a>
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6" alt="Windows 10 | 11">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"></a>
</p>

<p align="center">
  <a href="https://github.com/vinchezko/Foldy/releases/latest/download/Foldy.exe"><b>⬇ Download Foldy.exe</b></a> ·
  <a href="https://vinchezko.github.io/Foldy/">Website &amp; live demo</a>
</p>

<p align="center"><img src="docs/assets/demo.gif" width="760" alt="Clicking a pinned Foldy button: its folder's files spring out in an arc above the taskbar, grow under the pointer, and fold away"></p>

## Get started in 30 seconds

1. Download **[Foldy.exe](https://github.com/vinchezko/Foldy/releases/latest/download/Foldy.exe)** and run it.
2. Pick a folder. Foldy pins it to your taskbar.
3. Click the new button. Add more folders any time from the tray icon.

Free, open source, no telemetry. Windows 10 / 11 (64-bit).

## What it does

- **Fan stacks**: click a pinned folder and its files spring out in an arc, with fisheye hover and smooth scrolling.
- **Drag out**: drag any file from the fan into a browser upload, chat, editor or Explorer.
- **Drop in**: drag files onto a pinned button and drop them on the fan to move or copy them there.
- **Type to filter**: just start typing in an open fan; `Enter` opens the top match.
- **Smart stacks**: *Recent files*, *Newest downloads*, *Recent pictures*, or your own rule.
- **Custom icons**: give each stack its own colour, texture and emoji.
- **New in 1.6**: top and side taskbars. The fan opens downwards from a top taskbar, and as a column beside a left or right one.
- **New in 1.5**: grid view (automatic for big folders), light theme, *Pin as Foldy stack* in Explorer's right-click menu, taskbars on every monitor, and a shortcuts folder you can move.

<details>
<summary><b>All features</b></summary>

- **Pin as many folders as you like.** Each becomes its own real taskbar button with its own coloured icon.
- **Opens exactly above the right button.** For a mouse click, Foldy records the click itself and asks Windows (UI Automation) for that button's real
  rectangle, so it doesn't matter where the pointer goes afterwards. For **Win+1, Win+2…** (no click at all) it notes which number you pressed and finds that button by its identity, then by its position on the bar, so
  the mouse can be anywhere. It reads the taskbar's real size too, so any display scale, taskbar size or auto-hide setup works and the fan never overlaps the taskbar. The taskbar can be at the bottom, at the top or on either side: the fan always opens away from it.
- **Spring-physics animation**, staggered per item, timed per frame so it stays smooth at any refresh rate.
- **Fisheye hover** that pushes neighbours apart, so icons never collide.
- **Kinetic scrolling** for big folders: momentum, rubber-band at the ends, edge fades.
- **Drag files out of the fan.** Press on any file or folder in the fan and drag: drop it into a browser upload, a chat window, an editor or an Explorer window. A plain click still opens it. Dragging *copies* by default, so uploading something never removes the original (hold **Shift** to move).
- **Drop files onto a stack.** Drag files from Explorer (or any app) and hold them over a pinned button: its fan opens. Drop on the fan to put them in that folder, or on a folder inside the fan to put them in that sub-folder. (Dropping straight onto the taskbar button also works wherever Windows allows it.) Foldy moves or copies them with Explorer's own progress dialog and name-clash handling. **Ctrl** copies, **Shift** moves; otherwise *Settings → Files dropped on a button* decides (**Smart** = move on the same drive, copy across drives, like Explorer).
- **Spring-loaded folders and a drop placeholder.** While a file is being dragged over a fan, a blue **“↓ Drop in <folder>”** pill appears at the top: drop on it (or on empty fan space) to put the file in that folder. Rest the file on a folder for a moment and the fan opens it (the pill follows); rest it on the **◀ back** pill and it goes back up. You can also drag a file from the fan onto a folder in the same fan, or onto the back pill to move it up a level. Move the drag away from the fan and the fan closes. While you carry a file out of a fan, a round **✕** appears in the top-left corner of the screen: it grows into a “Cancel move” pill when you reach it, and dropping the file there cancels the move.
- **Folders inside folders** (optional, on by default): click a folder in the fan and it unfolds in place, with a ◀ back pill. Toggle it in Settings.
- **Type to filter.** Open a big folder and just start typing: a search pill appears on top of *Open in Explorer* and the fan narrows to matching names (best matches nearest the taskbar). `Enter` opens the top match, `Backspace` deletes a letter, `Esc` clears the search (a second `Esc` closes the fan). Switch it off in Settings.
- **A settings window that is easy to find your way around.** A sidebar with five pages (Appearance, Behaviour, Features, Stacks, Updates & about). Every slider says what it does, every choice explains itself, the Stacks page lists your pinned folders (click one to open it), a trash button on each one removes it (button, shortcut and icon; never your folder), and *Preview fan* is always at the bottom.
- **Keyboard control.** With a fan open, `↑` / `↓` move through the items (the first press lands on the one next to the taskbar), `Enter` opens the selected one, `Shift+Enter` shows it in Explorer, `→` dives into a folder, `←` or `Backspace` goes back, `Home` / `End` / `PgUp` / `PgDn` jump. The mouse takes over again the moment you move it.
- **Customize any stack's icon.** On *Settings → Stacks* a palette button sits next to the bin on every stack. It opens an editor with a live preview of the real taskbar icon: pick a **texture** (Solid, Gradient, Zebra, Forest, Ocean, Sunset, Leopard, Carbon, Galaxy, Camo, Honeycomb, Candy; all drawn in code), a **colour** (16 swatches, the automatic hue, or any colour you like for Solid and Gradient), and the **text or emoji** written on it (up to two characters, a quick emoji row, or paste your own), with Auto / White / Dark lettering. *Apply* rewrites the stack's icon and, if you leave the box ticked, restarts Explorer for a moment so the taskbar shows it; *Reset to default* brings back the automatic look.
- **Smart stacks.** A stack can be a rule instead of one folder: *Recent files*, *Newest 20 downloads*, *Recent pictures*, or your own mix of places, file type (pictures, videos, documents, audio), age (today / 7 / 30 days) and count. Tray icon or Settings → **Smart stack…**. It pins to the taskbar like any other stack and re-scans itself in the background so it opens instantly.
- **Right-click menu** on any item, drawn to match the fan: a header with the item's picture, name, size and date, then Open, Open with…, Show in Explorer and Copy path, with line icons and key hints. Works with the keyboard too (menu key or `Shift+F10`, then `↑` `↓` `Enter`).
- **Real thumbnails** for pictures, videos and PDFs instead of generic icons. They load in the background (three at a time), fade in, and are remembered on disk, so a file you have seen once shows its picture the moment the fan opens. They also follow the file when you drag it out. Videos and PDFs use the same thumbnails Explorer shows (PDFs need a PDF thumbnail handler, e.g. Edge or Acrobat); files without one keep their normal icon.
- **Fast, even in huge folders.** Pinned buttons run a ~100 ms launcher; icons and labels are pre-loaded. Exact file icons (every `.exe`, `.lnk`, `.msi` has its own) and big folder listings load on background threads, and a fast scroll builds only a few items per frame, so the fan keeps gliding through folders with thousands of files.
- **Compact settings window** (density, speed, glass opacity, magnification, arc curve, item count, sorting…) with animated switches, a sliding sort control and a reset button on every slider.
- **Updates itself, politely.** Foldy checks this repository's latest GitHub release (at start-up and every 6 hours; switch it off in Settings). When there is a newer version it asks **Update now / Later**. *Later* leaves a green **Update** button next to *Reset all* (and an entry in the tray menu). The download comes only from this repo's releases and is checked against its size and SHA-256 before it is installed.
- **Pins harder.** If Windows refuses every automatic pin route, a small card appears whose icon you drag onto the taskbar.
- **Clean install and uninstall**, each with a live progress window. Uninstall is a hold-to-confirm ring button.
- **Private.** No telemetry. The only network request is the update check to `api.github.com` (and only if you leave it on).

</details>

## Using it

| Action | Result |
|---|---|
| Click an item | Opens it with its default app |
| Drag an item out of the fan | Drops the real file where you let go (upload box, chat, editor, Explorer). The fan folds away afterwards |
| Hold dragged files over a pinned button, then drop on the fan | Moves or copies them into that folder (**Ctrl** = copy, **Shift** = move; hold the key for a moment after you drop) |
| Click **Open in Explorer ↗** (top of the arc) | Opens the folder |
| Scroll wheel / touchpad | Scrolls long folders |
| `↑` `↓` / `Enter` / `Shift+Enter` / `→` `←` | Select / open / show in Explorer / into a folder / back |
| Right-click an item | Open, Open with…, Show in Explorer, Copy path |
| Start typing in an open fan | Filters it by name; `Enter` opens the top match, `Esc` clears |
| Click outside, `Esc`, or the button again | Closes the fan |
| Click a folder in the fan | Opens it inside the fan; **◀** (or `Backspace`) goes back up |
| Click the tray icon (or right-click → **Settings…**) | Opens the settings window |
| Settings → **Uninstall** | Hold the ring button to remove Foldy completely |

## FAQ

**Windows says "Windows protected your PC".**
Foldy is new and not code-signed yet. Click **More info → Run anyway**. The source is all here, and you can check the file's SHA-256 against the release page.

**The folder didn't pin to the taskbar.**
Windows 11 doesn't let any app pin by itself. Foldy opens the shortcuts folder with the new shortcut selected: right-click it → *Show more options* → *Pin to taskbar*, or drag it onto the taskbar.

**How do I add a folder?**
Right-click a folder in Explorer → **Pin as Foldy stack** (on Windows 11 it's under *Show more options*), or use the tray icon → *Add folder…*.

**My taskbar is on a second monitor / at the top / on the side.**
All of these work. On a top taskbar the fan opens downwards; beside a left or right taskbar (Windows 10) it opens as a column next to the button.

**Does it send any data?**
No. The only network request is the update check to `api.github.com`, which you can switch off in Settings.

**How do I uninstall it?**
Settings → **Uninstall** (hold the ring button), or Windows *Apps & features*. Your folders are never touched.

**Something broke / I have an idea.**
[Open an issue](https://github.com/vinchezko/Foldy/issues) or use *Send feedback* in Settings.

## Contributing

Build instructions, project layout and how it works: see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT, see [LICENSE](LICENSE). Made by [vinchezko](https://github.com/vinchezko).
