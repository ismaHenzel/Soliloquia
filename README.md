# Soliloquia

A desktop diary with the look of old parchment, inspired by the notebooks of
Marcus Aurelius and Saint Augustine. One page per day, written in Tangerine
over aged paper, all of it encrypted with AES-256-GCM.

## Demo

[![Watch the demo on YouTube](docs/demo.gif)](https://www.youtube.com/watch?v=DsQGgkhoIdc)

[Watch the demo on YouTube](https://www.youtube.com/watch?v=DsQGgkhoIdc)

## About

Long before anyone wrote for an audience, people wrote to be alone with
themselves. Marcus Aurelius kept his notes on campaign, addressed to no one.
Augustine wrote his confessions as an argument with his own memory. Soliloquia
is a diary built for that kind of writing — the laments, the doubts and the
thoughts you put down not to be read, but to face yourself.

It gives you one page per day on aged parchment, written in a real handwriting
face, with wavy highlights for the lines that matter and chapters that grow out
of the text itself. Every page is encrypted on disk with AES-256-GCM, unlocked
by a password only you hold: no account, no server, nothing leaving your
machine. There is no password recovery, and that is the point — the only reader
is you.

Speaks Portuguese, English and Spanish.

## Usage

- On the first run, create the diary's password. **There is no recovery:**
  forget the password and the diary is lost for good.
- The app opens on today's page. **Every page stays editable:** a chapter
  started yesterday still takes text today, on yesterday's page.
- **Navigation:** click the left/right edges of the window, or use the
  ← → arrows (on today's page, press `Esc` first, to release the cursor from
  the text).
  Once you have clicked inside the text, press `Esc` before using the arrows.
- **Highlights:** select a passage and press `Ctrl+M` to apply or remove a wavy
  underline. Works on past pages too.
- **Chapters:** select a passage and choose "Create Chapter" in the bar that
  appears below it. The passage becomes the title — larger, with a sepia rule —
  and the text that follows belongs to it until the next chapter or until you
  use "End Chapter" from the right-click menu. A chapter's name is the text
  itself: fixing the title renames it everywhere. Selecting an already marked
  title again turns that same button into "Unmark Chapter" — the way back from
  a chapter created by mistake, which takes the chapter and not what is
  written.
- **On the desk:** a pair of glasses in the bottom-left corner opens the
  search, and an inkwell in the bottom-right corner opens the appearance — the
  same panels as the shortcuts below, for whoever prefers the mouse.
- **Search (`Ctrl+P`):** a scroll comes out of the left side with three views —
  a calendar (click a written day to go to it), a search by word (which ignores
  accents and case and takes you straight to the passage) and the list of
  chapters. `←` `→` switch views, `Esc` or `Ctrl+P` close.
- **Appearance (`Ctrl+,`):** a scroll comes out of the right edge — opening it
  closes the search one, and vice versa — with eight rows: the **Light** (day
  or night), the **Hand** among four embedded handwriting faces (the list shows
  three and scrolls to the others), the **Size** of the letter, the **Ink**
  colour, the **Parchment** colour (each colour has five ready wells and a
  field for the exact hexadecimal), the **Edges** of the sheet, cut like torn
  paper or straight, the **Language** and, behind a rule at the foot, **The
  diary** — the two actions of the item below, which are no longer appearance.
  The edges apply to the diary page; both panels stay torn, being furniture on
  the desk and not the written page. Each mode remembers its own pair of
  colours: choosing a green parchment by day does not fight the dark leather of
  the night, and switching the light gives back whatever was left there last
  time. `Esc` or `Ctrl+,` close.
- **Changing the password and destroying the diary:** the two words at the foot
  of the appearance scroll. Each one opens a full-window screen and **asks for
  the current password** before anything else — the diary was already open, so
  whoever sat down in the chair would have got that far without proving
  anything. Only then comes the second step: the new password, written twice,
  or the question of whether this is really it. `Esc` goes back one step and,
  on the first, leaves the screen and gives back the diary with the text where
  it was.
- **Destroying erases for good**, `diary.enc` and the `.bak` copy along with
  it, with no recovery whatsoever: the diary goes back to asking for a new
  password, as on the first run. If something prevents the deletion —
  read-only folder, file in use — the screen stays there and says what the
  system answered, instead of calling the diary destroyed.
- **Changing the password deletes the `.bak`.** It is a whole diary under the
  abandoned password, and leaving it there would make the change a gesture —
  the corrupted-file message tells you to restore precisely that file. Until
  the next save, therefore, there is no backup copy at all.
- **Language:** the diary speaks Portuguese, English or Spanish, and the choice
  applies to everything — the panels, the warnings and the date written at the
  top of the sheet. The selector sits at the foot of the scroll that asks for
  the password and on the last row of the appearance scroll. On the first
  opening the language is the system's; a system speaking any other tongue
  opens in English.
- **Letter size:** `Ctrl +` grows and `Ctrl -` shrinks the writing (from 16 to
  72 px). The chosen size is remembered and applies to the next openings — it
  is the same adjustment as the "Size" row in the appearance scroll, except
  that there the number uses the scale you recognise from other programs (14 by
  default), instead of the pixel size the disk keeps.
- The text is saved automatically (always encrypted) as you write and on close.
  The file lives in `~/.local/share/Soliloquia/diary.enc` (Linux), with a `.bak`
  backup copy of the previous save — which changing the password deletes, see
  above.
- In the same folder sits `preferences.json`, with the letter size, the light,
  the hand, the language, the edges and each mode's pair of colours. It is the
  only plain-text file: it keeps nothing of what you write.

## Development

```bash
uv sync --all-groups   # install dependencies
uv run soliloquia      # run the app
uv run pytest          # run the tests
uv run pytest --cov    # run the tests and measure coverage
uv run ruff format .   # format the Python
uv run ruff check .    # lint
```

Coverage is an instrument, not a target: no percentage fails the build. It
serves the question "does what I am about to touch have a test?", which you ask
before touching. It also does not see the most common failure here — a line
executed by a test that demands nothing of it counts as covered.

### The map of the screen

[`docs/mapa.html`](docs/mapa.html) answers "this broke on screen, which file
draws it?". It opens with a double click, no server: clicking a region of
either screen, it names the QML file responsible, the boundary types it reaches
and the `core/` modules behind them.

**It is part of the project and has to be updated along with it.** A new
component, a moved file, a piece of the screen now drawn somewhere else, a
panel with a new way of opening or closing — all of that goes into the map in
the same commit as the change. A wrong map does not complain: the page keeps
rendering and sends its reader down a path that stopped existing.

`tests/contracts/test_map.py` covers half of that, failing in both directions —
a `.qml` or module on disk that nobody named in the map, and a path named in
the map that is not on disk. The other half no test reaches: if the glasses
start opening the appearance, the map will go on saying they open the search,
and the suite stays green.

The map is written in Portuguese, like the rest of `docs/`.

### Checking the QML

`DiaryStore`, `Preferences` and `HighlightMarker` reach the QML as the `Diary`
module, but they only exist once Python imports the `@QmlElement` decorators.
qmllint reads files, not a running interpreter, so it needs a description of
the types on disk:

```bash
uv run python tools/gen_qmltypes.py   # regenerates src/qml/Diary/
uv run pyside6-qmllint -I src/qml $(find src/qml -name '*.qml')
```

The type description is generated **inside** the module, next to the `qmldir`
that declares the QML files. Two modules of the same name under different
import paths do not merge: separating them would make qmllint see either the
Python types or the QML ones, never both.

Run the generator whenever you change a `Property`, `Signal` or `Slot` exposed
to QML — otherwise qmllint checks the QML against a stale API.

The system's `qmllint` (`/usr/bin/qmllint`) may be the Qt 5 one, which only
checks syntax and passes everything. Use the `pyside6-qmllint` from the venv.

### The parchment shader

`src/shaders/parchment.frag` is the source; what the QML loads is the compiled
package beside it, kept in version control. After touching the `.frag`:

```bash
uv run pyside6-qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 \
  -o src/qml/Diary/shared/parchment.frag.qsb \
  src/shaders/parchment.frag
```

Forget this step and nothing breaks: an ignored uniform compiles perfectly and
the parchment stays the one from before. That is what
`tests/qml/test_parchment.py` catches.

## Packaging

```bash
uv run pyinstaller soliloquia.spec   # builds dist/soliloquia/
```

Run the command on the target platform (Linux, Windows or macOS) —
PyInstaller does not cross-build.

`soliloquia.spec` drops the Qt modules the diary never opens, WebEngine above
all: left in, it alone is 195 MB of a 550 MB folder. **Adding a Qt module to
the app means taking its name out of the two lists at the top of the spec.**
Forgetting does not fail the build — it fails the packaged copy only, as a
window that never appears.

### The Linux release

```bash
./tools/release.sh             # builds dist/soliloquia-<version>-linux-x86_64.tar.gz
./tools/release.sh --publish   # the same, then creates the GitHub release (needs gh)
```

The script runs the suite first, builds, and puts three things beside the app
in the tarball: `icon.png`, a generated `soliloquia.desktop`, and `install.sh`.

Whoever downloads it extracts the folder and runs the installer inside it:

```bash
./install.sh              # adds Soliloquia to the application menu
./install.sh --uninstall  # removes it again
```

The app runs from `./soliloquia` without installing anything; the installer
only writes the launcher entry and the icon, both under `$XDG_DATA_HOME`
(`~/.local/share` by default). No root, nothing outside `$HOME`.

### The launcher entry and the icon

`tools/desktop_entry.py` generates `soliloquia.desktop` rather than the repo
keeping a finished one, because the entry's `Comment` is text a person reads
on screen — and screen text lives in `src/core/strings.py`, in all three
languages at once. Its `Exec` line ships as a placeholder; `install.sh` is
what fills in the absolute path, which only exists on the machine that
extracted the tarball.

`src/assets/icon.png` is generated too, from the quill already in the assets
folder. To rebuild it:

```bash
magick -size 512x512 xc:none \
  -fill '#E3D2A8' -draw "roundrectangle 0,0 511,511 96,96" \
  \( src/assets/quill.png -fill '#4A3520' -colorize 100 -resize 340x340 \) \
  -gravity center -composite -depth 8 src/assets/icon.png
```

Change its size and `ICON_SIZE` in `tools/desktop_entry.py` has to follow, so
the installer keeps filing it under the matching `hicolor/<size>/apps/`
folder. `tests/contracts/test_packaging.py` holds the two together.

## Asset licences

See `src/assets/ART_SOURCES.md` (Tangerine font under SIL OFL 1.1; ukiyo-e
prints in the public domain).
