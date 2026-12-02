import subprocess
import tempfile
from datetime import timezone

from . import config
from .db import conn


def crear_clip(canal, inicio, fin):
    with conn() as c:
        segs = c.execute(
            "select * from segmentos where canal_id=%s and not borrado and inicio < %s "
            "and inicio + make_interval(secs => coalesce(duracion,0)) > %s order by inicio",
            (canal, fin, inicio),
        ).fetchall()
    if not segs:
        raise ValueError("sin segmentos originales en ese rango")

    lineas = []
    for s in segs:
        a = max(0.0, (inicio - s["inicio"]).total_seconds())
        b = min(s["duracion"], (fin - s["inicio"]).total_seconds())
        lineas += [f"file '{s['ruta']}'", f"inpoint {a:.3f}", f"outpoint {b:.3f}"]

    out_dir = config.DATA_DIR / "clips" / canal
    out_dir.mkdir(parents=True, exist_ok=True)
    nombre = f"{canal}_{inicio.astimezone(timezone.utc):%Y%m%d_%H%M%S}_{fin.astimezone(timezone.utc):%H%M%S}.mp4"
    out = out_dir / nombre

    with tempfile.NamedTemporaryFile("w", suffix=".txt") as lista:
        lista.write("\n".join(lineas))
        lista.flush()
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
             "-i", lista.name, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", str(out)],
            check=True,
        )
    with conn() as c:
        c.execute(
            "insert into clips(canal_id, inicio, fin, ruta) values (%s,%s,%s,%s)",
            (canal, inicio, fin, str(out)),
        )
    return str(out)


def buscar(texto=None, canal=None, desde=None, hasta=None, solo_con_personas=False, limite=50):
    where, params = ["true"], []
    if texto:
        where.append("to_tsvector('spanish', t.texto) @@ plainto_tsquery('spanish', %s)")
        params.append(texto)
    if canal:
        where.append("s.canal_id = %s")
        params.append(canal)
    if desde:
        where.append("t.inicio >= %s")
        params.append(desde)
    if hasta:
        where.append("t.inicio <= %s")
        params.append(hasta)
    if solo_con_personas:
        where.append("exists (select 1 from detecciones d where d.segmento_id = t.segmento_id "
                     "and d.ts between t.inicio and t.fin)")
    sql = (
        "select s.canal_id, t.inicio, t.fin, t.texto from transcripciones t "
        "join segmentos s on s.id = t.segmento_id where " + " and ".join(where) +
        " order by t.inicio desc limit %s"
    )
    with conn() as c:
        return c.execute(sql, params + [limite]).fetchall()
