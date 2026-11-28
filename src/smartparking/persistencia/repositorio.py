from abc import ABC, abstractmethod


class Repositorio(ABC):
    """Contrato común de persistencia.

    RepositorioJSON y RepositorioMySQL lo implementan, así el controlador
    puede trabajar con cualquiera de los dos sin cambiar su código.
    """

    @abstractmethod
    def cargar_clientes(self) -> dict: pass

    @abstractmethod
    def guardar_clientes(self, clientes: dict): pass

    @abstractmethod
    def actualizar_cliente(self, cliente): pass

    @abstractmethod
    def eliminar_cliente(self, rut: str): pass

    @abstractmethod
    def cargar_vehiculos(self, clientes: dict) -> dict: pass

    @abstractmethod
    def guardar_vehiculos(self, vehiculos: dict): pass

    @abstractmethod
    def actualizar_vehiculo(self, vehiculo): pass

    @abstractmethod
    def eliminar_vehiculo(self, patente: str): pass

    @abstractmethod
    def cargar_espacios(self) -> dict: pass

    @abstractmethod
    def guardar_espacios(self, espacios: dict): pass

    @abstractmethod
    def cargar_registros(self, clientes: dict, vehiculos: dict, espacios: dict) -> list: pass

    @abstractmethod
    def guardar_registros(self, registros: list): pass

    def descripcion(self) -> str:
        """Texto corto para mostrar en la interfaz dónde se guardan los datos."""
        return self.__class__.__name__
