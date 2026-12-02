CREATE TABLE IF NOT EXISTS canales (
  id text PRIMARY KEY,
  nombre text
);

CREATE TABLE IF NOT EXISTS segmentos (
  id bigserial PRIMARY KEY,
  canal_id text REFERENCES canales(id),
  ruta text UNIQUE NOT NULL,
  ruta_proxy text,
  borrado boolean DEFAULT false,
  inicio timestamptz NOT NULL,
  duracion real,
  estado_vision text DEFAULT 'pendiente',
  estado_audio text DEFAULT 'pendiente',
  seg_vision real,
  seg_audio real,
  creado timestamptz DEFAULT now()
);
CREATE INDEX IF NOT EXISTS segmentos_canal_inicio ON segmentos(canal_id, inicio);

CREATE TABLE IF NOT EXISTS detecciones (
  id bigserial PRIMARY KEY,
  segmento_id bigint REFERENCES segmentos(id) ON DELETE CASCADE,
  ts timestamptz NOT NULL,
  personas int NOT NULL,
  cajas jsonb
);
CREATE INDEX IF NOT EXISTS detecciones_ts ON detecciones(ts);

CREATE TABLE IF NOT EXISTS transcripciones (
  id bigserial PRIMARY KEY,
  segmento_id bigint REFERENCES segmentos(id) ON DELETE CASCADE,
  inicio timestamptz NOT NULL,
  fin timestamptz NOT NULL,
  texto text NOT NULL
);
CREATE INDEX IF NOT EXISTS transcripciones_texto ON transcripciones USING gin (to_tsvector('spanish', texto));

CREATE TABLE IF NOT EXISTS clips (
  id bigserial PRIMARY KEY,
  canal_id text REFERENCES canales(id),
  inicio timestamptz NOT NULL,
  fin timestamptz NOT NULL,
  ruta text NOT NULL,
  creado timestamptz DEFAULT now()
);
