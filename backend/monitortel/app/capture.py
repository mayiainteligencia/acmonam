import logging
import re
import subprocess
import threading
import time
from datetime import datetime, timezone

import yaml
from redis import Redis
from rq import Queue, Retry

from . import config
from .db import conn

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
log = logging.getLogger("capture")
FECHA = re.compile(r"_(\d{8}_\d{6})\.ts$")
RETRY = Retry(max=3, interval=[10, 30, 60])


def comando(canal):
    src = canal["source"]
    es_red = src.startswith(("http", "rtmp", "rtsp", "udp", "srt"))
    out = config.DATA_DIR / "segmentos" / canal["id"]
    out.mkdir(parents=True, exist_ok=True)
    c = ["ffmpeg", "-hide_banner", "-loglevel", "warning"]
    if src.startswith("http"):
        c += ["-rw_timeout", "15000000"]
    if not es_red:  # archivo local: simula tiempo real y se repite
        c += ["-re", "-stream_loop", "-1"]
    c += [
        "-i", src, "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy",
        "-f", "segment", "-segment_time", str(config.SEGMENT_SECONDS),
        "-segment_format", "mpegts", "-strftime", "1", "-reset_timestamps", "1",
        str(out / f"{canal['id']}_%Y%m%d_%H%M%S.ts"),
    ]
    return c


def capturar(canal):
    while True:
        log.info("iniciando captura %s", canal["id"])
        r = subprocess.run(comando(canal))
        log.warning("%s se detuvo (código %s), reintento en 5s", canal["id"], r.returncode)
        time.sleep(5)


def duracion(ruta):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True,
    )
    try:
        return float(out.stdout.strip())
    except ValueError:
        return None


def registrar(f, qv, qa):
    m = FECHA.search(f.name)
    if not m:
        return
    inicio = datetime.strptime(m.group(1), "%Y%m%d_%H%M%S").replace(tzinfo=timezone.utc)
    with conn() as c:
        row = c.execute(
            "insert into segmentos(canal_id, ruta, inicio, duracion) values (%s,%s,%s,%s) "
            "on conflict (ruta) do nothing returning id",
            (f.parent.name, str(f), inicio, duracion(f)),
        ).fetchone()
    if row:
        qv.enqueue("app.jobs.procesar_vision", row["id"], retry=RETRY, job_timeout=1800)
        qa.enqueue("app.jobs.procesar_audio", row["id"], retry=RETRY, job_timeout=1800)
        log.info("segmento %s encolado", f.name)


def main():
    with open(config.CHANNELS_FILE) as fh:
        canales = yaml.safe_load(fh)["canales"]
    with conn() as c:
        for ch in canales:
            c.execute(
                "insert into canales(id, nombre) values (%s,%s) "
                "on conflict (id) do update set nombre = excluded.nombre",
                (ch["id"], ch.get("nombre", ch["id"])),
            )
    for ch in canales:
        threading.Thread(target=capturar, args=(ch,), daemon=True).start()

    r = Redis.from_url(config.REDIS_URL)
    qv, qa = Queue("vision", connection=r), Queue("audio", connection=r)
    vistos = set()
    while True:
        for f in (config.DATA_DIR / "segmentos").glob("*/*.ts"):
            if f in vistos or time.time() - f.stat().st_mtime < 5:  # aún se está escribiendo
                continue
            try:
                registrar(f, qv, qa)
                vistos.add(f)
            except Exception:
                log.exception("no se pudo registrar %s", f)
        time.sleep(10)


if __name__ == "__main__":
    main()
