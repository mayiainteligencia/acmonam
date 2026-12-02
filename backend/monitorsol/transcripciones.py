"""Guarda el texto de CADA chunk transcrito (haya o no match) en la tabla `transcripciones`.

`testigos` no cambia: sigue siendo solo coincidencias. Esto es adicional y sirve para
re-evaluar con keywords nuevas y distinguir "no se dijo" de "no se buscó".

Igual que audio_testigos.py, se engancha por monkeypatch a core.session_manager (sin fuente
en ACAM): envuelve `transcribir`, que el loop llama por cada chunk. Si algo falla aqui, se
imprime y el pipeline sigue igual. Pon GUARDAR_TRANSCRIPCIONES = False para desactivarlo.
"""
import os
import re
import sqlite3
from datetime import datetime

import core.session_manager as sm
from config import DB_PATH

GUARDAR_TRANSCRIPCIONES = True

DDL = """
CREATE TABLE IF NOT EXISTS transcripciones (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    sesion_id      TEXT NOT NULL,
    emisora_nombre TEXT,
    timestamp      TEXT NOT NULL,   -- hora local del servidor (TZ Mexico), igual que testigos
    texto          TEXT NOT NULL    -- '' si Whisper no devolvio nada (silencio/musica)
);
CREATE INDEX IF NOT EXISTS idx_transc_emisora_ts ON transcripciones(emisora_nombre, timestamp);
CREATE INDEX IF NOT EXISTS idx_transc_sesion ON transcripciones(sesion_id);
"""


def _crear():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with sqlite3.connect(DB_PATH) as c:
        c.executescript(DDL)


def _guardar(audio_path: str, texto: str):
    m = re.fullmatch(r"chunk_(.+)_\d+\.wav", os.path.basename(audio_path))  # nombre que arma stream_capture
    if not m:
        return
    sid = m[1]
    nombre = sm.sesiones_activas.get(sid, {}).get("emisora_nombre")
    c = sqlite3.connect(DB_PATH, timeout=10)  # corre en hilo del executor; WAL permite escribir junto a otras conexiones
    try:
        with c:
            c.execute("INSERT INTO transcripciones (sesion_id, emisora_nombre, timestamp, texto) VALUES (?,?,?,?)",
                      (sid, nombre, datetime.now().isoformat(), texto or ""))
    finally:
        c.close()


def _instalar():
    orig = sm.transcribir

    def transcribir(audio_path, keywords):
        texto = orig(audio_path, keywords)
        try:
            _guardar(audio_path, texto)
        except Exception as e:
            print(f"[transcripciones] {e}")
        return texto

    sm.transcribir = transcribir


if GUARDAR_TRANSCRIPCIONES:
    _crear()
    _instalar()
