"""Persistencia en MySQL/MariaDB (XAMPP) usando PyMySQL.

Tiene la misma interfaz que RepositorioJSON (el contrato Repositorio), así que
el controlador no necesita saber dónde se guardan los datos. Las conexiones
las entrega ConexionBD: cada operación abre una y la cierra al terminar.
Todas las sentencias usan parámetros (%s), nunca valores concatenados.
"""
from datetime import datetime

from ..modelo.cliente import Cliente, TipoCliente
from ..modelo.errores import ErrorPersistencia
from ..modelo.pedido import RegistroEstacionamiento, EstadoEstacionamiento
from ..modelo.producto import Vehiculo, TipoVehiculo
from ..modelo.repartidor import EspacioAuto, EspacioMoto, EspacioElectrico, Estado
from .conexion import ConexionBD
from .repositorio import Repositorio

FORMATO_FECHA = "%Y-%m-%d %H:%M"
SIN_SALIDA = "Pendiente"


def _texto_a_fecha(texto):
    if not texto or texto == SIN_SALIDA:
        return None
    for formato in (FORMATO_FECHA, "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            pass
    raise ErrorPersistencia(f"Fecha con formato inválido: {texto!r} (se esperaba AAAA-MM-DD HH:MM)")


def _fecha_a_texto(fecha):
    return fecha.strftime(FORMATO_FECHA) if fecha else SIN_SALIDA


class RepositorioMySQL(Repositorio):
    def __init__(self, conexion_bd: ConexionBD = None):
        self.bd = conexion_bd or ConexionBD()
        # Se prueba la conexión al crear el repositorio, para avisar de inmediato si MySQL está apagado.
        with self.bd.abrir():
            pass

    def descripcion(self) -> str:
        return self.bd.descripcion()

    # ------------------------------------------------------------ utilidades
    def _consultar(self, sql: str, parametros=None) -> list:
        try:
            with self.bd.abrir() as con, con.cursor() as cur:
                cur.execute(sql, parametros)
                return list(cur.fetchall())
        except ErrorPersistencia:
            raise
        except Exception as e:
            raise ErrorPersistencia(f"No se pudo leer de la base de datos: {e}") from e

    def _guardar_varios(self, sql: str, filas: list):
        """Ejecuta el mismo INSERT/UPDATE para varias filas en una sola transacción."""
        if not filas:
            return
        with self.bd.abrir() as con:
            try:
                with con.cursor() as cur:
                    cur.executemany(sql, filas)
                con.commit()
            except Exception as e:
                con.rollback()
                raise ErrorPersistencia(f"No se pudo guardar en la base de datos: {e}") from e

    def _modificar_uno(self, sql: str, parametros: tuple, accion: str, que: str) -> int:
        """Ejecuta un UPDATE o DELETE que debe afectar exactamente una fila; si no, deshace el cambio."""
        import pymysql
        with self.bd.abrir() as con:
            try:
                with con.cursor() as cur:
                    filas = cur.execute(sql, parametros)
                if filas != 1:
                    con.rollback()
                    raise ErrorPersistencia(f"No se pudo {accion} {que}: se esperaba 1 fila afectada y hubo {filas}.")
                con.commit()
                return filas
            except ErrorPersistencia:
                raise
            except pymysql.err.IntegrityError as e:
                con.rollback()
                raise ErrorPersistencia(f"No se pudo {accion} {que}: otros datos dependen de él ({e.args[-1]}).") from e
            except Exception as e:
                con.rollback()
                raise ErrorPersistencia(f"No se pudo {accion} {que}: {e}") from e

    # ------------------------------------------------------------ clientes
    def cargar_clientes(self):
        filas = self._consultar("SELECT rut, nombre, email, telefono, tipo FROM clientes ORDER BY nombre")
        return {f["rut"]: Cliente(f["nombre"], f["rut"], f["email"], f["telefono"], TipoCliente(f["tipo"]))
                for f in filas}

    def guardar_clientes(self, clientes):
        self._guardar_varios(
            "INSERT INTO clientes (rut, nombre, email, telefono, tipo) VALUES (%s, %s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE nombre = VALUES(nombre), email = VALUES(email), "
            "telefono = VALUES(telefono), tipo = VALUES(tipo)",
            [(c.rut, c.nombre, c.email, c.telefono, c.tipo_cliente.value) for c in clientes.values()],
        )

    def actualizar_cliente(self, cliente):
        return self._modificar_uno(
            "UPDATE clientes SET nombre = %s, email = %s, telefono = %s, tipo = %s WHERE rut = %s",
            (cliente.nombre, cliente.email, cliente.telefono, cliente.tipo_cliente.value, cliente.rut),
            "actualizar", f"el cliente {cliente.rut}",
        )

    def eliminar_cliente(self, rut):
        return self._modificar_uno("DELETE FROM clientes WHERE rut = %s", (rut,), "eliminar", f"el cliente {rut}")

    # ------------------------------------------------------------ vehículos
    def cargar_vehiculos(self, clientes):
        filas = self._consultar("SELECT patente, tipo, rut_cliente FROM vehiculos ORDER BY patente")
        vehiculos = {}
        for f in filas:
            c = clientes.get(f["rut_cliente"])
            if c:
                v = Vehiculo(f["patente"], TipoVehiculo(f["tipo"]), c)
                vehiculos[v.patente] = v
        return vehiculos

    def guardar_vehiculos(self, vehiculos):
        self._guardar_varios(
            "INSERT INTO vehiculos (patente, tipo, rut_cliente) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE tipo = VALUES(tipo), rut_cliente = VALUES(rut_cliente)",
            [(v.patente, v.tipo_vehiculo.value, v.cliente.rut) for v in vehiculos.values()],
        )

    def actualizar_vehiculo(self, vehiculo):
        return self._modificar_uno(
            "UPDATE vehiculos SET tipo = %s, rut_cliente = %s WHERE patente = %s",
            (vehiculo.tipo_vehiculo.value, vehiculo.cliente.rut, vehiculo.patente),
            "actualizar", f"el vehículo {vehiculo.patente}",
        )

    def eliminar_vehiculo(self, patente):
        return self._modificar_uno("DELETE FROM vehiculos WHERE patente = %s", (patente,),
                                   "eliminar", f"el vehículo {patente}")

    # ------------------------------------------------------------ espacios
    def cargar_espacios(self):
        filas = self._consultar("SELECT numero, tipo, ubicacion, potencia, estado FROM espacios ORDER BY numero")
        espacios = {}
        for f in filas:
            if f["tipo"] == "Auto":
                e = EspacioAuto(f["numero"], f["ubicacion"])
            elif f["tipo"] == "Moto":
                e = EspacioMoto(f["numero"], f["ubicacion"])
            else:
                potencia = float(f["potencia"]) if f["potencia"] is not None else 50.0
                e = EspacioElectrico(f["numero"], f["ubicacion"], potencia)
            e.estado = Estado(f["estado"])
            espacios[e.numero] = e
        return espacios

    def guardar_espacios(self, espacios):
        filas = []
        for e in espacios.values():
            d = e.to_dict()
            filas.append((e.numero, d["tipo"], e.ubicacion, d.get("potencia"), e.estado.value))
        self._guardar_varios(
            "INSERT INTO espacios (numero, tipo, ubicacion, potencia, estado) VALUES (%s, %s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE tipo = VALUES(tipo), ubicacion = VALUES(ubicacion), "
            "potencia = VALUES(potencia), estado = VALUES(estado)",
            filas,
        )

    # ------------------------------------------------------------ registros
    def cargar_registros(self, clientes, vehiculos, espacios):
        filas = self._consultar(
            "SELECT id_registro, rut_cliente, patente_vehiculo, numero_espacio, "
            "fecha_entrada, fecha_salida, estado, total FROM registros ORDER BY id_registro"
        )
        registros = []
        for f in filas:
            c = clientes.get(f["rut_cliente"])
            v = vehiculos.get(f["patente_vehiculo"])
            e = espacios.get(f["numero_espacio"])
            if c and v and e:
                r = RegistroEstacionamiento(f["id_registro"], c, v, e, _fecha_a_texto(f["fecha_entrada"]))
                r.fecha_hora_salida = _fecha_a_texto(f["fecha_salida"])
                r.estado_estacionamiento = EstadoEstacionamiento(f["estado"])
                r.valor_total = float(f["total"])
                registros.append(r)
        return registros

    def guardar_registros(self, registros):
        self._guardar_varios(
            "INSERT INTO registros (id_registro, rut_cliente, patente_vehiculo, numero_espacio, "
            "fecha_entrada, fecha_salida, estado, total) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE fecha_salida = VALUES(fecha_salida), estado = VALUES(estado), "
            "total = VALUES(total)",
            [(r.id_registro, r.cliente.rut, r.vehiculo.patente, r.espacio.numero,
              _texto_a_fecha(r.fecha_hora_entrada), _texto_a_fecha(r.fecha_hora_salida),
              r.estado_estacionamiento.value, r.valor_total) for r in registros],
        )
