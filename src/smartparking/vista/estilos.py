"""Tema visual y componentes reutilizables de la interfaz."""
import tkinter as tk
from tkinter import ttk

FUENTE = "Segoe UI"

COLORES = {
    "fondo": "#F1F5F9",
    "tarjeta": "#FFFFFF",
    "borde": "#E2E8F0",
    "texto": "#0F172A",
    "texto_suave": "#64748B",
    "primario": "#2563EB",
    "primario_hover": "#1D4ED8",
    "header": "#0F172A",
    "peligro": "#DC2626",
    "peligro_hover": "#B91C1C",
    "exito": "#16A34A",
    "fila_par": "#F8FAFC",
    "seleccion": "#DBEAFE",
}

# Colores por estado de espacio: (fondo suave, texto fuerte)
COLORES_ESTADO = {
    "DISPONIBLE": ("#DCFCE7", "#166534"),
    "OCUPADO": ("#FEE2E2", "#991B1B"),
    "MANTENIMIENTO": ("#FEF3C7", "#92400E"),
}


def aplicar_estilos(root):
    c = COLORES
    root.configure(bg=c["fondo"])
    root.option_add("*TCombobox*Listbox.font", (FUENTE, 10))
    root.option_add("*TCombobox*Listbox.selectBackground", c["primario"])

    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", font=(FUENTE, 10), background=c["fondo"], foreground=c["texto"])

    s.configure("TFrame", background=c["fondo"])
    s.configure("Tarjeta.TFrame", background=c["tarjeta"])
    s.configure("TLabel", background=c["fondo"], foreground=c["texto"])
    s.configure("Tarjeta.TLabel", background=c["tarjeta"])
    s.configure("Campo.TLabel", background=c["tarjeta"], foreground=c["texto_suave"], font=(FUENTE, 9))
    s.configure("TituloTarjeta.TLabel", background=c["tarjeta"], font=(FUENTE, 12, "bold"))
    s.configure("Ayuda.TLabel", background=c["tarjeta"], foreground=c["texto_suave"], font=(FUENTE, 9))
    s.configure("Destacado.TLabel", background=c["tarjeta"], foreground=c["primario"], font=(FUENTE, 11, "bold"))

    # Pestañas
    s.configure("TNotebook", background=c["fondo"], borderwidth=0, tabmargins=(0, 0, 0, 0))
    s.configure("TNotebook.Tab", padding=(18, 9), font=(FUENTE, 10), background=c["fondo"],
                foreground=c["texto_suave"], borderwidth=0)
    s.map("TNotebook.Tab",
          background=[("selected", c["tarjeta"])],
          foreground=[("selected", c["primario"])],
          font=[("selected", (FUENTE, 10, "bold"))])

    # Botones
    for nombre, base, hover in (("Primario", c["primario"], c["primario_hover"]),
                                ("Peligro", c["peligro"], c["peligro_hover"])):
        s.configure(f"{nombre}.TButton", background=base, foreground="white", borderwidth=0,
                    focusthickness=0, padding=(16, 8), font=(FUENTE, 10, "bold"))
        s.map(f"{nombre}.TButton", background=[("pressed", hover), ("active", hover), ("disabled", "#CBD5E1")],
              foreground=[("disabled", "#64748B")])
    s.configure("Secundario.TButton", background=c["tarjeta"], foreground=c["texto"], bordercolor=c["borde"],
                lightcolor=c["tarjeta"], darkcolor=c["tarjeta"], padding=(16, 8))
    s.map("Secundario.TButton", background=[("active", c["fondo"])])

    # Campos
    for widget in ("TEntry", "TCombobox"):
        s.configure(widget, padding=6, fieldbackground="white", bordercolor=c["borde"],
                    lightcolor=c["borde"], darkcolor=c["borde"], arrowcolor=c["texto_suave"])
        s.map(widget, bordercolor=[("focus", c["primario"])], lightcolor=[("focus", c["primario"])])
    s.map("TCombobox", fieldbackground=[("readonly", "white")], selectbackground=[("readonly", "white")],
          selectforeground=[("readonly", c["texto"])])
    # Un campo de solo lectura (ej. el RUT al editar) se ve gris: es la clave y no se modifica.
    s.map("TEntry", fieldbackground=[("readonly", c["fondo"])], foreground=[("readonly", c["texto_suave"])])

    # Tablas
    s.configure("Treeview", background="white", fieldbackground="white", foreground=c["texto"],
                rowheight=30, borderwidth=0, font=(FUENTE, 10))
    s.configure("Treeview.Heading", background="#E2E8F0", foreground=c["texto"], relief="flat",
                font=(FUENTE, 10, "bold"), padding=(8, 6))
    s.map("Treeview.Heading", background=[("active", "#CBD5E1")])
    s.map("Treeview", background=[("selected", c["seleccion"])], foreground=[("selected", c["texto"])])
    s.configure("Vertical.TScrollbar", background=c["fondo"], troughcolor="white", bordercolor="white",
                arrowcolor=c["texto_suave"])


