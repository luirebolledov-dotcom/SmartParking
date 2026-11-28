from tkinter import ttk, messagebox

from .estilos import tarjeta, campo, tabla, llenar_tabla

FILTROS = ["Todos", "Disponible", "Ocupado", "Mantenimiento"]


class VistaMantenimiento(ttk.Frame):
    def __init__(self, parent, controlador):
        super().__init__(parent)
        self.controlador = controlador

        f = tarjeta(self, "Mantenimiento de espacios", "Un espacio OCUPADO no se puede enviar a mantenimiento.")
        f.columnconfigure(0, weight=1); f.columnconfigure(1, weight=3); f.columnconfigure(2, weight=1)
        self.cb_esp = campo(f, 2, 0, "N° espacio", ttk.Combobox(f))
        self.ent_motivo = campo(f, 2, 1, "Motivo (opcional)", ttk.Entry(f))
        self.cb_filtro = campo(f, 2, 2, "Mostrar en la tabla", ttk.Combobox(f, values=FILTROS, state="readonly"))
        self.cb_filtro.current(0)
        self.cb_filtro.bind("<<ComboboxSelected>>", lambda _e: self.actualizar())
        botones = ttk.Frame(f, style="Tarjeta.TFrame")
        botones.grid(row=4, column=0, columnspan=3, sticky="w", pady=(14, 2))
        ttk.Button(botones, text="Enviar a mantenimiento", style="Peligro.TButton",
                   command=lambda: self.mant(True)).pack(side="left")
        ttk.Button(botones, text="Finalizar mantenimiento", style="Secundario.TButton",
                   command=lambda: self.mant(False)).pack(side="left", padx=(8, 0))

        self.tree = tabla(self, [
            ("numero", "N° espacio", 100, "center"), ("tipo", "Tipo", 110, "w"),
            ("ubicacion", "Ubicación", 220, "w"), ("estado", "Estado", 140, "center"),
        ])
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self.actualizar()

    def _al_seleccionar(self, _evento):
        seleccion = self.tree.selection()
        if seleccion:
            self.cb_esp.set(self.tree.item(seleccion[0], "values")[0])

    def mant(self, enviar):
        exito, msg = self.controlador.gestionar_mantenimiento(self.cb_esp.get().strip().upper(), enviar, self.ent_motivo.get().strip())
        if exito:
            messagebox.showinfo("Éxito", msg)
            self.actualizar()
        else:
            messagebox.showerror("Error", msg)

    def actualizar(self):
        espacios = self.controlador.get_espacios_lista()
        self.cb_esp["values"] = [e["numero"] for e in espacios]
        filtro = self.cb_filtro.get().upper()
        filas = [(e["numero"], e["tipo"], e["ubicacion"], e["estado"]) for e in espacios
                 if filtro == "TODOS" or e["estado"] == filtro]
        llenar_tabla(self.tree, filas, lambda fila, _i: fila[3])
