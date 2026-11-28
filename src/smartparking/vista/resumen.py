import tkinter as tk
from tkinter import ttk

from ..modelo.formato import formatear_moneda
from .estilos import COLORES, COLORES_ESTADO, FUENTE

COLUMNAS_MAPA = 10
TEXTO_ESTADO = {"DISPONIBLE": "Disponible", "OCUPADO": "Ocupado", "MANTENIMIENTO": "Mantención"}


class VistaResumen(ttk.Frame):
    """Panel con indicadores y el mapa de espacios (con scroll) agrupado por ubicación."""

    def __init__(self, parent, controlador):
        super().__init__(parent)
        self.controlador = controlador
        self._celdas = {}      # numero -> (frame, etiqueta_numero, etiqueta_estado)
        self._grupos = {}      # ubicacion -> (etiqueta_titulo, [numeros])
        self._firma = None     # para reconstruir el mapa solo si cambian los espacios

        self.fila_indicadores = ttk.Frame(self)
        self.fila_indicadores.pack(fill="x", padx=16, pady=(16, 0))
        self.indicadores = {}
        definicion = [
            ("disponibles", "Espacios disponibles", COLORES_ESTADO["DISPONIBLE"][1]),
            ("ocupados", "Espacios ocupados", COLORES_ESTADO["OCUPADO"][1]),
            ("mantenimiento", "En mantenimiento", COLORES_ESTADO["MANTENIMIENTO"][1]),
            ("clientes", "Clientes", COLORES["primario"]),
            ("vehiculos", "Vehículos", COLORES["primario"]),
            ("recaudado", "Total recaudado", COLORES["exito"]),
        ]
        for i, (clave, titulo, color) in enumerate(definicion):
            self.fila_indicadores.columnconfigure(i, weight=1, uniform="ind")
            self.indicadores[clave] = self._crear_indicador(self.fila_indicadores, i, titulo, color)

        marco = tk.Frame(self, bg=COLORES["tarjeta"], highlightthickness=1,
                         highlightbackground=COLORES["borde"], highlightcolor=COLORES["borde"])
        marco.pack(fill="both", expand=True, padx=16, pady=16)
        cabecera = tk.Frame(marco, bg=COLORES["tarjeta"])
        cabecera.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(cabecera, text="Mapa de espacios", bg=COLORES["tarjeta"], fg=COLORES["texto"],
                 font=(FUENTE, 12, "bold")).pack(side="left")
        leyenda = tk.Frame(cabecera, bg=COLORES["tarjeta"])
        leyenda.pack(side="right")
        for estado, (fondo, texto) in COLORES_ESTADO.items():
            tk.Label(leyenda, text=f"  {estado.capitalize()}  ", bg=fondo, fg=texto,
                     font=(FUENTE, 9, "bold")).pack(side="left", padx=4)

        # Mapa con scroll: un Canvas que contiene un Frame con las celdas
        contenedor = tk.Frame(marco, bg=COLORES["tarjeta"])
        contenedor.pack(fill="both", expand=True, padx=(12, 4), pady=(4, 12))
        self.canvas = tk.Canvas(contenedor, bg=COLORES["tarjeta"], highlightthickness=0, yscrollincrement=20)
        barra = ttk.Scrollbar(contenedor, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.mapa = tk.Frame(self.canvas, bg=COLORES["tarjeta"])
        self._ventana = self.canvas.create_window((0, 0), window=self.mapa, anchor="nw")
        for c in range(COLUMNAS_MAPA):
            self.mapa.columnconfigure(c, weight=1, uniform="mapa")
        self.mapa.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._ventana, width=e.width))
        # La rueda del mouse mueve el mapa cuando el puntero está sobre él (o sobre una celda)
        self.bind_all("<MouseWheel>", self._rueda, add="+")
        self.actualizar()

    def _rueda(self, evento):
        bajo_puntero = self.winfo_containing(evento.x_root, evento.y_root)
        if bajo_puntero is not None and str(bajo_puntero).startswith(str(self.canvas)):
            self.canvas.yview_scroll(int(-evento.delta / 120) * 3, "units")

    def _crear_indicador(self, parent, columna, titulo, color):
        caja = tk.Frame(parent, bg=COLORES["tarjeta"], highlightthickness=1,
                        highlightbackground=COLORES["borde"], highlightcolor=COLORES["borde"])
        caja.grid(row=0, column=columna, sticky="nsew", padx=(0 if columna == 0 else 6, 0))
        tk.Frame(caja, bg=color, width=4).pack(side="left", fill="y")
        cuerpo = tk.Frame(caja, bg=COLORES["tarjeta"])
        cuerpo.pack(side="left", fill="both", expand=True, padx=12, pady=10)
        tk.Label(cuerpo, text=titulo, bg=COLORES["tarjeta"], fg=COLORES["texto_suave"],
                 font=(FUENTE, 9)).pack(anchor="w")
        valor = tk.Label(cuerpo, text="-", bg=COLORES["tarjeta"], fg=COLORES["texto"], font=(FUENTE, 20, "bold"))
        valor.pack(anchor="w")
        return valor

    def _construir_mapa(self, espacios):
        for hijo in self.mapa.winfo_children():
            hijo.destroy()
        self._celdas.clear()
        self._grupos.clear()
        por_ubicacion = {}
        for e in espacios:
            por_ubicacion.setdefault(e["ubicacion"], []).append(e)

        fila = 0
        for ubicacion in sorted(por_ubicacion):
            grupo = por_ubicacion[ubicacion]
            titulo = tk.Label(self.mapa, bg=COLORES["tarjeta"], fg=COLORES["texto"],
                              font=(FUENTE, 10, "bold"), anchor="w")
            titulo.grid(row=fila, column=0, columnspan=COLUMNAS_MAPA, sticky="w", padx=3,
                        pady=(14 if fila else 0, 4))
            self._grupos[ubicacion] = (titulo, [e["numero"] for e in grupo])
            fila += 1
            for i, e in enumerate(grupo):
                celda = tk.Frame(self.mapa, padx=8, pady=5)
                celda.grid(row=fila + i // COLUMNAS_MAPA, column=i % COLUMNAS_MAPA, sticky="nsew", padx=3, pady=3)
                numero = tk.Label(celda, text=e["numero"], font=(FUENTE, 11, "bold"), anchor="w")
                numero.pack(fill="x")
                estado = tk.Label(celda, font=(FUENTE, 8), anchor="w", justify="left")
                estado.pack(fill="x")
                self._celdas[e["numero"]] = (celda, numero, estado)
            fila += (len(grupo) + COLUMNAS_MAPA - 1) // COLUMNAS_MAPA

    def actualizar(self):
        r = self.controlador.get_resumen()
        for clave, etiqueta in self.indicadores.items():
            etiqueta.config(text=formatear_moneda(r[clave]) if clave == "recaudado" else str(r[clave]))

        espacios = self.controlador.get_espacios_lista()
        firma = tuple((e["numero"], e["ubicacion"]) for e in espacios)
        if firma != self._firma:
            self._construir_mapa(espacios)
            self._firma = firma

        ocupacion = self.controlador.get_ocupacion()
        estados = {}
        for e in espacios:
            estados[e["numero"]] = e["estado"]
            fondo, texto = COLORES_ESTADO.get(e["estado"], ("#E5E7EB", "#374151"))
            celda, numero, estado = self._celdas[e["numero"]]
            detalle = TEXTO_ESTADO.get(e["estado"], e["estado"])
            if e["numero"] in ocupacion:
                detalle += f"\n{ocupacion[e['numero']]}"
            celda.config(bg=fondo)
            numero.config(bg=fondo, fg=texto)
            estado.config(bg=fondo, fg=texto, text=detalle)

        for ubicacion, (titulo, numeros) in self._grupos.items():
            libres = sum(1 for n in numeros if estados.get(n) == "DISPONIBLE")
            titulo.config(text=f"{ubicacion}   ·   {libres} de {len(numeros)} disponibles")
