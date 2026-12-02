# estante

An Audiobookshelf library as a bookshelf on a screen. A Raspberry Pi draws one
1920x1080 picture straight into the Linux framebuffer, no browser and no desktop:
the book you are listening to on the left, and on the right your library as books
standing on wooden boards, spines for the unread, covers facing out for the finished
and the in-progress, grouped by series and ordered by what you are doing.

<p align="center">
  <a href="#what-it-does">What it does</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#running-it">Running it</a> ·
  <a href="#the-http-api">API</a> ·
  <a href="#tests">Tests</a> ·
  <a href="#straight-talk">Straight talk</a>
</p>

<p align="center">
  <img src="docs/readme/shelves.gif" alt="The panel turning through five shelf sections, spines readable at desk distance" width="820" />
</p>

<p align="center"><sub>Five sections of the shelf as the service draws them, rendered offline from the recorded test library. On the wall each one stays up for two minutes.</sub></p>

![Shelf 1 of 10 on the real library: the runs in progress](docs/images/shelf-1.png)

## The problem

An audiobook library lives in an app. You see it when you open the app, which is when
you already know what you want. A shelf in a room works the other way around: it is
there when you are not looking for anything, and the books you have not got to yet
look back at you. Audiobookshelf has no such view, and a grid of three hundred
thumbnails on a wall-mounted screen is not one either; a cover 66 pixels wide is a
coloured square, not a book, and dimming the unread ones to tell them apart just makes
most of the wall hard to read.

So estante draws a shelf. Spines you can read from a desk two metres away, covers
turned out for the books that have been opened, and a layout a librarian would
recognise.

## What it does

- **Now listening** on the left: cover, title, author, narrator, a progress bar with a tick per chapter, the current chapter, time left and books finished this year.
- **The shelf** on the right: unread books as spines in their cover's colour, finished and in-progress books facing out, three wooden boards per section.
- **Series first**: a series is one run in volume order with a label like `THE WHEEL OF TIME · 14 of 15`; the rest groups by author.
- **Ordered by activity**: runs in progress first, then series with finished books, then everything else by surname.
- **Titles that stay readable**: a seven-step typesetting ladder and a title cleaner, so only 1 of 225 unread titles ends in an ellipsis.
- **Follows your listening**: polls Audiobookshelf every 60 seconds with GET requests only and redraws when something on screen changed.
- **Takes orders over HTTP**: next shelf, show a shelf, screen on or off, a message mark for an intercom, and a read-only `GET /state`.
- **Two themes**, `dark` and `paper`, and more than one wall (one per library).
- **No browser**: one Python process, Pillow only, writing RGB565 pixels to `/dev/fb0`.

### Now listening

The left column is the book in progress: the cover large, title, author, narrator, a
progress bar with a tick per chapter, the current chapter, the time left and how many
books were finished this year. With nothing in progress it shows the last finished
book, and with no history at all, NOTHING PLAYING. The footer carries a message mark
for a house intercom, posted over HTTP by whatever owns it.

![Now listening](docs/images/now-listening.png)

### The shelf

Unread books stand as spines in the dominant colour of their cover, title reading
bottom to top, thicker for longer books. Finished books face out with their cover.
Books being listened to face out with a red ribbon and a red progress line along the
base. Three wooden boards per shelf, with a small label on the board under each run of
books.

![Spines, face-outs, ribbons and labels](docs/images/spines-detail.png)

### Organised by series, ordered by activity

A series is one run with its volumes in order and a label such as
`THE WHEEL OF TIME · 14 of 15`; everything else groups by author. Runs with a book in
progress come first, then series with finished books (latest first), then the rest by
surname. A run stays on one board whenever it fits, and a series too long for one
board carries its label onto the next. A library of three hundred audiobooks fills
about ten shelves; the panel turns to the next one every two minutes, or on request,
and jumps once to the shelf that holds a book you have just started.

