import json
from pathlib import Path

from nexus_earth_live_v3 import STREAMS, render_html


def export_site(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "index.html").write_text(render_html(), encoding="utf-8")
    (directory / "streams.json").write_text(
        json.dumps(STREAMS, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    export_site(Path("public"))
