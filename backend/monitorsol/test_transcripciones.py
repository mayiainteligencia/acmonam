import os, sqlite3, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
os.chdir(tempfile.mkdtemp())  # BD temporal: DB_PATH es relativo, no toca la real

import core.session_manager as sm
import transcripciones as t

sm.transcribir = lambda path, kws: {"chunk_s1_0.wav": "hola radio", "chunk_s1_1.wav": ""}[os.path.basename(path)]
t._instalar()  # envuelve el falso, como en produccion envuelve al real
sm.sesiones_activas["s1"] = {"emisora_nombre": "Radio X"}

assert sm.transcribir("/tmp/chunk_s1_0.wav", ["otra"]) == "hola radio"  # sin match con ninguna keyword
assert sm.transcribir("/tmp/chunk_s1_1.wav", []) == ""                   # silencio tambien se guarda
rows = sqlite3.connect("db/testigos.sqlite").execute(
    "SELECT sesion_id, emisora_nombre, texto FROM transcripciones ORDER BY id").fetchall()
assert rows == [("s1", "Radio X", "hola radio"), ("s1", "Radio X", "")], rows
print("ok")
