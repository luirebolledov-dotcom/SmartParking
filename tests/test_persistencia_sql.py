import json
import os
import tempfile
import unittest
from datetime import datetime

from src.smartparking.controladores.controlador import ControladorPrincipal
from src.smartparking.modelo.cliente import Cliente, TipoCliente
from src.smartparking.modelo.errores import ErrorPersistencia
from src.smartparking.modelo.pago import PagoTarjetaCredito
from src.smartparking.modelo.producto import Vehiculo, TipoVehiculo
from src.smartparking.modelo.repartidor import EspacioAuto, EspacioMoto, Estado
from src.smartparking.persistencia import repositorio_mysql
from src.smartparking.persistencia.config_bd import ConfigBD
from src.smartparking.persistencia.conexion import ConexionBD
from src.smartparking.persistencia.json_a_sql import generar_sql, sql_literal
from src.smartparking.persistencia.repositorio import Repositorio


class RepositorioMemoria(Repositorio):
    """Repositorio falso para probar el controlador sin MySQL."""

    def __init__(self, fallar_al_guardar=False):
        self.fallar_al_guardar = fallar_al_guardar
        juan = Cliente("Juan", "11111111-1", "j@g.com", "123", TipoCliente.NORMAL)
        maria = Cliente("María", "22222222-2", "m@g.com", "456", TipoCliente.PREMIUM)
        self.clientes = {c.rut: c for c in (juan, maria)}
        self.vehiculos = {"AA1234": Vehiculo("AA1234", TipoVehiculo.AUTOMOVIL, juan),
                          "MM1111": Vehiculo("MM1111", TipoVehiculo.MOTOCICLETA, maria)}
        self.espacios = {"A-101": EspacioAuto("A-101", "Piso 1"), "M-201": EspacioMoto("M-201", "Piso 1")}
        self.registros = []
        self.guardados = []

    def descripcion(self): return "memoria"
    def cargar_clientes(self): return dict(self.clientes)
    def cargar_vehiculos(self, clientes): return dict(self.vehiculos)
    def cargar_espacios(self): return self.espacios
    def cargar_registros(self, clientes, vehiculos, espacios): return list(self.registros)

    def _guardar(self, nombre, datos):
        if self.fallar_al_guardar:
            raise ErrorPersistencia("BD caída")
        self.guardados.append(nombre)
        setattr(self, nombre, datos)

    def guardar_clientes(self, clientes): self._guardar("clientes", dict(clientes))
    def guardar_vehiculos(self, vehiculos): self._guardar("vehiculos", dict(vehiculos))
    def guardar_espacios(self, espacios): self._guardar("espacios", espacios)
    def guardar_registros(self, registros): self._guardar("registros", list(registros))

    def actualizar_cliente(self, cliente): self._guardar("clientes", dict(self.clientes, **{cliente.rut: cliente}))
    def actualizar_vehiculo(self, vehiculo):
        self._guardar("vehiculos", dict(self.vehiculos, **{vehiculo.patente: vehiculo}))

    def eliminar_cliente(self, rut):
        self._guardar("clientes", {k: v for k, v in self.clientes.items() if k != rut})

    def eliminar_vehiculo(self, patente):
        self._guardar("vehiculos", {k: v for k, v in self.vehiculos.items() if k != patente})