### Readable from the desk

Spine type is 26 to 30 px on a 1080p panel. A title that does not fit one line wraps
to a second line and the spine widens to hold it, like a hardback among paperbacks,
rather than ending in three dots. Before any title is set, it is cleaned of the noise
that comes with ripped and scraped metadata: `(Unabridged)`, `(Full-Cast Edition)`, a
`(The Poppy War, Book 3)` that repeats the series, a LibriVox
`by Joaquim Maria Machado de Assis (1839 - 1908)` tail, an inverted `Alienista, O`.
When the cleaned title still does not fit two lines, the subtitle goes before the
title does. On the recorded library of 225 unread books this took the number of cut
titles from 57 to 1. Shelf labels fall back the same way: a full author name that does
not fit becomes the surname, credentials such as `PsyD, MFT` are never mistaken for
one, and a seven-author title becomes `PIKE`.

Here is one real title from that library being set as it gets longer, word by word.
The spine stays narrow while one line fits, widens when it needs two, and goes back to
one line once the subtitle is long enough to be dropped:

<p align="center">
  <img src="docs/readme/title-ladder.gif" alt="A title growing word by word on one spine: one line, then two lines on a wider spine, then the subtitle dropped" width="820" />
</p>

### It follows your listening

The Pi asks Audiobookshelf every 60 seconds and redraws when something on screen
changed: a new chapter, the time left, a finished book, a new book. Audiobookshelf is
only ever read with GET requests. Nothing here writes progress, marks a book finished
or starts a scan.

### It takes orders over HTTP

One small endpoint on the Pi: a voice assistant posts "next shelf" and "show shelf
three", a home automation posts the screen on or off with presence and the time of
day, an intercom posts its message-waiting flag, and anyone can read what is on
screen.

## Screenshots

Every image here is the service's own output at 1920x1080, the exact pixels that go to
the panel (before the 180 degree turn). The `docs/images` set was rendered by
`scripts/preview.py` from the real library; the `docs/readme` set from the recorded
test fixtures, with no network.

| Shelf 8 of 10, the densest: 56 spines | The `paper` theme |
|---|---|
| ![Shelf 8 of 10](docs/images/shelf-8.png) | ![The paper theme](docs/images/paper.png) |

| A second wall: 597 light novels, shelf 8 of 13 | Shelf 2 of 10 |
|---|---|
| ![The light novels wall](docs/readme/light-novels.png) | ![Shelf 2 of 10](docs/images/shelf-2.png) |

The `paper` theme is the look it had when it was going to be an e-ink panel.

## How it works

### The frame pipeline

```mermaid
flowchart LR
    ABS[("Audiobookshelf<br/>(GET only)")] -->|"every 60 s: me,<br/>items in progress,<br/>library items"| POLL["poll<br/>abs.py"]
    POLL --> MODEL["books and runs<br/>series, authors, status<br/>model.py"]
    MODEL --> FIT["fit titles<br/>clean, then the ladder<br/>spine_text.py"]
    FIT --> PLAN["plan shelves<br/>runs onto boards,<br/>boards into sections"]
    PLAN --> COMPOSE["compose 1920x1080<br/>Now listening + shelf<br/>Pillow"]
    CACHE[("cover cache and<br/>spine colours on disk")] --> COMPOSE
    COMPOSE --> TURN["rotate 180<br/>(panel stands upside down)"]
    TURN --> RGB["RGB565<br/>16 bpp, 3840-byte stride"]
    RGB --> FB["/dev/fb0"]
```

A poll only leads to a draw when what the screen shows has changed. Title layouts,
shelf plans and drawn spines are cached in memory, keyed so a metadata edit replans;
cover files and spine colours are cached on disk.

### Who controls the screen

