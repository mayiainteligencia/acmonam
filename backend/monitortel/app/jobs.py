import json
import subprocess
import tempfile
import time
from datetime import timedelta
from pathlib import Path

from . import config
from .db import conn

_yolo = None
_whisper = None


def _get_yolo():
    global _yolo
    if _yolo is None:
        from ultralytics import YOLO
        _yolo = YOLO(config.YOLO_MODEL)
    return _yolo


def _get_whisper():
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8", cpu_threads=4)
    return _whisper


def _segmento(sid):
    with conn() as c:
        return c.execute("select * from segmentos where id=%s", (sid,)).fetchone()


def _error(sid, col):
    with conn() as c:
        c.execute(f"update segmentos set {col}='error' where id=%s", (sid,))


def procesar_vision(sid):
    s, t0 = _segmento(sid), time.time()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", s["ruta"],
                 "-vf", f"fps={config.VISION_FPS},scale=640:-2", "-q:v", "4", f"{tmp}/%06d.jpg"],
                check=True,
            )
            model = _get_yolo()
            rows = []
            for i, f in enumerate(sorted(Path(tmp).glob("*.jpg"))):
                r = model.predict(str(f), classes=[0], conf=0.4, verbose=False)[0]
                if len(r.boxes):
                    ts = s["inicio"] + timedelta(seconds=i / config.VISION_FPS)
                    rows.append((sid, ts, len(r.boxes), json.dumps(r.boxes.xyxyn.tolist())))
        with conn() as c:
            c.execute("delete from detecciones where segmento_id=%s", (sid,))
            with c.cursor() as cur:
                cur.executemany(
                    "insert into detecciones(segmento_id, ts, personas, cajas) values (%s,%s,%s,%s)", rows
                )
            c.execute(
                "update segmentos set estado_vision='ok', seg_vision=%s where id=%s", (time.time() - t0, sid)
            )
    except Exception:
        _error(sid, "estado_vision")
        raise


def procesar_audio(sid):
    s, t0 = _segmento(sid), time.time()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            wav = f"{tmp}/a.wav"
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", s["ruta"],
                 "-vn", "-ac", "1", "-ar", "16000", wav],
                check=True,
            )
            partes, _ = _get_whisper().transcribe(wav, language="es", vad_filter=True)
            rows = [
                (sid, s["inicio"] + timedelta(seconds=p.start), s["inicio"] + timedelta(seconds=p.end), p.text.strip())
                for p in partes
            ]
        with conn() as c:
            c.execute("delete from transcripciones where segmento_id=%s", (sid,))
            with c.cursor() as cur:
                cur.executemany(
                    "insert into transcripciones(segmento_id, inicio, fin, texto) values (%s,%s,%s,%s)", rows
                )
            c.execute(
                "update segmentos set estado_audio='ok', seg_audio=%s where id=%s", (time.time() - t0, sid)
            )
    except Exception:
        _error(sid, "estado_audio")
        raise
