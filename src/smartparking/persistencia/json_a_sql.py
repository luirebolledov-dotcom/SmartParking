"""Convierte los archivos JSON de data/ en un script SQL para MySQL/MariaDB (XAMPP).

Uso (desde la carpeta del repositorio):
    python -m src.smartparking.persistencia.json_a_sql

Genera database/smartparking.sql, que se puede importar en phpMyAdmin
o con: C:\\xampp\\mysql\\bin\\mysql.exe -u root < database\\smartparking.sql

El script es seguro de reimportar: crea la base y las tablas solo si no
existen e inserta los datos con INSERT IGNORE, así que no borra registros
que la aplicación ya haya guardado.
"""
import json
import os
from datetime import datetime

from ..rutas import DATA_DIR

NOMBRE_BD = "smartparking"
RUTA_SALIDA = os.path.join(DATA_DIR, "..", "database", "smartparking.sql")
FORMATO_FECHA_JSON = "%Y-%m-%d %H:%M"

ESQUEMA = f"""\
CREATE DATABASE IF NOT EXISTS `{NOMBRE_BD}`
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `{NOMBRE_BD}`;

CREATE TABLE IF NOT EXISTS clientes (
  rut       VARCHAR(12)  NOT NULL,
  nombre    VARCHAR(100) NOT NULL,
  email     VARCHAR(120) NOT NULL,
  telefono  VARCHAR(20)  NOT NULL,
  tipo      ENUM('NORMAL','PREMIUM') NOT NULL DEFAULT 'NORMAL',
  PRIMARY KEY (rut)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS espacios (
  numero     VARCHAR(10)  NOT NULL,
  tipo       ENUM('Auto','Moto','Electrico') NOT NULL,
  ubicacion  VARCHAR(100) NOT NULL,
  potencia   DECIMAL(6,2) NULL COMMENT 'kW, solo para espacios eléctricos',
  estado     ENUM('DISPONIBLE','OCUPADO','MANTENIMIENTO') NOT NULL DEFAULT 'DISPONIBLE',
  PRIMARY KEY (numero)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS vehiculos (
  patente      VARCHAR(10) NOT NULL,
  tipo         ENUM('AUTOMOVIL','MOTOCICLETA','ELECTRICO') NOT NULL,
  rut_cliente  VARCHAR(12) NOT NULL,
  PRIMARY KEY (patente),
  CONSTRAINT fk_vehiculo_cliente FOREIGN KEY (rut_cliente)
    REFERENCES clientes (rut) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS registros (
  id_registro       INT           NOT NULL,
  rut_cliente       VARCHAR(12)   NOT NULL,
  patente_vehiculo  VARCHAR(10)   NOT NULL,
  numero_espacio    VARCHAR(10)   NOT NULL,
  fecha_entrada     DATETIME      NOT NULL,
  fecha_salida      DATETIME      NULL COMMENT 'NULL mientras el vehículo sigue dentro',
  estado            ENUM('ACTIVO','FINALIZADO') NOT NULL DEFAULT 'ACTIVO',
  total             DECIMAL(10,2) NOT NULL DEFAULT 0,
  PRIMARY KEY (id_registro),
  CONSTRAINT fk_registro_cliente FOREIGN KEY (rut_cliente)
    REFERENCES clientes (rut) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_registro_vehiculo FOREIGN KEY (patente_vehiculo)
    REFERENCES vehiculos (patente) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_registro_espacio FOREIGN KEY (numero_espacio)
    REFERENCES espacios (numero) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
"""


def sql_literal(valor) -> str:
    """Convierte un valor de Python en un literal SQL seguro."""
    if valor is None:
        return "NULL"
    if isinstance(valor, bool):
        return "1" if valor else "0"
    if isinstance(valor, (int, float)):
        return repr(valor)
    if isinstance(valor, datetime):
        valor = valor.strftime("%Y-%m-%d %H:%M:%S")
    texto = str(valor).replace("\\", "\\\\").replace("'", "''")
    return f"'{texto}'"


def fecha_json_a_datetime(texto):
    """'2026-11-02 10:00' -> datetime; 'Pendiente' o vacío -> None."""
    if not texto or texto == "Pendiente":
        return None
    return datetime.strptime(texto, FORMATO_FECHA_JSON)


