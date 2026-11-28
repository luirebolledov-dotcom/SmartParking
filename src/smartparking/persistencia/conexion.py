"""Gestión centralizada de la conexión a MySQL (XAMPP).

Es el único lugar del programa que abre conexiones: toma el servidor, el
puerto, el usuario, la contraseña y la base desde ConfigBD, y usa PyMySQL
como conector. Cada operación abre su conexión con abrir() y esta se cierra
siempre al terminar (bloque finally), aunque ocurra un error.
"""
from contextlib import contextmanager

from ..modelo.errores import ErrorPersistencia
from .config_bd import ConfigBD

# Códigos de error de MySQL más comunes al conectar
ERROR_ACCESO_DENEGADO = 1045
ERROR_BD_NO_EXISTE = 1049
ERROR_SIN_SERVIDOR = 2003


class ConexionBD:
    def __init__(self, config: ConfigBD = None):
        self.config = config or ConfigBD.desde_entorno()

    def descripcion(self) -> str:
        c = self.config
        return f"MySQL · {c.base_datos}@{c.host}:{c.puerto}"

    def obtener(self, usar_base: bool = True, multiples_sentencias: bool = False):
        """Abre y devuelve una conexión nueva. Quien la pide debe cerrarla con cerrar()."""
        try:
            import pymysql
            from pymysql.constants import CLIENT
        except ModuleNotFoundError:
            raise ErrorPersistencia(
                "Falta la librería PyMySQL. Instálala con:\n\n    python -m pip install pymysql"
            ) from None

        c = self.config
        # FOUND_ROWS: un UPDATE informa las filas encontradas aunque los valores no cambien.
        opciones = CLIENT.FOUND_ROWS | (CLIENT.MULTI_STATEMENTS if multiples_sentencias else 0)
        try:
            return pymysql.connect(
                host=c.host, port=c.puerto, user=c.usuario, password=c.password,
                database=c.base_datos if usar_base else None, charset="utf8mb4",
                autocommit=False, cursorclass=pymysql.cursors.DictCursor,
                client_flag=opciones, connect_timeout=5,
            )
        except pymysql.err.OperationalError as e:
            raise ErrorPersistencia(self._mensaje_error(e)) from e

    @staticmethod
    def cerrar(conexion):
        """Cierra la conexión sin fallar si ya estaba cerrada."""
        if conexion is None:
            return
        try:
            conexion.close()
        except Exception:
            pass

    @contextmanager
    def abrir(self, **opciones):
        """Uso:  with conexion_bd.abrir() as con: ...   La conexión se cierra siempre al salir."""
        conexion = self.obtener(**opciones)
        try:
            yield conexion
        finally:
            self.cerrar(conexion)

    def _mensaje_error(self, e) -> str:
        c = self.config
        codigo = e.args[0] if e.args else None
        if codigo == ERROR_BD_NO_EXISTE:
            return (f"La base de datos '{c.base_datos}' no existe.\n\n"
                    "Impórtala en phpMyAdmin con el archivo database/smartparking.sql.")
        if codigo == ERROR_ACCESO_DENEGADO:
            return (f"MySQL rechazó el usuario '{c.usuario}'.\n\n"
                    "Revisa el usuario y la contraseña (variables SMARTPARKING_DB_USER / SMARTPARKING_DB_PASSWORD).")
        if codigo == ERROR_SIN_SERVIDOR:
            return (f"No se pudo conectar a MySQL en {c.host}:{c.puerto}.\n\n"
                    "Abre el panel de XAMPP y presiona 'Start' en MySQL.")
        return f"Error al conectar con MySQL: {e}"