```mermaid
flowchart LR
    HA["Home Assistant<br/>office presence,<br/>07:00 and 23:30"] -->|"POST /screen<br/>on, off, dim"| API
    VOICE["Voice assistant<br/>'next shelf', 'show shelf three'"] -->|"POST /swap<br/>POST /show"| API
    INTERCOM["House intercom"] -->|"POST /badge"| API
    ANYONE["Anyone on the LAN"] -->|"GET /state"| API
    API["HTTP API :8360<br/>writes answer 202 and queue"] --> COND
    TIMER["shelf timer<br/>every 2 min, screen on only"] --> COND
    JUMP["a book just started<br/>jump to its shelf once"] --> COND
    COND["estante-ctl conductor<br/>one render thread"] --> FB["framebuffer<br/>draw or DPMS blank"]
```

The policy lives in Home Assistant; the Pi only obeys. A person asking for a shelf
wins over the automatic jump for one minute. With the screen off the timer only
restarts, so nothing is drawn and the state file is not rewritten all night.

### How it is built

**No browser.** `estante-ctl` is a single-process Python service with no dependencies
beyond Pillow. It composes the frame with Pillow, rotates it when the monitor stands
upside down, converts it to the framebuffer's pixel format (16 bpp RGB565 on the Pi)
and writes it to `/dev/fb0`. Screen off is the framebuffer's own DPMS blank through
sysfs. A full frame takes 0.8 s on a Pi 3B+; the densest shelf 0.8 s the first time
and much less after, because every drawn spine is kept.

**Pure layout, cached twice.** `spine_text.py` decides how a title sits on a spine
(size, lines, width) as a pure function of the cleaned title, the base width and the
spine height, so packing and drawing cannot disagree. Text widths are estimated from
cached glyph advances and only measured for real inside a band around the limit, which
is what makes planning ten shelves cheap on a 2016 CPU. Shelf plans are cached by a
fingerprint of the library, and spine colours are computed once per cover and kept on
disk.

**Series from the library's own metadata.** Runs come from Audiobookshelf's series
field (volume numbers included) and the author field; the ordering uses finish dates
and last-played times from the user's progress, nothing else.

**Tested against a recorded library.** The suite runs against recorded Audiobookshelf
responses through a local fake server, draws real pixels and asserts on them, and
times the heaviest shelf. There is a self-test for the Pi that renders the same
fixtures through the same path as the service and checks the framebuffer geometry.

### Numbers

The typesetting ladder tries, in order: one line at 30 px; one line at 26 px; one line
at 26 px using the room reserved for the author's surname; two lines at 26 px on a
wider spine, breaking long words at hyphens; the same without the subtitle; two lines
at 22 px; and only then an ellipsis. This is where the 225 unread titles of the
recorded library land with the current code:

![Ladder outcomes for 225 unread titles](docs/readme/title-ladder.png)

31 of those 225 titles were changed by the title cleaner before the ladder saw them.
The one title still cut is `Care of the Soul, Twenty-Fifth Anniversary Ed`, whose
subtitle follows a comma rather than a colon, so the ladder does not drop it.

Where the time goes when one frame is drawn, measured on the development server (not
the Pi) with the same fixtures:

![Render stage timings on the development server](docs/readme/render-stages.png)

Composing the densest shelf from scratch is the expensive step; with its spines
already drawn the same frame composes in about 15 ms. On the Pi a full frame takes
0.8 s and the RGB565 conversion 0.2 s.

## Running it

### Hardware

- Any HDMI screen. This one is a 15.6 inch 1920x1080 portable monitor on its own 5 V
  adapter; it stands on its cover rotated 180 degrees, so the installer sets
  `rotate: 180`. It sends no EDID, so the installer also forces the video mode on the
  kernel command line.
- A Raspberry Pi 3B+ or better, running Raspberry Pi OS Lite (Trixie, Python 3.13).
  Estante owns HDMI and `/dev/fb0` and uses no GPIO, so it shares the Pi happily with
  other services.
- An Audiobookshelf server on the same network and an API token for it. The token is
  used for GET requests only.

