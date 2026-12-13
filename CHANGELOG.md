# Changelog

## 1.6.0

**New**
- **Top and side taskbars.** Foldy works wherever the taskbar is. On a top taskbar the fan opens downwards; beside a left or right taskbar (Windows 10) it opens as a column next to the button, bending away from the bar with names on the far side. Arc and grid, fisheye, scrolling, the arrow keys, *Win+1…9*, dragging files onto a button and *Preview fan* all follow the taskbar's edge.

**Fixed**
- **Uninstall only removes Foldy's own files.** If the shortcuts folder had been moved somewhere shared (e.g. the Desktop), uninstalling deleted every shortcut in it and its whole `Icons` folder. It now removes only Foldy stack shortcuts, Foldy's icons and smart-stack rules, and taskbar pins Foldy made.
- **Several Windows accounts on one PC.** Each account now gets its own pipe, so a second signed-in user's Foldy works instead of talking to the first user's copy. Updating from 1.5 still closes the running old version.
- The "Cancel move" corner no longer sits on a top or left taskbar.

**Under the hood**
- Tests for uninstall and for taskbar-edge detection.
- `packaging/make_demo_gif.py` renders the README's demo GIF.

## 1.5.0

**New**
- **Grid view.** Rows of icons above the button, names on hover, the wheel scrolls a row at a time. Layout *Auto* (the default) opens small folders as an arc and folders with 16+ items as a grid; set the number with *Grid from*, or pick *Arc* or *Grid* for every folder.
- **Light theme.** Every Foldy window follows Windows light/dark mode, or pick *Dark* / *Light* in Settings → Appearance → Theme.
- **Pin from Explorer.** Right-click a folder (or the empty space inside one) → *Pin as Foldy stack*. On Windows 11 it's under *Show more options*.
- **Every monitor.** Stacks pinned to a second monitor's taskbar open above their own button.
- **Move the shortcuts folder.** Settings → Stacks → *Change…* moves Foldy's shortcuts and icons anywhere you like; pinned buttons keep working. *Default* moves them back to Documents\Foldy.

**Fixed**
- **Pinning on Windows 11.** Windows 11 blocks every app from pinning by itself. Foldy no longer wastes ~4 s trying, and opens the shortcuts folder with the new shortcut selected, with clear steps to pin it.
- **The fan never overlaps the taskbar.** An auto-hide taskbar that was still sliding in made the fan sit too low, and grid names under the bottom row could reach the taskbar.
- **Selecting text no longer opens a fan.** Holding the mouse button over a pinned button only counts as a file drag when Windows shows a drag cursor.
- The "Updates & about" tab in Settings showed as "Updates  about".

**Faster and lighter**
- Start-up loads ~30 % less code: the update checker's network code and rarely used windows load only when needed.
- The build leaves out more unused Qt and Python parts.

**Under the hood**
- Errors that used to be swallowed silently are now written to `foldy.log`, so *Copy diagnostics* helps with bug reports.
- Tests for the updater, and a GitHub Actions workflow that runs them and builds `Foldy.exe` for version tags.
- The version number lives only in `src/foldy/constants.py`; the build stamps it into the exe.
