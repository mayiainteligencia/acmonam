# ACAM — MAYIA escucha

Monitoreo de radio en vivo: captura streams, transcribe con Whisper, detecta keywords/pautas y las muestra en un dashboard.

**Para correrlo, lee [COMO_CORRER.md](COMO_CORRER.md).** Para contexto de arquitectura (humanos y Claude Code), lee [CLAUDE.md](CLAUDE.md).

## Setup rápido (primera vez)

Requisitos: Node 18+, Python 3.12, `ffmpeg` (`brew install ffmpeg`).

```bash
# 1. Monitor Python (:8001)
cd backend/monitorsol
python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Backend Node (:3001) — solo para el chat del header
cd ../ && cp .env.example .env     # poner GEMINI_API_KEY
npm install

# 3. Frontend (:5173)
cd ../frontend && npm install
```

Luego arranca los 3 procesos como indica COMO_CORRER.md y abre http://localhost:5173.