### Install on the Pi

```bash
sudo apt-get update
sudo mkdir -p /opt/estante && sudo chown "$USER":"$USER" /opt/estante
git clone https://github.com/2incertus/estante.git /opt/estante
cd /opt/estante
sudo scripts/install.sh --abs-url http://your-audiobookshelf:13378 --rotate 180
sudo reboot   # when the installer says REBOOT NEEDED
```

The installer asks for the Audiobookshelf token at a hidden prompt. Without a
terminal, pass it through the environment or a file instead:

```bash
read -rs ESTANTE_ABS_TOKEN; export ESTANTE_ABS_TOKEN
sudo --preserve-env=ESTANTE_ABS_TOKEN scripts/install.sh
unset ESTANTE_ABS_TOKEN
# or: a file holding only the token, mode 600
sudo scripts/install.sh --abs-token-file /root/abs-token
```

Never put the token on the command line: sudo logs the whole command, `ps` shows it
for the whole run and the shell keeps it in its history. `--abs-token TOKEN` is
refused on a real run and only accepted with `--dry-run`.

`scripts/install.sh` is idempotent and prints what it did or that the work was already
done. It installs the few apt packages it needs, creates a venv with the Pillow wheel
(never compiled on the Pi), writes `/etc/estante/estante.json` at mode 600 (looking the
library id up with one GET when it is not given, and checking a new token with one
`GET /api/me` before anything is touched), forces
`video=HDMI-A-1:1920x1080@60D vt.global_cursor_default=0 consoleblank=0` on the kernel
command line (keeping a backup of the original), disables the tty1 login so nothing
draws over the frame, installs and enables the systemd unit (whose `ExecStartPre`
unbinds the kernel console from the framebuffer), waits for `GET /state` to answer,
and runs the self-test. `--dry-run` prints the whole plan without changing anything.

Logs: `journalctl -u estante-ctl -f`. After a code update:
`sudo systemctl restart estante-ctl`.

### Configuration

`/etc/estante/estante.json`, read at start (path from `ESTANTE_CONFIG` in the unit).
Missing keys take the defaults shown.