def _insert(tabla: str, columnas: list, filas: list) -> str:
    if not filas:
        return f"-- (sin datos para {tabla})\n"
    valores = ",\n".join(
        "  (" + ", ".join(sql_literal(v) for v in fila) + ")" for fila in filas
    )
    return f"INSERT IGNORE INTO {tabla} ({', '.join(columnas)}) VALUES\n{valores};\n"


def _cargar_json(nombre: str, data_dir: str) -> list:
    ruta = os.path.join(data_dir, nombre)
    if not os.path.exists(ruta):
        return []
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def generar_sql(data_dir: str = DATA_DIR):
    """Devuelve (sql, advertencias) a partir de los JSON de data_dir."""
    clientes = _cargar_json("clientes.json", data_dir)
    espacios = _cargar_json("espacios.json", data_dir)
    vehiculos = _cargar_json("vehiculos.json", data_dir)
    registros = _cargar_json("registros.json", data_dir)

    advertencias = []
    ruts = {c["rut"] for c in clientes}
    numeros = {e["numero"] for e in espacios}

    vehiculos_validos = []
    for v in vehiculos:
        if v["rut_cliente"] not in ruts:
            advertencias.append(f"Vehículo {v['patente']} omitido: el cliente {v['rut_cliente']} no existe.")
            continue
        vehiculos_validos.append(v)
    patentes = {v["patente"].upper() for v in vehiculos_validos}

    registros_validos = []
    for r in registros:
        faltantes = []
        if r["rut_cliente"] not in ruts: faltantes.append(f"cliente {r['rut_cliente']}")
        if r["patente_vehiculo"].upper() not in patentes: faltantes.append(f"vehículo {r['patente_vehiculo']}")
        if r["numero_espacio"] not in numeros: faltantes.append(f"espacio {r['numero_espacio']}")
        if faltantes:
            advertencias.append(f"Registro {r['id_registro']} omitido: no existe {', '.join(faltantes)}.")
            continue
        registros_validos.append(r)

    partes = [
        "-- ============================================================\n",
        "-- SmartParking: esquema y datos migrados desde data/*.json\n",
        f"-- Generado: {datetime.now():%Y-%m-%d %H:%M}\n",
        "-- Generado por: python -m src.smartparking.persistencia.json_a_sql\n",
        "-- Reimportarlo no borra datos existentes (IF NOT EXISTS + INSERT IGNORE).\n",
        "-- ============================================================\n\n",
        "SET NAMES utf8mb4;\n\n",
        ESQUEMA,
        "\n-- ---------------------------- Datos ----------------------------\n",
        _insert("clientes", ["rut", "nombre", "email", "telefono", "tipo"],
                [(c["rut"], c["nombre"], c["email"], c["telefono"], c["tipo"]) for c in clientes]),
        _insert("espacios", ["numero", "tipo", "ubicacion", "potencia", "estado"],
                [(e["numero"], e["tipo"], e["ubicacion"], e.get("potencia"), e.get("estado", "DISPONIBLE"))
                 for e in espacios]),
        _insert("vehiculos", ["patente", "tipo", "rut_cliente"],
                [(v["patente"].upper(), v["tipo"], v["rut_cliente"]) for v in vehiculos_validos]),
        _insert("registros", ["id_registro", "rut_cliente", "patente_vehiculo", "numero_espacio",
                              "fecha_entrada", "fecha_salida", "estado", "total"],
                [(r["id_registro"], r["rut_cliente"], r["patente_vehiculo"].upper(), r["numero_espacio"],
                  fecha_json_a_datetime(r["fecha_entrada"]), fecha_json_a_datetime(r["fecha_salida"]),
                  r["estado"], float(r["total"])) for r in registros_validos]),
    ]
    return "".join(partes), advertencias


def main():
    sql, advertencias = generar_sql()
    ruta = os.path.normpath(RUTA_SALIDA)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="\n") as f:
        f.write(sql)
    for a in advertencias:
        print("ADVERTENCIA:", a)
    print(f"Script SQL generado en: {ruta}")


if __name__ == "__main__":
    main()
