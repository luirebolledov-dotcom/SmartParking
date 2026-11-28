import tkinter as tk
from tkinter import ttk, messagebox

from .estilos import tarjeta, campo, tabla, llenar_tabla

SEPARADOR = " · "


class VistaVehiculos(ttk.Frame):
    """Pestaña Vehículos: crear, listar, editar y eliminar vehículos."""

    def __init__(self, parent, controlador):
        super().__init__(parent)
        self.controlador = controlador
        self.patente_editando = None  # patente seleccionada para editar/eliminar

        f = tarjeta(self, "Vehículos",
                    "El dueño debe estar registrado como cliente. Haz clic en un vehículo de la tabla para "
                    "editarlo o eliminarlo.")
        for col in range(3):
            f.columnconfigure(col, weight=1)
        self.ent_pat = campo(f, 2, 0, "Patente", ttk.Entry(f))
        self.cb_rut = campo(f, 2, 1, "Dueño (RUT)", ttk.Combobox(f))
        self.cb_tipo = campo(f, 2, 2, "Tipo", ttk.Combobox(
            f, values=["AUTOMOVIL", "MOTOCICLETA", "ELECTRICO"], state="readonly"))
        self.cb_tipo.current(0)

        botones = ttk.Frame(f, style="Tarjeta.TFrame")
        botones.grid(row=4, column=0, columnspan=3, sticky="w", pady=(14, 2))
        self.btn_guardar = ttk.Button(botones, text="Guardar vehículo", style="Primario.TButton", command=self.guardar)
        self.btn_editar = ttk.Button(botones, text="Guardar cambios", style="Primario.TButton", command=self.editar)
        self.btn_eliminar = ttk.Button(botones, text="Eliminar", style="Peligro.TButton", command=self.eliminar)
        self.btn_limpiar = ttk.Button(botones, text="Limpiar", style="Secundario.TButton", command=self.limpiar)
        for i, boton in enumerate((self.btn_guardar, self.btn_editar, self.btn_eliminar, self.btn_limpiar)):
            boton.pack(side="left", padx=(0 if i == 0 else 8, 0))
        self.lbl_modo = ttk.Label(botones, text="", style="Ayuda.TLabel")
        self.lbl_modo.pack(side="left", padx=(14, 0))
        self.ent_pat.bind("<Return>", lambda _e: self.editar() if self.patente_editando else self.guardar())

        self.tree = tabla(self, [
            ("patente", "Patente", 110, "w"), ("tipo", "Tipo", 130, "w"),
            ("cliente", "Dueño", 220, "w"), ("rut", "RUT dueño", 130, "w"),
        ])
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self._modo_edicion(None)
        self.actualizar()

    # ------------------------------------------------------------ formulario
    def _escribir_patente(self, texto):
        self.ent_pat.state(["!readonly"])
        self.ent_pat.delete(0, tk.END)
        self.ent_pat.insert(0, texto)

    def _modo_edicion(self, patente):
        """patente=None: modo registrar. Con una patente: modo editar/eliminar ese vehículo."""
        self.patente_editando = patente
        editando = patente is not None
        self.ent_pat.state(["readonly"] if editando else ["!readonly"])
        self.btn_guardar.state(["disabled"] if editando else ["!disabled"])
        for boton in (self.btn_editar, self.btn_eliminar):
            boton.state(["!disabled"] if editando else ["disabled"])
        self.lbl_modo.config(text=f"Editando el vehículo {patente}" if editando else "")

    def _al_seleccionar(self, _evento):
        seleccion = self.tree.selection()
        if not seleccion or seleccion[0] == self.patente_editando:
            return
        datos = self.controlador.get_vehiculo(seleccion[0])
        if not datos:
            return
        self._escribir_patente(datos["patente"])
        self.cb_rut.set(f"{datos['rut_cliente']}{SEPARADOR}{datos['cliente']}")
        self.cb_tipo.set(datos["tipo"])
        self._modo_edicion(datos["patente"])

    def limpiar(self):
        self._escribir_patente("")
        self.cb_rut.set("")
        self.cb_tipo.current(0)
        self.tree.selection_remove(*self.tree.selection())
        self._modo_edicion(None)
        self.ent_pat.focus_set()

    def _rut_elegido(self):
        return self.cb_rut.get().split(SEPARADOR)[0].strip()

    # ------------------------------------------------------------ acciones
    def guardar(self):
        exito, msg = self.controlador.registrar_vehiculo(self._rut_elegido(), self.ent_pat.get().strip(),
                                                         self.cb_tipo.get())
        self._resultado(exito, msg)

    def editar(self):
        if not self.patente_editando:
            messagebox.showerror("Error", "Selecciona en la tabla el vehículo que quieres editar."); return
        exito, msg = self.controlador.editar_vehiculo(self.patente_editando, self._rut_elegido(), self.cb_tipo.get())
        self._resultado(exito, msg)

    def eliminar(self):
        if not self.patente_editando:
            messagebox.showerror("Error", "Selecciona en la tabla el vehículo que quieres eliminar."); return
        if not messagebox.askyesno("Eliminar vehículo",
                                   f"¿Eliminar el vehículo {self.patente_editando}?\n\n"
                                   "Esta acción no se puede deshacer.", icon="warning"):
            return
        exito, msg = self.controlador.eliminar_vehiculo(self.patente_editando)
        self._resultado(exito, msg)

    def _resultado(self, exito, msg):
        if exito:
            messagebox.showinfo("Éxito", msg)
            self.limpiar()
            self.actualizar()
        else:
            messagebox.showerror("Error", msg)

    def actualizar(self):
        self.cb_rut["values"] = [f"{c['rut']}{SEPARADOR}{c['nombre']}" for c in self.controlador.get_clientes_lista()]
        filas = [(v["patente"], v["tipo"], v["cliente"], v["rut_cliente"]) for v in self.controlador.get_vehiculos_lista()]
        llenar_tabla(self.tree, filas, clave=lambda fila: fila[0])
        if self.patente_editando and self.tree.exists(self.patente_editando):
            self.tree.selection_set(self.patente_editando)
        elif self.patente_editando:
            self.limpiar()
