# estante-ctl with the PNG display: renders the shelf to a PNG file and serves it
# over HTTP, for a host that shows the image itself (no framebuffer in the container).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ESTANTE_CONFIG=/etc/estante/estante.json

WORKDIR /opt/estante
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    # the dates on screen follow TZ (set in compose), which needs the zone database:
    # tzdata ships in the slim base image; fail the build if a new base drops it
    && test -f /usr/share/zoneinfo/UTC

COPY ctl/estante_ctl.py ctl/
COPY plugins/estante_lib plugins/estante_lib

USER 1000:1000
CMD ["python", "ctl/estante_ctl.py"]
