# Estante in a container, drawing to a PNG

The Pi draws straight into its framebuffer. This directory runs the same conductor on
a server with no screen of its own: with `"display": "png"` every frame is written to a
PNG file, and another server (a dashboard, a kiosk page) shows that image. The Pi
install in `scripts/install.sh` is unchanged and stays the way back.

## What runs

- Image: `python:3.12-slim` with Pillow from `requirements.txt` (pinned), the conductor
  and the renderer. No framebuffer, no devices.
- Container `estante`, host network, `mem_limit` 256m with the same `memswap_limit`,
  json-file logs capped at 50m x 3, restart unless stopped.
- Volumes: the data directory on `/data` (cover cache, `spines.json`, `state.json`,
  `frame.png`) and the config file read-only on `/etc/estante/estante.json`.

## Setup

1. Write the config (mode 600, readable by the container's user) from
   `ctl/estante.example.json`. The keys that matter here:

   ```json
   {
     "listen": "127.0.0.1",
     "port": 8361,
     "abs_url": "http://<audiobookshelf-host>:13378",
     "abs_token": "<GET-only API token>",
     "display": "png",
     "png_path": "/data/frame.png",
     "state_dir": "/data",
     "canvas": [1920, 1080],
     "rotate": 0,
     "shelf_minutes": 0,
     "cover_width": 200,
     "now_cover_width": 520
   }
   ```

   `listen` 127.0.0.1 keeps the API (no auth) to the host; the server that shows the
   image talks to it there. `shelf_minutes` 0 switches the timed turn off: the shelf is
   shown on request, so the section moves only with `/show`, `/swap` or a new book in
   Now listening, and the footer drops its "next shelf in" clause.

2. `cp .env.example .env` and set `ESTANTE_CONFIG_FILE=<config-dir>/estante.json`
   (and `ESTANTE_DATA`, `ESTANTE_UID`/`ESTANTE_GID` when they differ from the defaults).
   Set `ESTANTE_TZ` to the room's time zone: the dates on screen use local time, and the
   container is UTC otherwise.
   Create the data directory, owned by that user.

3. From this directory: `docker compose up -d --build`.

## Check

```bash
curl -s 127.0.0.1:8361/state          # now_listening with author and cover, "frame" >= 1
curl -s 127.0.0.1:8361/frame.png -o /tmp/shelf.png && file /tmp/shelf.png   # 1920 x 1080 PNG
curl -s -o /dev/null -w '%{http_code}\n' 127.0.0.1:8361/cover              # 200 while a book is on
```

## What the PNG display changes

- `GET /frame.png` answers the last frame (`Cache-Control: no-store`, the frame number
  in `X-Estante-Frame`); 404 before the first frame, and on the framebuffer display.
- `GET /state` carries `"frame"`, the number of frames written since start (a page can
  load `/frame.png?f=<frame>` only when it changed).
- `GET /cover` answers the Now listening cover JPEG, 404 when there is none (both
  displays).
- The file is replaced atomically (a temporary file in the same directory, then a
  rename), so a reader never gets half a frame.
- `/screen` still works: off stops new frames and `/frame.png` keeps the last one.
  There is no panel to power, so the server showing the image owns the screen's
  power; leave the screen on here.