class TestControladorConRepositorio(unittest.TestCase):
    def setUp(self):
        self.repo = RepositorioMemoria()
        self.ctrl = ControladorPrincipal(repo=self.repo)

    def test_ingreso_y_salida_premium_con_descuento(self):
        ok, _ = self.ctrl.registrar_ingreso("mm1111", "2026-11-02 10:00")
        self.assertTrue(ok)
        self.assertEqual(self.ctrl.espacios["M-201"].estado, Estado.OCUPADO)
        self.assertEqual(self.ctrl.get_ocupacion(), {"M-201": "MM1111"})
        # 26 horas = 2 días; moto 5.000/día, premium 10% menos -> 9.000
        ok, msg = self.ctrl.registrar_salida(1, fecha="2026-11-03 12:00", metodo_pago=PagoTarjetaCredito("1"))
        self.assertTrue(ok, msg)
        self.assertEqual(self.ctrl.registros[0].valor_total, 9000.0)
        self.assertEqual(self.ctrl.espacios["M-201"].estado, Estado.DISPONIBLE)
        self.assertIn("registros", self.repo.guardados)

    def test_calcular_dias(self):
        self.assertEqual(ControladorPrincipal.calcular_dias("2026-11-02 10:00", "2026-11-02 10:05"), 1)
        self.assertEqual(ControladorPrincipal.calcular_dias("2026-11-02 10:00", "2026-11-03 10:00"), 1)
        self.assertEqual(ControladorPrincipal.calcular_dias("2026-11-02 10:00", "2026-11-03 10:01"), 2)

    def test_estimar_cobro(self):
        self.ctrl.registrar_ingreso("AA1234", "2026-11-02 10:00")
        self.assertEqual(self.ctrl.estimar_cobro(1, "2026-11-02 18:00"), (1, 8000.0))

    def test_no_ingresa_dos_veces(self):
        self.ctrl.registrar_ingreso("AA1234", "2026-11-02 10:00")
        ok, msg = self.ctrl.registrar_ingreso("AA1234", "2026-11-02 11:00")
        self.assertFalse(ok)

    def test_cliente_valida_campos(self):
        self.assertFalse(self.ctrl.registrar_cliente("", "33333333-3", "a@b.cl", "1", "NORMAL")[0])
        self.assertFalse(self.ctrl.registrar_cliente("Ana", "33333333-3", "sin-arroba", "1", "NORMAL")[0])
        ok, _ = self.ctrl.registrar_cliente("Ana", "33333333-3", "a@b.cl", "+569", "PREMIUM")
        self.assertTrue(ok)
        self.assertIn("33333333-3", self.repo.clientes)

    def test_si_falla_la_bd_no_queda_estado_fantasma(self):
        self.repo.fallar_al_guardar = True
        ok, msg = self.ctrl.registrar_cliente("Ana", "33333333-3", "a@b.cl", "1", "NORMAL")
        self.assertFalse(ok)
        self.assertIn("BD caída", msg)
        self.assertNotIn("33333333-3", self.ctrl.clientes)


class TestEditarYEliminar(unittest.TestCase):
    def setUp(self):
        self.repo = RepositorioMemoria()
        self.ctrl = ControladorPrincipal(repo=self.repo)
        self.ctrl.registrar_cliente("Ana", "33333333-3", "a@b.cl", "1", "NORMAL")

    def test_editar_cliente(self):
        ok, msg = self.ctrl.editar_cliente("33333333-3", "Ana Torres", "ana@b.cl", "+569", "PREMIUM")
        self.assertTrue(ok, msg)
        guardado = self.repo.clientes["33333333-3"]
        self.assertEqual((guardado.nombre, guardado.email, guardado.tipo_cliente),
                         ("Ana Torres", "ana@b.cl", TipoCliente.PREMIUM))

    def test_editar_cliente_valida(self):
        self.assertFalse(self.ctrl.editar_cliente("33333333-3", "", "a@b.cl", "1", "NORMAL")[0])
        self.assertFalse(self.ctrl.editar_cliente("33333333-3", "Ana", "sin-arroba", "1", "NORMAL")[0])
        self.assertFalse(self.ctrl.editar_cliente("no-existe", "Ana", "a@b.cl", "1", "NORMAL")[0])

    def test_eliminar_cliente(self):
        ok, msg = self.ctrl.eliminar_cliente("33333333-3")
        self.assertTrue(ok, msg)
        self.assertNotIn("33333333-3", self.ctrl.clientes)
        self.assertNotIn("33333333-3", self.repo.clientes)

    def test_no_elimina_cliente_con_vehiculos(self):
        ok, msg = self.ctrl.eliminar_cliente("11111111-1")
        self.assertFalse(ok)
        self.assertIn("vehículos", msg)
        self.assertIn("11111111-1", self.repo.clientes)

    def test_editar_vehiculo_cambia_dueno_y_tipo(self):
        ok, msg = self.ctrl.editar_vehiculo("aa1234", "33333333-3", "ELECTRICO")
        self.assertTrue(ok, msg)
        v = self.repo.vehiculos["AA1234"]
        self.assertEqual((v.cliente.rut, v.tipo_vehiculo), ("33333333-3", TipoVehiculo.ELECTRICO))

    def test_no_edita_vehiculo_que_esta_dentro(self):
        self.ctrl.registrar_ingreso("AA1234", "2026-11-02 10:00")
        self.assertFalse(self.ctrl.editar_vehiculo("AA1234", "33333333-3", "AUTOMOVIL")[0])

    def test_eliminar_vehiculo(self):
        ok, msg = self.ctrl.eliminar_vehiculo("mm1111")
        self.assertTrue(ok, msg)
        self.assertNotIn("MM1111", self.repo.vehiculos)

    def test_no_elimina_vehiculo_con_registros(self):
        self.ctrl.registrar_ingreso("AA1234", "2026-11-02 10:00")
        ok, msg = self.ctrl.eliminar_vehiculo("AA1234")
        self.assertFalse(ok)
        self.assertIn("registros", msg)

    def test_si_falla_la_bd_al_eliminar_no_se_borra(self):
        self.repo.fallar_al_guardar = True
        ok, msg = self.ctrl.eliminar_cliente("33333333-3")
        self.assertFalse(ok)
        self.assertIn("BD caída", msg)


