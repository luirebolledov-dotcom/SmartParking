"""Ejecuta database/smartparking.sql en MySQL sin pasar por phpMyAdmin.

Uso (desde la carpeta del repositorio, con MySQL encendido en XAMPP):
    python -m src.smartparking.persistencia.importar_sql

Es seguro repetirlo: el script SQL usa IF NOT EXISTS e INSERT IGNORE,
así que solo agrega lo que falta y no borra datos.
"""
import os

from ..modelo.errores import ErrorPersistencia
from ..rutas import DATA_DIR
from .config_bd import ConfigBD
from .conexion import ConexionBD

RUTA_SQL = os.path.normpath(os.path.join(DATA_DIR, "..", "database", "smartparking.sql"))


def importar(ruta_sql: str = RUTA_SQL, config: ConfigBD = None) -> int:
    """Ejecuta todas las sentencias del archivo. Devuelve el total de filas afectadas."""
    with open(ruta_sql, encoding="utf-8") as f:
        sql = f.read()
    insertadas = 0
    # Sin base seleccionada: el propio script la crea si no existe.
    with ConexionBD(config).abrir(usar_base=False, multiples_sentencias=True) as conexion:
        try:
            with conexion.cursor() as cur:
                cur.execute(sql)
                while True:
                    if cur.rowcount and cur.rowcount > 0:
                        insertadas += cur.rowcount
                    if not cur.nextset():
                        break
            conexion.commit()
        except Exception as e:
            conexion.rollback()
            raise ErrorPersistencia(f"Error al ejecutar {os.path.basename(ruta_sql)}: {e}") from e
    return insertadas


def main():
    print(f"Importando {RUTA_SQL} ...")
    filas = importar()
    print(f"Listo. Filas afectadas: {filas}")


if __name__ == "__main__":
    main()
