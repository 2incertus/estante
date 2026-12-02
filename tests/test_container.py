"""The container files for the PNG display (deploy/container/)."""
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEPLOY = REPO / "deploy" / "container"


def test_compose_file():
    compose = (DEPLOY / "docker-compose.yml").read_text()
    for line in (
        "container_name: estante",
        "network_mode: host",
        "mem_limit: 256m",
        "memswap_limit: 256m",
        "TZ: ${ESTANTE_TZ:-UTC}",
        "context: ../..",
    ):
        assert line in compose, line
    assert ":/etc/estante/estante.json:ro" in compose


def test_env_example_documents_every_variable():
    env = (DEPLOY / ".env.example").read_text()
    for name in ("ESTANTE_CONFIG_FILE", "ESTANTE_DATA", "ESTANTE_UID", "ESTANTE_GID", "ESTANTE_TZ"):
        assert f"{name}=" in env, name


def test_image_has_zoneinfo():
    # TZ only works when the image carries the zone database
    assert "tzdata" in (REPO / "Dockerfile").read_text()
