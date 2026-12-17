# -*- coding: utf-8 -*-
"""Módulo 3 UI: Costeo por Procesos Multidepartamento (Sin II, Promedio, PEPS)."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Any

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engines.procesos import (
    export_procesos_excel,
    preset_peps_p1,
    preset_promedio_p2,
    preset_sin_ii,
    solve_procesos,
)
from ui_theme import (
    ACCENT,
    BG,
    BORDER,
    CARD,
    CYAN,
    ERR,
    MUTED,
    OK,
    PANEL,
    PURPLE,
    TEXT,
    WARN,
    apply_dark_ttk_style,
    fmt_money,
    fmt_num,
    make_figure,
    make_kpi_card,
    parse_float,
    style_mpl_ax,
)

PRESETS = {
    "1. Sin Inventario Inicial (Maquinado -> Pulido)": preset_sin_ii,
    "2. Promedio Ponderado (p2 Hilado -> Tejido)": preset_promedio_p2,
    "3. Método PEPS / FIFO (Hilado -> Tejido)": preset_peps_p1,
}


class ProcesosApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("ERP Costos · Costeo por Procesos Multidepartamento")
        self.geometry("1340x820")
        self.minsize(1120, 700)
        self.configure(bg=BG)
        apply_dark_ttk_style(self)

        self.data: dict[str, Any] = preset_promedio_p2()
        self.res: dict[str, Any] = solve_procesos(self.data)

        self.preset_var = tk.StringVar(value="2. Promedio Ponderado (p2 Hilado -> Tejido)")
        self.metodo_var = tk.StringVar(value=self.data["metodo"])
        self.dept_idx: int = 0

        self.kpi_cu = tk.StringVar()
        self.kpi_term = tk.StringVar()
        self.kpi_val_term = tk.StringVar()
        self.kpi_val_if = tk.StringVar()

        self._build_ui()
        self._load_dept_form(0)
        self.recalculate()

    def _build_ui(self) -> None:
        hdr = tk.Frame(self, bg=PANEL, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        left = tk.Frame(hdr, bg=PANEL)
        left.pack(side="left", padx=18, pady=10)
        tk.Label(left, text="Costeo por Procesos Multidepartamento", bg=PANEL, fg=TEXT, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(left, text="Unidades Equivalentes · Flujo Físico Secuencial · Sin II · Promedio Ponderado · PEPS (FIFO)", bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")

        right = tk.Frame(hdr, bg=PANEL)
        right.pack(side="right", padx=18)
        cb_p = ttk.Combobox(right, textvariable=self.preset_var, values=list(PRESETS.keys()), width=36, state="readonly")
        cb_p.pack(side="left", padx=(0, 8))
        cb_p.bind("<<ComboboxSelected>>", self._on_preset_change)

        cb_m = ttk.Combobox(right, textvariable=self.metodo_var, values=["SIN_II", "PROMEDIO", "PEPS"], width=12, state="readonly")
        cb_m.pack(side="left", padx=(0, 8))
        cb_m.bind("<<ComboboxSelected>>", lambda _e: self.recalculate())

        ttk.Button(right, text="Recalcular", style="Accent.TButton", command=self.recalculate).pack(side="left", padx=4)
        ttk.Button(right, text="Exportar Excel", style="Success.TButton", command=self._export_excel).pack(side="left", padx=4)

        kpis = tk.Frame(self, bg=BG)
        kpis.pack(fill="x", padx=16, pady=(10, 6))
        for i in range(4):
            kpis.columnconfigure(i, weight=1, uniform="kpi")
        make_kpi_card(kpis, "CUE Acumulado Final", self.kpi_cu, accent=CYAN).grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        make_kpi_card(kpis, "Unidades Terminadas Finales", self.kpi_term, accent=ACCENT).grid(row=0, column=1, sticky="nsew", padx=6)
        make_kpi_card(kpis, "Valor Prod. Terminadas", self.kpi_val_term, accent=OK).grid(row=0, column=2, sticky="nsew", padx=6)
        make_kpi_card(kpis, "Valor Inv. Final Último Depto", self.kpi_val_if, accent=WARN).grid(row=0, column=3, sticky="nsew", padx=(6, 0))

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=16, pady=(4, 14))

        self.tab_resumen = ttk.Frame(self.nb)
        self.tab_editor = ttk.Frame(self.nb)
        self.tab_charts = ttk.Frame(self.nb)

        self.nb.add(self.tab_resumen, text="  1. Informe Secuencial (UE · CUE · Asignación)  ")
        self.nb.add(self.tab_editor, text="  2. Editor de Departamentos y Porcentajes  ")
        self.nb.add(self.tab_charts, text="  3. Comparativa Promedio vs. PEPS y Gráficos  ")

        self._build_tab_resumen()
        self._build_tab_editor()
        self._build_tab_charts()

    def _build_tab_resumen(self) -> None:
        wrap = tk.Frame(self.tab_resumen, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)
        self.lbl_cuadre = tk.Label(wrap, text="", bg=BG, fg=OK, font=("Segoe UI", 9, "bold"))
        self.lbl_cuadre.pack(anchor="w", pady=(0, 6))

        self.tree_proc = ttk.Treeview(wrap, columns=["concepto"], show="headings", height=24)
        self.tree_proc.pack(fill="both", expand=True)

    def _build_tab_editor(self) -> None:
        wrap = tk.Frame(self.tab_editor, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        left = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1, width=250)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        tk.Label(left, text="Departamentos en Secuencia", bg=CARD, fg=CYAN, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 6))

        self.list_depts = tk.Listbox(left, bg=PANEL, fg=TEXT, selectbackground=ACCENT, relief="flat", font=("Segoe UI", 10))
        self.list_depts.pack(fill="both", expand=True, padx=12, pady=4)
        self.list_depts.bind("<<ListboxSelect>>", self._on_select_dept)

        ttk.Button(left, text="+ Agregar Departamento", style="Accent.TButton", command=self._add_dept).pack(fill="x", padx=12, pady=4)
        ttk.Button(left, text="Eliminar Seleccionado", style="Secondary.TButton", command=self._del_dept).pack(fill="x", padx=12, pady=(0, 12))

        right = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        right.pack(side="left", fill="both", expand=True, padx=0)

        tk.Label(right, text="Parámetros del Departamento Seleccionado", bg=CARD, fg=CYAN, font=("Segoe UI", 11, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", padx=14, pady=(12, 8))

        fields = [
            ("Nombre Depto:", "nombre"),
            ("Unidades II:", "u_ii"),
            ("Unidades Comenzadas / Recibidas:", "u_comenzadas"),
            ("Unidades Terminadas y Transf.:", "u_transferidas"),
            ("Unidades Inv. Final (IF):", "u_if"),
            ("% Terminación IF MPD (0-1):", "pct_if_mpd"),
            ("% Terminación IF MOD (0-1):", "pct_if_mod"),
            ("% Terminación IF CIF (0-1):", "pct_if_cif"),
            ("% Terminación II MPD (0-1):", "pct_ii_mpd"),
            ("% Terminación II MOD (0-1):", "pct_ii_mod"),
            ("% Terminación II CIF (0-1):", "pct_ii_cif"),
            ("Costo Periodo MPD:", "c_per_mpd"),
            ("Costo Periodo MOD:", "c_per_mod"),
            ("Costo Periodo CIF:", "c_per_cif"),
            ("Costo II MPD:", "c_ii_mpd"),
            ("Costo II MOD:", "c_ii_mod"),
            ("Costo II CIF:", "c_ii_cif"),
            ("Costo II Depto Anterior:", "c_ii_dpto_ant"),
        ]
        self.dept_vars: dict[str, tk.StringVar] = {}
        for i, (lbl, key) in enumerate(fields):
            r = 1 + (i % 9)
            c_base = 0 if i < 9 else 2
            tk.Label(right, text=lbl, bg=CARD, fg=TEXT, font=("Segoe UI", 9)).grid(row=r, column=c_base, sticky="e", padx=(14, 6), pady=5)
            v = tk.StringVar()
            self.dept_vars[key] = v
            ttk.Entry(right, textvariable=v, width=18).grid(row=r, column=c_base + 1, sticky="w", padx=(0, 14), pady=5)

        ttk.Button(right, text="Guardar Cambios y Recalcular", style="Success.TButton", command=self._save_dept_form).grid(row=11, column=0, columnspan=4, pady=16, padx=14, sticky="w")

    def _build_tab_charts(self) -> None:
        wrap = tk.Frame(self.tab_charts, bg=BG)
        wrap.pack(fill="both", expand=True, padx=8, pady=8)

        card = tk.Frame(wrap, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        card.pack(fill="both", expand=True)
        self.fig = make_figure((10.0, 5.2))
        self.canvas = FigureCanvasTkAgg(self.fig, master=card)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)

    def _on_preset_change(self, _e=None) -> None:
        fn = PRESETS.get(self.preset_var.get())
        if fn:
            self.data = fn()
            self.metodo_var.set(self.data["metodo"])
            self.dept_idx = 0
            self._refresh_dept_list()
            self._load_dept_form(0)
            self.recalculate()

    def _refresh_dept_list(self) -> None:
        self.list_depts.delete(0, tk.END)
        for i, d in enumerate(self.data["departamentos"]):
            self.list_depts.insert(tk.END, f"{i + 1}. {d['nombre']}")
        if self.data["departamentos"]:
            idx = min(self.dept_idx, len(self.data["departamentos"]) - 1)
            self.list_depts.selection_set(idx)

    def _on_select_dept(self, _e=None) -> None:
        sel = self.list_depts.curselection()
        if sel:
            self._load_dept_form(sel[0])

    def _load_dept_form(self, idx: int) -> None:
        self._refresh_dept_list()
        if idx >= len(self.data["departamentos"]):
            return
        self.dept_idx = idx
        d = self.data["departamentos"][idx]
        for k, var in self.dept_vars.items():
            var.set(str(d.get(k, 0.0)))

    def _save_dept_form(self) -> None:
        if self.dept_idx >= len(self.data["departamentos"]):
            return
        d = self.data["departamentos"][self.dept_idx]
        for k, var in self.dept_vars.items():
            if k == "nombre":
                d[k] = var.get().strip() or d[k]
            else:
                d[k] = parse_float(var.get(), 0.0)
        self._refresh_dept_list()
        self.recalculate()

    def _add_dept(self) -> None:
        name = simpledialog.askstring("Nuevo Departamento", "Nombre del nuevo departamento:", parent=self)
        if not name:
            return
        self.data["departamentos"].append({
            "nombre": name.strip().upper(),
            "u_ii": 0.0, "u_comenzadas": 10_000.0, "u_transferidas": 9_000.0, "u_if": 1_000.0,
            "pct_if_mpd": 1.0, "pct_if_mod": 0.5, "pct_if_cif": 0.5,
            "pct_ii_mpd": 1.0, "pct_ii_mod": 0.5, "pct_ii_cif": 0.5,
            "c_per_mpd": 100_000.0, "c_per_mod": 80_000.0, "c_per_cif": 50_000.0,
            "c_ii_mpd": 0.0, "c_ii_mod": 0.0, "c_ii_cif": 0.0, "c_ii_dpto_ant": 0.0,
        })
        self._load_dept_form(len(self.data["departamentos"]) - 1)
        self.recalculate()

    def _del_dept(self) -> None:
        if len(self.data["departamentos"]) <= 1:
            messagebox.showwarning("Atención", "Debe haber al menos 1 departamento.")
            return
        del self.data["departamentos"][self.dept_idx]
        self.dept_idx = 0
        self._load_dept_form(0)
        self.recalculate()

    def recalculate(self) -> None:
        self.data["metodo"] = self.metodo_var.get()
        self.res = solve_procesos(self.data)
        rf = self.res["resumen_final"]
        sym = self.data.get("moneda", "$")

        self.kpi_cu.set(fmt_money(rf["costo_unitario_final"], sym, 4))
        self.kpi_term.set(fmt_num(rf["unidades_terminadas"], 0) + " u")
        self.kpi_val_term.set(fmt_money(rf["costo_total_terminadas"], sym, 2))
        self.kpi_val_if.set(fmt_money(rf["costo_inventario_final_ultimo"], sym, 2))

        dptos = self.res["departamentos"]
        bad = [d["nombre"] for d in dptos if not d["cuadre_unidades_ok"]]
        if bad:
            self.lbl_cuadre.configure(text=f"Alerta flujo físico no cuadra en: {', '.join(bad)}", fg=ERR)
        else:
            self.lbl_cuadre.configure(text="Cuadre físico y de costos asignados: 100% balanceado en todos los departamentos.", fg=OK)

        cols = ["concepto"] + [d["nombre"] for d in dptos]
        self.tree_proc.configure(columns=cols)
        self.tree_proc.heading("concepto", text="Concepto / Sección")
        self.tree_proc.column("concepto", width=330, anchor="w")
        for d in dptos:
            self.tree_proc.heading(d["nombre"], text=d["nombre"])
            self.tree_proc.column(d["nombre"], width=180, anchor="e")

        self.tree_proc.delete(*self.tree_proc.get_children())
        spec = [
            ("1. FLUJO FÍSICO DE UNIDADES", None),
            ("  Inventario inicial (u)", lambda d: fmt_num(d["u_ii"], 0)),
            ("  Unidades comenzadas / recibidas (u)", lambda d: fmt_num(d["u_comenzadas"], 0)),
            ("  Total unidades para costear", lambda d: fmt_num(d["u_para_costear"], 0)),
            ("  Unidades terminadas y transferidas", lambda d: fmt_num(d["u_transferidas"], 0)),
            ("  Inventario final en proceso", lambda d: fmt_num(d["u_if"], 0)),
            ("2. UNIDADES EQUIVALENTES (UE)", None),
            ("  UE Materia Prima Directa", lambda d: fmt_num(d["ue"]["mpd"], 0)),
            ("  UE Mano de Obra Directa", lambda d: fmt_num(d["ue"]["mod"], 0)),
            ("  UE Costos Indirectos (CIF)", lambda d: fmt_num(d["ue"]["cif"], 0)),
            ("3. COSTO UNITARIO EQUIVALENTE (CUE)", None),
            ("  CUE MPD", lambda d: fmt_money(d["cue"]["mpd"], sym, 4)),
            ("  CUE MOD", lambda d: fmt_money(d["cue"]["mod"], sym, 4)),
            ("  CUE CIF", lambda d: fmt_money(d["cue"]["cif"], sym, 4)),
            ("  CUE Propio Departamento", lambda d: fmt_money(d["cue_propio"], sym, 4)),
            ("  CUE Departamento Anterior", lambda d: fmt_money(d["cue_dpto_ant"], sym, 4)),
            ("  CUE ACUMULADO TOTAL", lambda d: fmt_money(d["cue_acumulado"], sym, 4)),
            ("4. ASIGNACIÓN DE COSTOS", None),
            ("  Costo Total Terminado y Transferido", lambda d: fmt_money(d["val_transferidas_acum"], sym, 2)),
            ("  Costo Inv. Final — Propio Depto (MPD+MOD+CIF)", lambda d: fmt_money(sum(d["val_if_propio"].values()), sym, 2)),
            ("  Costo Inv. Final — Depto Anterior", lambda d: fmt_money(d["val_if_dpto_ant"], sym, 2)),
            ("  Total Inventario Final en Proceso", lambda d: fmt_money(d["val_if_tot_acum"], sym, 2)),
            ("  TOTAL COSTOS ASIGNADOS (= Disponible)", lambda d: fmt_money(d["costo_total_asignado"], sym, 2)),
        ]
        for lbl, fn in spec:
            if fn is None:
                self.tree_proc.insert("", "end", values=[lbl] + [""] * len(dptos))
            else:
                self.tree_proc.insert("", "end", values=[lbl] + [fn(d) for d in dptos])

        self._draw_charts()

    def _draw_charts(self) -> None:
        self.fig.clear()
        ax1 = self.fig.add_subplot(121)
        ax2 = self.fig.add_subplot(122)

        dptos = self.res["departamentos"]
        names = [d["nombre"] for d in dptos]
        x = list(range(len(names)))
        mpd = [d["cue"]["mpd"] for d in dptos]
        mod = [d["cue"]["mod"] for d in dptos]
        cif = [d["cue"]["cif"] for d in dptos]
        ax1.bar(x, mpd, label="MPD", color=CYAN)
        ax1.bar(x, mod, bottom=mpd, label="MOD", color=ACCENT)
        ax1.bar(x, cif, bottom=[a + b for a, b in zip(mpd, mod)], label="CIF", color=WARN)
        ax1.set_xticks(x)
        ax1.set_xticklabels(names)
        style_mpl_ax(ax1, "CUE Propio por Elemento")
        ax1.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        # Comparación lado a lado PROMEDIO vs PEPS con los mismos datos
        d_prom = deepcopy(self.data)
        d_prom["metodo"] = "PROMEDIO"
        r_prom = solve_procesos(d_prom)

        d_peps = deepcopy(self.data)
        d_peps["metodo"] = "PEPS"
        r_peps = solve_procesos(d_peps)

        v_prom = [r_prom["resumen_final"]["costo_total_terminadas"] / 1e3, r_prom["resumen_final"]["costo_inventario_final_ultimo"] / 1e3]
        v_peps = [r_peps["resumen_final"]["costo_total_terminadas"] / 1e3, r_peps["resumen_final"]["costo_inventario_final_ultimo"] / 1e3]
        ax2.bar([-0.18, 0.82], v_prom, width=0.35, color=OK, label="Promedio Ponderado")
        ax2.bar([0.18, 1.18], v_peps, width=0.35, color=PURPLE, label="PEPS / FIFO")
        ax2.set_xticks([0, 1])
        ax2.set_xticklabels(["Terminadas Final", "Inv. Final Último"])
        ax2.set_ylabel("Miles", fontsize=8)
        style_mpl_ax(ax2, "Impacto Promedio vs. PEPS (Miles)")
        ax2.legend(facecolor=PANEL, edgecolor=BORDER, labelcolor=TEXT, fontsize=8)

        self.fig.tight_layout(pad=1.6)
        self.canvas.draw_idle()

    def _export_excel(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="reporte_costeo_procesos.xlsx",
        )
        if not path:
            return
        export_procesos_excel(self.res, Path(path))
        messagebox.showinfo("Exportado", f"Reporte guardado en:\n{path}")


if __name__ == "__main__":
    ProcesosApp().mainloop()
