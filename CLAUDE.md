# ACAM — contexto para Claude Code

Si el usuario es nuevo en el repo (clonó recién), guíalo: verifica `ffmpeg`, Python 3.12, Node; ayúdalo a crear el venv e instalar dependencias (ver README.md) y a levantar los 3 procesos (ver COMO_CORRER.md). No asumas que ya está instalado nada: `venv/`, `node_modules/`, `.env` y `dist/` NO están en git.

## Qué es
Dashboard "MAYIA escucha": monitorea emisoras de radio por streaming, transcribe el audio en chunks de ~5 s con Whisper, detecta keywords y guarda "testigos" (clips de audio + texto). También compara contra una pauta contratada (cumplimiento de spots/impactos) y exporta a Excel.

## Arquitectura (3 procesos, todo entra por :5173)
| Servicio | Carpeta | Puerto | Stack |
|---|---|---|---|
| Monitor | `backend/monitorsol` | 8001 | Python/FastAPI, openai-whisper, ffmpeg, SQLite |
| API chat | `backend` | 3001 | Node/Express, Gemini (solo `/api/chat/message`) |
| Frontend | `frontend` | 5173 | React 19 + Vite + TS, recharts |

Vite hace proxy: `/api/monitor/*`→8001, `/api/chat/*`→3001, `/ws/*`→8001 (WebSocket). Ver `frontend/vite.config.ts` y `frontend/CLAUDE.md` (convenciones del front).

## Monitor (backend/monitorsol)
- `main.py` app FastAPI; `pauta.py` cumplimiento de pauta (dedup de testigos entre sesiones paralelas); `audio_testigos.py` sirve WAV con soporte HTTP Range (Safari/iOS); `export_excel.py`; `transcripciones.py` guarda TODO chunk transcrito en la tabla `transcripciones` (testigos solo guarda matches).
- Config por env: `MONITOR_MAX_SESIONES` (def. 3), `MONITOR_WORKERS`, `MONITOR_MODELO` (def. `base`).
- Datos en `db/testigos.sqlite` y `db/audio/` (ignorados por git).
- **Ojo:** varios módulos (`api/`, `core/keyword_detector`, `session_manager`, `stream_capture`, `db/models`, `testigos_repo`) están en git solo como `.pyc` (Python 3.12, sin fuente); `config.py` y `core/transcriber.py` sí tienen fuente y ganan sobre su `.pyc`. Usa Python 3.12 y NO uses `uvicorn --reload`. Para editar esos módulos hace falta reconstruir la fuente (existen copias en proyectos hermanos como g500/CerebroElectoral).
- Las keywords son sensibles a acentos; el matcher es palabra completa por chunk de 5 s.
- Tests sueltos: `python test_pauta_dedup.py`, `python test_transcripciones.py`. Benchmark: `bench_whisper.py`.

## Otros
- `backend/monitortel`: captura de TV (Docker, aparte del flujo principal). `backend/datalab`: análisis de datos electorales (Python).
- Secretos: `backend/.env` (GEMINI_API_KEY) nunca se commitea; usa `.env.example`.
