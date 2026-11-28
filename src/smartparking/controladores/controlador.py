import math
from datetime import datetime

from ..modelo.cliente import Cliente, TipoCliente
from ..modelo.errores import ErrorPersistencia, ErrorValidacion
from ..modelo.producto import Vehiculo, TipoVehiculo
from ..modelo.repartidor import EspacioAuto, EspacioMoto, EspacioElectrico, Estado
from ..modelo.pedido import RegistroEstacionamiento, EstadoEstacionamiento
from ..modelo.validacion import validar_texto_no_vacio

FORMATO_FECHA = "%Y-%m-%d %H:%M"


class ControladorPrincipal:
    def __init__(self, repo):
        # El repositorio llega desde afuera (__main__.py crea un RepositorioMySQL).
        # El controlador solo conoce el contrato Repositorio, no la base de datos.
        self.repo = repo
        self._cargar_todo()

    def _cargar_todo(self):
        self.clientes = self.repo.cargar_clientes()
        self.vehiculos = self.repo.cargar_vehiculos(self.clientes)
        self.espacios = self.repo.cargar_espacios()
        self.registros = self.repo.cargar_registros(self.clientes, self.vehiculos, self.espacios)
        self.contador_registros = (max((r.id_registro for r in self.registros), default=0) + 1)

    def _persistir(self, *guardados):
        """Ejecuta los guardados; si la BD falla, recarga el estado desde ella y devuelve el error."""
        try:
            for guardar in guardados:
                guardar()
            return None
        except ErrorPersistencia as e:
            try:
                self._cargar_todo()
            except ErrorPersistencia:
                pass
            return str(e)

    def descripcion_persistencia(self):
        return self.repo.descripcion()

    @staticmethod
    def ahora():
        return datetime.now().strftime(FORMATO_FECHA)

    @staticmethod
    def calcular_dias(fecha_entrada: str, fecha_salida: str) -> int:
        """Días a cobrar: cada 24 horas o fracción cuenta como un día (mínimo 1)."""
        try:
            entrada = datetime.strptime(fecha_entrada, FORMATO_FECHA)
            salida = datetime.strptime(fecha_salida, FORMATO_FECHA)
        except ValueError:
            return 1
        segundos = (salida - entrada).total_seconds()
        return max(1, math.ceil(segundos / 86400))

    # ------------------------------------------------------------ clientes
    def registrar_cliente(self, nombre, rut, email, telefono, tipo_str):
        try:
            validar_texto_no_vacio(rut, "RUT")
            validar_texto_no_vacio(nombre, "Nombre")
        except ErrorValidacion as e:
            return False, str(e)
        if email and "@" not in email: return False, "El email no es válido."
        if rut in self.clientes: return False, "El cliente ya existe."
        tipo = TipoCliente.PREMIUM if tipo_str == "PREMIUM" else TipoCliente.NORMAL
        c = Cliente(nombre, rut, email, telefono, tipo)
        self.clientes[rut] = c
        error = self._persistir(lambda: self.repo.guardar_clientes(self.clientes))
        if error: return False, error
        return True, "Cliente registrado con éxito."

    def editar_cliente(self, rut, nombre, email, telefono, tipo_str):
        c = self.clientes.get(rut)
        if not c: return False, "Cliente no encontrado."
        try:
            validar_texto_no_vacio(nombre, "Nombre")
        except ErrorValidacion as e:
            return False, str(e)
        if email and "@" not in email: return False, "El email no es válido."
        c.nombre, c.email, c.telefono = nombre, email, telefono
        c.tipo_cliente = TipoCliente.PREMIUM if tipo_str == "PREMIUM" else TipoCliente.NORMAL
        error = self._persistir(lambda: self.repo.actualizar_cliente(c))
        if error: return False, error
        return True, "Cliente actualizado."

    def eliminar_cliente(self, rut):
        if rut not in self.clientes: return False, "Cliente no encontrado."
        if any(v.cliente.rut == rut for v in self.vehiculos.values()):
            return False, "No se puede eliminar: el cliente tiene vehículos registrados. Elimina primero sus vehículos."
        if any(r.cliente.rut == rut for r in self.registros):
            return False, "No se puede eliminar: el cliente tiene registros de estacionamiento en el historial."
        error = self._persistir(lambda: self.repo.eliminar_cliente(rut))
        if error: return False, error
        del self.clientes[rut]
        return True, "Cliente eliminado."

    # ------------------------------------------------------------ vehículos
    @staticmethod
    def _tipo_vehiculo(tipo_str):
        if tipo_str == "MOTOCICLETA": return TipoVehiculo.MOTOCICLETA
        if tipo_str == "ELECTRICO": return TipoVehiculo.ELECTRICO
        return TipoVehiculo.AUTOMOVIL

    def _esta_dentro(self, patente):
        return any(r.vehiculo.patente == patente and r.estado_estacionamiento == EstadoEstacionamiento.ACTIVO
                   for r in self.registros)

    def registrar_vehiculo(self, rut, patente, tipo_str):
        try:
            validar_texto_no_vacio(patente, "Patente")
        except ErrorValidacion as e:
            return False, str(e)
        patente = patente.upper()
        if patente in self.vehiculos: return False, "El vehículo ya existe."
        c = self.clientes.get(rut)
        if not c: return False, "Cliente no encontrado."
        v = Vehiculo(patente, self._tipo_vehiculo(tipo_str), c)
        self.vehiculos[patente] = v
        error = self._persistir(lambda: self.repo.guardar_vehiculos(self.vehiculos))
        if error: return False, error
        return True, "Vehículo registrado."

    def editar_vehiculo(self, patente, rut, tipo_str):
        patente = (patente or "").upper()
        v = self.vehiculos.get(patente)
        if not v: return False, "Vehículo no encontrado."
        c = self.clientes.get(rut)
        if not c: return False, "Cliente no encontrado."
        if self._esta_dentro(patente):
            return False, "No se puede editar: el vehículo está dentro del estacionamiento. Registra su salida primero."
        v.cliente, v.tipo_vehiculo = c, self._tipo_vehiculo(tipo_str)
        error = self._persistir(lambda: self.repo.actualizar_vehiculo(v))
        if error: return False, error
        return True, "Vehículo actualizado."

    def eliminar_vehiculo(self, patente):
        patente = (patente or "").upper()
        if patente not in self.vehiculos: return False, "Vehículo no encontrado."
        if any(r.vehiculo.patente == patente for r in self.registros):
            return False, "No se puede eliminar: el vehículo tiene registros de estacionamiento en el historial."
        error = self._persistir(lambda: self.repo.eliminar_vehiculo(patente))
        if error: return False, error
        del self.vehiculos[patente]
        return True, "Vehículo eliminado."

    # ------------------------------------------------------------ consultas
    def get_cliente(self, rut):
        c = self.clientes.get(rut)
        return c.to_dict() if c else None

    def get_vehiculo(self, patente):
        v = self.vehiculos.get((patente or "").upper())
        return dict(v.to_dict(), cliente=v.cliente.nombre) if v else None

    def get_clientes_lista(self): return [c.to_dict() for c in self.clientes.values()]
    def get_espacios_lista(self): return [e.to_dict() for e in self.espacios.values()]

    def get_vehiculos_lista(self):
        return [dict(v.to_dict(), cliente=v.cliente.nombre) for v in self.vehiculos.values()]

    def get_registros_lista(self):
        return [dict(r.to_dict(), cliente=r.cliente.nombre) for r in self.registros]

    def get_resumen(self):
        estados = [e.estado for e in self.espacios.values()]
        return {
            "disponibles": estados.count(Estado.DISPONIBLE),
            "ocupados": estados.count(Estado.OCUPADO),
            "mantenimiento": estados.count(Estado.MANTENIMIENTO),
            "clientes": len(self.clientes),
            "vehiculos": len(self.vehiculos),
            "activos": sum(1 for r in self.registros if r.estado_estacionamiento == EstadoEstacionamiento.ACTIVO),
            "recaudado": sum(r.valor_total for r in self.registros if r.estado_estacionamiento == EstadoEstacionamiento.FINALIZADO),
        }

    def get_ocupacion(self):
        """{numero_espacio: patente} de los vehículos que están dentro ahora."""
        return {r.espacio.numero: r.vehiculo.patente for r in self.registros
                if r.estado_estacionamiento == EstadoEstacionamiento.ACTIVO}

    def estimar_cobro(self, id_registro, fecha=None):
        """(días, total) que se cobrarían si el vehículo saliera ahora. None si no aplica."""
        reg = next((r for r in self.registros if r.id_registro == id_registro), None)
        if not reg or reg.estado_estacionamiento != EstadoEstacionamiento.ACTIVO: return None
        dias = self.calcular_dias(reg.fecha_hora_entrada, fecha or self.ahora())
        return dias, reg.calcular_total(dias)

    # ------------------------------------------------------------ operaciones
    def registrar_ingreso(self, patente, fecha=None):
        fecha = fecha or self.ahora()
        patente = patente.upper()
        v = self.vehiculos.get(patente)
        if not v: return False, "Vehículo no registrado."
        for r in self.registros:
            if r.vehiculo.patente == patente and r.estado_estacionamiento == EstadoEstacionamiento.ACTIVO:
                return False, "Vehículo ya está dentro del estacionamiento."
        espacio_libre = None
        for e in self.espacios.values():
            if e.estado == Estado.DISPONIBLE:
                if v.tipo_vehiculo == TipoVehiculo.AUTOMOVIL and isinstance(e, EspacioAuto): espacio_libre = e; break
                elif v.tipo_vehiculo == TipoVehiculo.MOTOCICLETA and isinstance(e, EspacioMoto): espacio_libre = e; break
                elif v.tipo_vehiculo == TipoVehiculo.ELECTRICO and isinstance(e, EspacioElectrico): espacio_libre = e; break
        if not espacio_libre: return False, "No hay espacios disponibles para este tipo de vehículo."
        espacio_libre.cambiar_estado(Estado.OCUPADO)
        nuevo_registro = RegistroEstacionamiento(self.contador_registros, v.cliente, v, espacio_libre, fecha)
        self.contador_registros += 1
        self.registros.append(nuevo_registro)
        error = self._persistir(lambda: self.repo.guardar_espacios(self.espacios),
                                lambda: self.repo.guardar_registros(self.registros))
        if error: return False, error
        return True, f"Ingreso exitoso. Espacio {espacio_libre.numero} asignado."

    def registrar_salida(self, id_registro, dias=None, fecha=None, metodo_pago=None):
        reg = next((r for r in self.registros if r.id_registro == id_registro), None)
        if not reg: return False, "Registro no encontrado."
        if reg.estado_estacionamiento == EstadoEstacionamiento.FINALIZADO: return False, "El registro ya está finalizado."
        if metodo_pago is None: return False, "Selecciona un método de pago."
        fecha = fecha or self.ahora()
        if dias is None: dias = self.calcular_dias(reg.fecha_hora_entrada, fecha)
        exito = reg.finalizar_estacionamiento(dias, fecha, metodo_pago)
        if exito:
            error = self._persistir(lambda: self.repo.guardar_espacios(self.espacios),
                                    lambda: self.repo.guardar_registros(self.registros))
            if error: return False, error
            return True, f"Salida exitosa ({dias} día{'s' if dias != 1 else ''}). Total a pagar: ${reg.valor_total:,.0f}".replace(",", ".")
        return False, "Error al procesar pago."

    def gestionar_mantenimiento(self, numero_espacio, enviar, motivo=""):
        e = self.espacios.get(numero_espacio)
        if not e: return False, "Espacio no existe."
        if enviar:
            if e.estado == Estado.OCUPADO: return False, "No se puede enviar a mantenimiento un espacio OCUPADO."
            if e.estado == Estado.MANTENIMIENTO: return False, "El espacio ya está en mantenimiento."
            e.cambiar_estado(Estado.MANTENIMIENTO)
        else:
            if e.estado != Estado.MANTENIMIENTO: return False, "El espacio no está en mantenimiento."
            e.cambiar_estado(Estado.DISPONIBLE)
        error = self._persistir(lambda: self.repo.guardar_espacios(self.espacios))
        if error: return False, error
        return True, "Estado de mantenimiento actualizado."
