import tkinter as tk
from tkinter import ttk, messagebox

from ..modelo.formato import formatear_moneda
from ..modelo.pago import PagoTarjetaCredito, PagoTarjetaDebito, PagoTransferencia
from .estilos import tarjeta, campo, tabla, llenar_tabla

METODOS_PAGO = {
    "Tarjeta de Crédito": lambda: PagoTarjetaCredito("1234"),
    "Tarjeta de Débito": lambda: PagoTarjetaDebito("1234"),
    "Transferencia Bancaria": lambda: PagoTransferencia("Banco"),
}


class VistaOperaciones(ttk.Frame):
    def __init__(self, parent, controlador):
        super().__init__(parent)
        self.controlador = controlador

        # Dos columnas del mismo ancho, para que no se muevan al cambiar el texto
        fila = ttk.Frame(self)
        fila.pack(fill="x")
        fila.columnconfigure(0, weight=1, uniform="operaciones")
        fila.columnconfigure(1, weight=1, uniform="operaciones")
        izquierda = ttk.Frame(fila); izquierda.grid(row=0, column=0, sticky="nsew")
        derecha = ttk.Frame(fila); derecha.grid(row=0, column=1, sticky="nsew")

        f1 = tarjeta(izquierda, "Registrar ingreso", "Se asigna el primer espacio libre del tipo del vehículo.",
                     fill="both", expand=True, padx=(16, 8))
        f1.columnconfigure(0, weight=1)
        self.cb_ing_pat = campo(f1, 2, 0, "Patente", ttk.Combobox(f1))
        ttk.Button(f1, text="Registrar ingreso", style="Primario.TButton", command=self.ingreso).grid(
            row=4, column=0, sticky="w", pady=(14, 2))
        self.cb_ing_pat.bind("<Return>", lambda _e: self.ingreso())

        f2 = tarjeta(derecha, "Registrar salida y pago", "Selecciona en la tabla un registro ACTIVO.",
                     fill="both", expand=True, padx=(8, 16))
        f2.columnconfigure(0, weight=1); f2.columnconfigure(1, weight=2)
        self.ent_sal_id = campo(f2, 2, 0, "ID registro", ttk.Entry(f2, width=8))
        self.cb_pago = campo(f2, 2, 1, "Método de pago", ttk.Combobox(f2, values=list(METODOS_PAGO), state="readonly"))
        self.cb_pago.current(0)
        self.lbl_estimado = ttk.Label(f2, text="", style="Destacado.TLabel")
        self.lbl_estimado.grid(row=4, column=1, sticky="w", pady=(14, 2))
        ttk.Button(f2, text="Cobrar y registrar salida", style="Primario.TButton", command=self.salida).grid(
            row=4, column=0, sticky="w", pady=(14, 2))
        self.ent_sal_id.bind("<KeyRelease>", lambda _e: self._mostrar_estimado())

        self.tree = tabla(self, [
            ("id", "ID", 50, "center"), ("patente", "Patente", 90, "w"), ("cliente", "Cliente", 170, "w"),
            ("espacio", "Espacio", 80, "center"), ("entrada", "Entrada", 140, "center"),
            ("salida", "Salida", 140, "center"), ("estado", "Estado", 100, "center"), ("total", "Total", 100, "e"),
        ])
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self.actualizar()

    def _id_ingresado(self):
        try:
            return int(self.ent_sal_id.get().strip())
        except ValueError:
            return None

    def _al_seleccionar(self, _evento):
        seleccion = self.tree.selection()
        if not seleccion: return
        valores = self.tree.item(seleccion[0], "values")
        self.ent_sal_id.delete(0, tk.END)
        self.ent_sal_id.insert(0, valores[0])
        self._mostrar_estimado()

    def _mostrar_estimado(self):
        id_r = self._id_ingresado()
        estimado = self.controlador.estimar_cobro(id_r) if id_r is not None else None
        if estimado:
            dias, total = estimado
            self.lbl_estimado.config(text=f"A pagar ahora: {formatear_moneda(total)} ({dias} día{'s' if dias != 1 else ''})")
        else:
            self.lbl_estimado.config(text="")

    def ingreso(self):
        exito, msg = self.controlador.registrar_ingreso(self.cb_ing_pat.get().strip())
        if exito:
            messagebox.showinfo("Éxito", msg)
            self.cb_ing_pat.set("")
            self.actualizar()
        else:
            messagebox.showerror("Error", msg)

    def salida(self):
        id_r = self._id_ingresado()
        if id_r is None:
            messagebox.showerror("Error", "Ingresa o selecciona un ID de registro válido."); return
        pago = METODOS_PAGO[self.cb_pago.get()]()
        exito, msg = self.controlador.registrar_salida(id_r, metodo_pago=pago)
        if exito:
            messagebox.showinfo("Éxito", msg)
            self.ent_sal_id.delete(0, tk.END)
            self.actualizar()
        else:
            messagebox.showerror("Error", msg)

    def actualizar(self):
        registros = self.controlador.get_registros_lista()
        dentro = {r["patente_vehiculo"] for r in registros if r["estado"] == "ACTIVO"}
        self.cb_ing_pat["values"] = [v["patente"] for v in self.controlador.get_vehiculos_lista()
                                     if v["patente"] not in dentro]
        # Los más recientes primero
        filas = [(r["id_registro"], r["patente_vehiculo"], r["cliente"], r["numero_espacio"], r["fecha_entrada"],
                  r["fecha_salida"], r["estado"], formatear_moneda(r["total"]))
                 for r in sorted(registros, key=lambda r: r["id_registro"], reverse=True)]
        llenar_tabla(self.tree, filas, lambda fila, _i: "ACTIVO" if fila[6] == "ACTIVO" else None)
        self._mostrar_estimado()
