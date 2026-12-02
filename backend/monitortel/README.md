# monitortel — monitoreo de TV abierta (ACAM)

Independiente de monitorsol: su propio compose, BD y colas.

## Probar con video local
1. Copia un video a `data/pruebas/muestra.mp4` (con audio en español).
2. `docker compose up -d --build`
3. Espera ~2 min a que cierre el primer segmento y revisa: `docker compose exec capture python -m app.cli estado`
4. Buscar: `docker compose exec capture python -m app.cli buscar --texto "palabra" --con-personas`
5. Clip: `docker compose exec capture python -m app.cli clip --canal prueba --inicio 2026-11-10T14:00:10 --fin 2026-11-10T14:00:40` (sin zona = UTC)

## Señal real
Cambia `source` en `channels.yml` por la URL del stream (http/rtmp/rtsp/udp/srt) y `docker compose restart capture`.

## Notas
- Segmentos en `data/segmentos`, clips en `data/clips`, proxies 480p en `data/proxy`; el original se borra tras `RETENTION_DAYS`.
- El clip copia el video (`-c copy`), así que el corte cae en el keyframe más cercano, no al cuadro exacto.
- Workers con `SimpleWorker`: el modelo se carga una vez por proceso. Si un job falla se reintenta 3 veces sin detener la captura.
- Un worker por cola; para más canales sube réplicas con `docker compose up -d --scale vision=2`.