TAGS_CON_FONDO = {"ACTIVO"}


def tarjeta(parent, titulo=None, ayuda=None, **pack):
    """Crea un panel blanco con título; devuelve el frame interior para poner contenido."""
    marco = tk.Frame(parent, bg=COLORES["tarjeta"], highlightthickness=1,
                     highlightbackground=COLORES["borde"], highlightcolor=COLORES["borde"])
    marco.pack(**({"fill": "x", "padx": 16, "pady": (16, 0)} | pack))
    interior = ttk.Frame(marco, style="Tarjeta.TFrame", padding=(16, 12))
    interior.pack(fill="both", expand=True)
    if titulo:
        ttk.Label(interior, text=titulo, style="TituloTarjeta.TLabel").grid(
            row=0, column=0, columnspan=12, sticky="w")
    if ayuda:
        ttk.Label(interior, text=ayuda, style="Ayuda.TLabel").grid(
            row=1, column=0, columnspan=12, sticky="w", pady=(0, 6))
    return interior


def campo(parent, fila, columna, etiqueta, widget):
    """Etiqueta pequeña arriba y el widget abajo, en la celda indicada."""
    ttk.Label(parent, text=etiqueta, style="Campo.TLabel").grid(
        row=fila, column=columna, sticky="w", padx=(0, 12), pady=(8, 2))
    widget.grid(row=fila + 1, column=columna, sticky="ew", padx=(0, 12))
    return widget


def tabla(parent, columnas):
    """columnas: lista de (clave, título, ancho, alineación). Devuelve el Treeview."""
    marco = tk.Frame(parent, bg=COLORES["tarjeta"], highlightthickness=1,
                     highlightbackground=COLORES["borde"], highlightcolor=COLORES["borde"])
    marco.pack(fill="both", expand=True, padx=16, pady=16)
    claves = [col[0] for col in columnas]
    tree = ttk.Treeview(marco, columns=claves, show="headings", selectmode="browse")
    for clave, titulo, ancho, alineacion in columnas:
        tree.heading(clave, text=titulo, anchor=alineacion)
        tree.column(clave, width=ancho, minwidth=60, anchor=alineacion, stretch=True)
    barra = ttk.Scrollbar(marco, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=barra.set)
    tree.pack(side="left", fill="both", expand=True)
    barra.pack(side="right", fill="y")

    tree.tag_configure("par", background=COLORES["fila_par"])
    tree.tag_configure("ACTIVO", background="#EFF6FF", font=(FUENTE, 10, "bold"))
    tree.tag_configure("PREMIUM", foreground="#7C3AED")
    for estado, (fondo, texto) in COLORES_ESTADO.items():
        tree.tag_configure(estado, foreground=texto)
    return tree


def llenar_tabla(tree, filas, etiqueta=None, clave=None):
    """filas: lista de tuplas de valores; etiqueta(fila, i) -> tag extra opcional.

    clave(fila) -> identificador de la fila (ej. el RUT). Permite saber qué registro
    se seleccionó sin depender del texto mostrado en las columnas.
    """
    tree.delete(*tree.get_children())
    for i, valores in enumerate(filas):
        extra = etiqueta(valores, i) if etiqueta else None
        if extra in TAGS_CON_FONDO:
            tags = [extra]  # evita que el fondo alternado tape el fondo propio
        else:
            tags = (["par"] if i % 2 else []) + ([extra] if extra else [])
        opciones = {"iid": str(clave(valores))} if clave else {}
        tree.insert("", "end", values=valores, tags=tags, **opciones)
