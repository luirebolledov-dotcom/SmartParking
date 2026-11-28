import tkinter as tk
from tkinter import ttk
from .clientes import VistaClientes
from .estilos import COLORES, FUENTE, aplicar_estilos
from .productos import VistaVehiculos
from .pedidos import VistaOperaciones
from .resumen import VistaResumen
from .seguimiento import VistaMantenimiento


class AplicacionEscritorio:
    def __init__(self, root, controlador):
        self.root = root
        self.root.title("SmartParking — Gestión de Estacionamientos")
        self.root.geometry("1120x720")
        self.root.minsize(960, 620)
        aplicar_estilos(root)
        self.controlador = controlador

        self._crear_cabecera()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(expand=True, fill='both', padx=16, pady=(12, 16))

        self.tab_resumen = VistaResumen(self.notebook, self.controlador)
        self.tab_clientes = VistaClientes(self.notebook, self.controlador)
        self.tab_vehiculos = VistaVehiculos(self.notebook, self.controlador)
        self.tab_operaciones = VistaOperaciones(self.notebook, self.controlador)
        self.tab_mantenimiento = VistaMantenimiento(self.notebook, self.controlador)

        self.notebook.add(self.tab_resumen, text="Resumen")
        self.notebook.add(self.tab_clientes, text="Clientes")
        self.notebook.add(self.tab_vehiculos, text="Vehículos")
        self.notebook.add(self.tab_operaciones, text="Ingresos / Salidas")
        self.notebook.add(self.tab_mantenimiento, text="Mantenimiento")
        # Cada pestaña se refresca al abrirla, así los datos siempre están al día.
        self.notebook.bind("<<NotebookTabChanged>>", self._al_cambiar_pestana)

    def _crear_cabecera(self):
        c = COLORES
        cabecera = tk.Frame(self.root, bg=c["header"], height=64)
        cabecera.pack(fill="x")
        cabecera.pack_propagate(False)
        tk.Label(cabecera, text="P", bg=c["primario"], fg="white", font=(FUENTE, 16, "bold"),
                 width=2).pack(side="left", padx=(20, 12), pady=14)
        titulos = tk.Frame(cabecera, bg=c["header"])
        titulos.pack(side="left")
        tk.Label(titulos, text="SmartParking", bg=c["header"], fg="white",
                 font=(FUENTE, 15, "bold")).pack(anchor="w")
        tk.Label(titulos, text="Gestión de estacionamientos", bg=c["header"], fg="#94A3B8",
                 font=(FUENTE, 9)).pack(anchor="w")
        tk.Label(cabecera, text=f"●  Conectado a {self.controlador.descripcion_persistencia()}",
                 bg=c["header"], fg="#4ADE80", font=(FUENTE, 9, "bold")).pack(side="right", padx=20)

    def _al_cambiar_pestana(self, _evento):
        pestana = self.root.nametowidget(self.notebook.select())
        if hasattr(pestana, "actualizar"):
            pestana.actualizar()