| Key | Default | Meaning |
|-----|---------|---------|
| `listen`, `port` | `0.0.0.0`, `8360` | the HTTP API; no auth, so keep it on the LAN |
| `abs_url`, `abs_token` | empty | Audiobookshelf base URL and API token (GET only); the reason the file is mode 600 |
| `theme` | `dark` | `dark` or `paper` |
| `walls` | one wall | ordered list of `{"name", "library_id", "title"}`; an empty `library_id` is resolved from the library whose name matches `name` |
| `poll_seconds` | `60` | how often Audiobookshelf is read |
| `wall_refresh_minutes` | `15` | the wall's library is read again at least this often |
| `shelf_minutes` | `2` | the shelf turns to its next section this often (not while the screen is off); `0` turns only on request |
| `state_dir` | `/var/lib/estante` | `state.json`, the cover cache and `spines.json` (each cover's spine colour) |
| `canvas` | `[1920, 1080]` | size the composition is drawn at; scaled to the framebuffer when they differ |
| `rotate` | `0` | `0` or `180` |
| `fb_device`, `fb_sysfs` | `/dev/fb0`, `/sys/class/graphics/fb0` | the framebuffer and its sysfs directory (geometry, `blank`) |
| `fb_file`, `fb_size`, `fb_bpp` | empty, `[1920, 1080]`, `16` | write frames to a regular file instead of a device (development) |
| `cover_width` | `200` | width of the shelf's cached covers; 200 keeps the 186 px face-outs sharp |
| `now_cover_width` | `520` | width of the Now listening cover |
| `display` | `fb` | `fb` (the framebuffer, or `fb_file`) or `png`: every frame replaces a PNG file, for running off the Pi behind another server (`deploy/container/`) |
| `png_path` | empty | the PNG with `display` `png`; empty is `frame.png` in `state_dir` |

A second wall is one more entry in `walls`; `/show {"screen": "<name>"}` switches to
it.

### The HTTP API

All on port 8360, JSON in and out (the two images aside), no auth. Every write
answers 202 and happens on the render thread.

| Call | Body | Effect |
|------|------|--------|
| `POST /swap` | none | the next shelf section now; the timer restarts. Answers `{"queued": "next_shelf", "section": k}` |
| `POST /show` | `{"section": k}` | that section (from 1); 404 with `{"sections": n}` when there is none |
| `POST /show` | `{"screen": "<wall>"}` | that wall, at the section it was last on |
| `POST /screen` | `{"on": bool, "dim": 0..1}` | power through the framebuffer's blank; `dim` multiplies the frame's brightness. A bare `{"on": true}` restores full brightness |
| `POST /badge` | `{"message_waiting": bool, "dnd": bool, "from": "<name>", "count": n}` | the message mark in the Now listening footer |
| `GET /state` | | `{"wall", "walls", "shelf": {"section", "sections", "next_turn"}, "badge", "screen", "busy", "last_render", "frame", "now_listening": {"item_id", "title", "author", "pct", "cover"}}`; `next_turn` is null with `shelf_minutes` 0; `frame` counts the frames written since start (on the framebuffer: the compositions drawn), `cover` is true when the Now listening cover has loaded |
| `GET /cover` | | the Now listening cover (JPEG), 404 when there is none |
| `GET /frame.png` | | the last frame, with `display` `png` only (404 otherwise, and before the first frame) |

### Home Assistant

`ha/estante_screen.yaml` holds a `rest_command` that posts to `/screen` and four
automations on an office-presence boolean: occupied between 07:00 and 23:30 turns the
screen on, the office empty turns it off, 23:30 turns it off whatever happens, 07:00
turns it on when the office is already occupied. Voice phrases for a Home Assistant
Assist pipeline ("next shelf", "show shelf three", "screen off") are three more
automations posting to the same endpoint.

### Development without a Pi

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest -q -W error                       # the whole suite, about 100 s
.venv/bin/python scripts/selftest.py               # what the installer runs on the Pi
bash scripts/install.sh --dry-run --library-id ID --abs-token x
ESTANTE_STATE_DIR=/tmp/estante-state .venv/bin/python scripts/preview.py \
    --env abs.env --theme dark --section 2 --badge --out out --fb-file out/fb.raw
```

`scripts/preview.py` reads `ABS_URL` and `ABS_TOKEN` from the env file (GET only, the
token is never printed) and renders the live composition exactly as the service would
draw it: `--section N`, `--theme dark|paper`, `--dim 0..1`, `--badge`, `--dnd`. With
`--fb-file` it also writes the frame as RGB565 framebuffer bytes, reads them back and
checks every pixel round-trips within the 5/6/5 rounding.

`scripts/selftest.py` needs no server at all: it serves `tests/fixtures` through the
fake Audiobookshelf on 127.0.0.1 and draws from that. The renders in `docs/readme` were
made the same way.

## Notes from building it

**It was going to be e-ink.** The first version drove a 7.3 inch Spectra 6 panel
through InkyPi, with every pixel snapped to the driver's six-colour palette so the
quantize pass was a no-op. The panel never arrived; a portable HDMI monitor already in
a drawer did, and it turned out to be the better screen for a shelf you read from
across a room. The e-ink build is kept under the tag `inkypi-v1`, and its paper look
survives as the `paper` theme.

**The framebuffer is 16 bpp.** Raspberry Pi OS on KMS gives a 1920x1080 RGB565 buffer
with a 3840-byte stride, and only when a screen answers on HDMI, which a monitor
without EDID never does. Hence the forced mode on the kernel command line. Pillow has
no 16-bit raw encoder, so the conversion is done with integer array arithmetic in C
through Pillow's own ops, 0.2 s per frame on the Pi.

**The cover wall was the wrong idea.** Version two drew every cover as a tile, dimmed
the unread ones and framed the in-progress ones in red. It was accurate and
unreadable. The shelf came from asking what a room would do with the same information:
spines for what has not been opened, faces for what has.

**Readability is a ladder, not a font size.** The first version of the large type
still cut 57 of 225 unread titles, most of them because two-line spines were reserving
space for a surname they never drew. Cleaning the titles and giving two-line titles
the whole spine brought it to the one shown in the chart above.

## Tests

```bash
.venv/bin/pytest -q -W error
```

370 tests (counted with `pytest --collect-only -q` on 2026-12-01; all 370 passed in
97 s on the development server) against recorded fixtures: a real library of 311
audiobooks and 597 light novels, three items with progress, 19 covers, served through
a fake Audiobookshelf server. They cover the data model and run ordering, the
typesetting ladder title by title, label fallbacks, real-pixel checks on drawn spines,
ribbons and progress lines, the shelf planner, the conductor's HTTP routes and timers,
the framebuffer writer against a file, the installer's dry run, and a timing gate on
the heaviest shelf.

## Repository layout

```
ctl/
  estante_ctl.py            the conductor: config, polling, timers, HTTP API, framebuffer writes
  estante-ctl.service       systemd unit
  estante.example.json      config template
plugins/estante_lib/        the renderer (the folder name is left over from the InkyPi version)
  abs.py                    Audiobookshelf client (GET only) and the cover cache
  model.py                  books, runs, ordering, Now listening
  spine_text.py             title cleaning and the typesetting ladder
  render_spines.py          shelf planning, spines, face-outs, labels
  render_now.py             the Now listening column
  render_screen.py          the full frame and RGB565 conversion
  display_fb.py             framebuffer geometry, writes and DPMS blank
  display_png.py            the PNG display: atomic frame writes and a frame counter
  fonts/                    EB Garamond and Inter (OFL)
scripts/
  install.sh                idempotent Pi installer, with --dry-run
  selftest.py               renders the fixtures and checks the framebuffer
  preview.py                renders the live library to PNG (and RGB565 bytes)
  record_fixtures.py        records sanitized Audiobookshelf responses for the tests (GET only)
  make_icons.py             icons for the old InkyPi plugin grid
ha/estante_screen.yaml      Home Assistant rest_command and automations
Dockerfile, requirements.txt  the container for the PNG display
deploy/container/           compose file and notes for running it off the Pi
tests/                      the suite, fake_abs.py and the recorded fixtures
docs/images, docs/readme    the images in this README
```

## Straight talk

- The covers in the recorded fixtures stop at 19, so in the offline renders most
  finished books facing out are flat squares in their spine colour rather than covers.
  That is why the animation at the top pages through the spine-heavy sections. The
  `docs/images` screenshots come from the real library and show covers.
- The 57 before the ladder comes from the test suite's own note on that change; I did
  not rebuild the old code to count it again. The 1 after it, and every count in the
  ladder chart, I recounted on 2026-12-01.
- The Pi timings (0.8 s a frame, 0.2 s for the conversion) were measured on the Pi
  while building it and were not re-measured for this README. The stage chart is the development
  server and says so.
- The HTTP API has no auth by design. Keep it on a trusted LAN, behind nothing that
  forwards it to the internet.
- It runs on one Pi in one room. It has not been tried on other Pi models, other
  framebuffer depths beyond 16 and 32 bpp, or screens that are not 1920x1080.
- There is no on-screen error page: when Audiobookshelf is down the last frame stays
  up and the journal says why.

## License

GPL-3.0, see `LICENSE`. EB Garamond and Inter are under the SIL Open Font License 1.1
(`plugins/estante_lib/fonts/OFL.txt`). The cover images in the test fixtures and
screenshots belong to their publishers.
