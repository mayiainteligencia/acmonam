import argparse
from datetime import datetime, timezone

from redis import Redis
from rq import Queue

from . import clips, config
from .db import conn


def fecha(s):
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def estado():
    r = Redis.from_url(config.REDIS_URL)
    for q in ("vision", "audio"):
        print(f"cola {q}: {Queue(q, connection=r).count} pendientes")
    with conn() as c:
        rows = c.execute(
            "select estado_vision v, estado_audio a, count(*) n, "
            "round(avg(seg_vision/nullif(duracion,0))::numeric,3) rtf_vision, "
            "round(avg(seg_audio/nullif(duracion,0))::numeric,3) rtf_audio "
            "from segmentos group by 1,2 order by 1,2"
        ).fetchall()
    for x in rows:
        print(x)


def main():
    p = argparse.ArgumentParser(prog="monitortel")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("estado")
    c = sub.add_parser("clip")
    c.add_argument("--canal", required=True)
    c.add_argument("--inicio", required=True, help="ISO, ej. 2026-11-10T14:00:00-06:00 (sin zona = UTC)")
    c.add_argument("--fin", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("--texto")
    b.add_argument("--canal")
    b.add_argument("--desde", type=fecha)
    b.add_argument("--hasta", type=fecha)
    b.add_argument("--con-personas", action="store_true")
    a = p.parse_args()

    if a.cmd == "estado":
        estado()
    elif a.cmd == "clip":
        print(clips.crear_clip(a.canal, fecha(a.inicio), fecha(a.fin)))
    else:
        for r in clips.buscar(a.texto, a.canal, a.desde, a.hasta, a.con_personas):
            print(r["canal_id"], r["inicio"].isoformat(), "|", r["texto"])


if __name__ == "__main__":
    main()
