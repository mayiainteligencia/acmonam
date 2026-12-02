import logging
import subprocess
import time
from pathlib import Path

from . import config
from .db import conn

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("retention")


def limpiar():
    with conn() as c:
        viejos = c.execute(
            "select id, canal_id, ruta from segmentos where not borrado "
            "and estado_vision='ok' and estado_audio='ok' "
            "and inicio < now() - make_interval(days => %s)",
            (config.RETENTION_DAYS,),
        ).fetchall()
    for s in viejos:
        origen = Path(s["ruta"])
        proxy = config.DATA_DIR / "proxy" / s["canal_id"] / (origen.stem + ".mp4")
        proxy.parent.mkdir(parents=True, exist_ok=True)
        try:
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(origen),
                 "-vf", "scale=-2:480", "-c:v", "libx264", "-crf", "30", "-preset", "veryfast",
                 "-c:a", "aac", "-b:a", "64k", str(proxy)],
                check=True,
            )
            origen.unlink(missing_ok=True)
            with conn() as c:
                c.execute("update segmentos set borrado=true, ruta_proxy=%s where id=%s", (str(proxy), s["id"]))
        except Exception:
            log.exception("falló proxy de %s", origen)


if __name__ == "__main__":
    while True:
        limpiar()
        time.sleep(3600)