class ConexionFalsa:
    def __init__(self): self.cerrada = False
    def close(self): self.cerrada = True


class TestConexionBD(unittest.TestCase):
    def test_abrir_cierra_la_conexion_aunque_haya_error(self):
        falsa = ConexionFalsa()
        bd = ConexionBD()
        bd.obtener = lambda **_: falsa
        with self.assertRaises(ValueError):
            with bd.abrir():
                raise ValueError("falla a mitad de la operación")
        self.assertTrue(falsa.cerrada)

    def test_datos_de_conexion_centralizados(self):
        bd = ConexionBD(ConfigBD(host="servidor", puerto=3307, base_datos="prueba"))
        self.assertEqual(bd.descripcion(), "MySQL · prueba@servidor:3307")


class TestJsonASql(unittest.TestCase):
    def test_literal_escapa_comillas_y_nulos(self):
        self.assertEqual(sql_literal("O'Higgins"), "'O''Higgins'")
        self.assertEqual(sql_literal("a\\b"), "'a\\\\b'")
        self.assertEqual(sql_literal(None), "NULL")
        self.assertEqual(sql_literal(datetime(2026, 11, 2, 10, 0)), "'2026-11-02 10:00:00'")

    def test_genera_sql_y_omite_huerfanos(self):
        with tempfile.TemporaryDirectory() as d:
            datos = {
                "clientes.json": [{"nombre": "José", "rut": "1-9", "email": "j@x.cl", "telefono": "1", "tipo": "NORMAL"}],
                "espacios.json": [{"tipo": "Auto", "numero": "A-1", "ubicacion": "P1", "estado": "DISPONIBLE"}],
                "vehiculos.json": [{"patente": "aa1111", "tipo": "AUTOMOVIL", "rut_cliente": "1-9"},
                                   {"patente": "ZZ9999", "tipo": "AUTOMOVIL", "rut_cliente": "no-existe"}],
                "registros.json": [{"id_registro": 1, "rut_cliente": "1-9", "patente_vehiculo": "AA1111",
                                    "numero_espacio": "A-1", "fecha_entrada": "2026-11-02 10:00",
                                    "fecha_salida": "Pendiente", "estado": "ACTIVO", "total": 0.0}],
            }
            for nombre, contenido in datos.items():
                with open(os.path.join(d, nombre), "w", encoding="utf-8") as f:
                    json.dump(contenido, f)
            sql, advertencias = generar_sql(d)
        self.assertIn("CREATE TABLE IF NOT EXISTS registros", sql)
        self.assertIn("'José'", sql)
        self.assertIn("('AA1111', 'AUTOMOVIL', '1-9')", sql)
        self.assertNotIn("ZZ9999", sql)
        self.assertIn("'2026-11-02 10:00:00', NULL, 'ACTIVO'", sql)
        self.assertEqual(len(advertencias), 1)


class TestDatosReales(unittest.TestCase):
    def test_espacios_del_proyecto(self):
        sql, advertencias = generar_sql()
        self.assertEqual(advertencias, [])
        bloque = sql.split("INSERT IGNORE INTO espacios")[1].split(";")[0]
        self.assertEqual(bloque.count("'DISPONIBLE')"), 204)
        self.assertEqual(bloque.count("\n  ("), 205)


class TestFechasRepositorioMySQL(unittest.TestCase):
    def test_conversion_fechas(self):
        self.assertIsNone(repositorio_mysql._texto_a_fecha("Pendiente"))
        self.assertEqual(repositorio_mysql._texto_a_fecha("2026-11-02 10:00"), datetime(2026, 11, 2, 10, 0))
        self.assertEqual(repositorio_mysql._fecha_a_texto(None), "Pendiente")
        self.assertEqual(repositorio_mysql._fecha_a_texto(datetime(2026, 11, 2, 18, 0)), "2026-11-02 18:00")
        with self.assertRaises(ErrorPersistencia):
            repositorio_mysql._texto_a_fecha("02/11/2026")


if __name__ == "__main__":
    unittest.main()
