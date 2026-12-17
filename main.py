# -*- coding: utf-8 -*-
"""Launcher Ejecutivo — Mini-ERP de Costos Pro (5 Modelos de Costeo)."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

BASE_DIR = Path(__file__).resolve().parent
SHARED_VENV_DIR = Path(r"C:\Users\mlope\.gemini\antigravity\scratch\calculadora_costos_pro\.venv\Scripts")
CALC_PRO_SCRIPT = BASE_DIR / "desktop_app.py"

BG = "#0F172A"
PANEL = "#111827"
CARD = "#1E293B"
CARD_HI = "#263449"
TEXT = "#F1F5F9"
MUTED = "#94A3B8"
BORDER = "#334155"

MODULES = [
    {
        "tag": "MÓDULO 01 · COMERCIAL & RECETAS",
        "title": "Calculadora Estándar, CVU y Kardex",
        "accent": "#2563EB",
        "script": CALC_PRO_SCRIPT,
        "desc": "Costeo por recetas (BOM) con insumos ING/EMQ/BD, nómina prestacional Colombia y punto de equilibrio.",
        "bullets": [
            "• Escandallo multi-producto con fotos y logo del negocio",
            "• Simulador CVU, sensibilidad y estados financieros",
            "• Kardex de compras integrado (8 idiomas)",
        ],
        "badges": "BOM · Prestaciones CO · CVU · Kardex · PyG",
    },
    {
        "tag": "MÓDULO 02 · DEPARTAMENTALIZACIÓN",
        "title": "Prorrateo de Costos por Departamentos",
        "accent": "#0EA5E9",
        "script": BASE_DIR / "modules" / "app_departamentos.py",
        "desc": "Secciones homogéneas con reparto primario, subreparto en cascada de centros auxiliares y PyG funcional.",
        "bullets": [
            "• Reparto primario + subreparto auxiliar (m², h calidad)",
            "• Imputación de aprovisionamiento, PT y supuesto WIP",
            "• Caso Bicicletas (Eléctricas y Montaña) + Excel",
        ],
        "badges": "Reparto Primario · Subreparto · WIP · PyG Funcional",
    },
    {
        "tag": "MÓDULO 03 · PRODUCCIÓN CONTINUA",
        "title": "Costeo por Procesos Multidepartamento",
        "accent": "#10B981",
        "script": BASE_DIR / "modules" / "app_procesos.py",
        "desc": "Flujo físico secuencial entre departamentos con cálculo de Unidades Equivalentes y CUE acumulado.",
        "bullets": [
            "• Soporta Sin Inv. Inicial, Promedio Ponderado y PEPS (FIFO)",
            "• Arrastre automático del costo del departamento anterior",
            "• Comparativa gráfica Promedio vs. PEPS y casos p1/p2",
        ],
        "badges": "UE · CUE · Promedio Ponderado · PEPS / FIFO",
    },
    {
        "tag": "MÓDULO 04 · LOTES Y ÓRDENES (OT)",
        "title": "Órdenes de Producción & Caso Integral",
        "accent": "#F59E0B",
        "script": BASE_DIR / "modules" / "app_ordenes_integral.py",
        "desc": "Control por Orden de Producción (OT) y acumulación integral con Kardex, planilla multi-país y prorrateo CIF.",
        "bullets": [
            "• Kardex MPD (fletes, seguros, dctos) en Promedio o PEPS",
            "• Planilla fija/destajo con cargas Perú 44.58% / Col. 46.83%",
            "• Hojas OT (Tasa CIF vs. Real) + Caso Blacky & Browny S.A.C.",
        ],
        "badges": "Hojas OT · Kardex Fletes · Cargas PE/CO · Estado Costos",
    },
    {
        "tag": "MÓDULO 05 · VARIACIONES & CONTABILIDAD",
        "title": "Costos Estándar, Variaciones y PUC",
        "accent": "#8B5CF6",
        "script": BASE_DIR / "modules" / "app_estandar_puc.py",
        "desc": "Tarjeta estándar, comparador Kardex al Estándar vs. al Real (PUC 1405/7105/2205) y análisis de 7 variaciones.",
        "bullets": [
            "• MOD con holgura/suplementos y tasas CIF fija + variable",
            "• Variaciones MPD (P/Q), MOD (S/E) y 3 vías CIF (Pres/Cap/Ef)",
            "• Diagnóstico de causas Guía UNAB + Caso Compañía X",
        ],
        "badges": "Guía UNAB · PUC 1405/7105 · TStF+TStV · 7 Variaciones",
    },
]


def resolve_python_executable(prefer_windowless: bool = True) -> str:
    local_venv = BASE_DIR / ".venv" / "Scripts"
    candidates = [
        local_venv / ("pythonw.exe" if prefer_windowless else "python.exe"),
        local_venv / "python.exe",
        SHARED_VENV_DIR / ("pythonw.exe" if prefer_windowless else "python.exe"),
        SHARED_VENV_DIR / "python.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return sys.executable


class ErpCostosLauncher(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Mini-ERP de Costos Pro — Suite Modular de Contabilidad de Costos")
        self.geometry("1220x740")
        self.minsize(1040, 640)
        self.configure(bg=BG)

        self.status_var = tk.StringVar(value="Listo. Selecciona un modelo de costeo para abrirlo de forma aislada.")
        self._build_ui()

    def _build_ui(self) -> None:
        # Top Header
        hdr = tk.Frame(self, bg=PANEL, height=82)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        left = tk.Frame(hdr, bg=PANEL)
        left.pack(side="left", padx=24, pady=14)
        tk.Label(
            left,
            text="MINI-ERP DE COSTOS PRO",
            bg=PANEL,
            fg=TEXT,
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left,
            text="Suite Integrada: Recetas/CVU · Departamentalización · Procesos · Órdenes (OT) · Costos Estándar & PUC",
            bg=PANEL,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(hdr, bg=PANEL)
        right.pack(side="right", padx=24)
        tk.Label(
            right,
            text="5 Módulos Activos",
            bg="#1E3A5F",
            fg="#7DD3FC",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=6,
        ).pack()

        # Grid Container
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=22, pady=16)

        row_top = tk.Frame(body, bg=BG)
        row_top.pack(fill="both", expand=True, pady=(0, 12))
        for i in range(3):
            row_top.columnconfigure(i, weight=1, uniform="top")
            row_top.rowconfigure(0, weight=1)
            self._create_card(row_top, MODULES[i]).grid(row=0, column=i, sticky="nsew", padx=6)

        row_bot = tk.Frame(body, bg=BG)
        row_bot.pack(fill="both", expand=True)
        for i in range(2):
            row_bot.columnconfigure(i, weight=1, uniform="bot")
            row_bot.rowconfigure(0, weight=1)
            self._create_card(row_bot, MODULES[3 + i]).grid(row=0, column=i, sticky="nsew", padx=6)

        # Status Bar
        sb = tk.Frame(self, bg=PANEL, height=34)
        sb.pack(fill="x", side="bottom")
        sb.pack_propagate(False)
        tk.Label(sb, textvariable=self.status_var, bg=PANEL, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=20, pady=6)

    def _create_card(self, parent: tk.Misc, mod: dict) -> tk.Frame:
        card = tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        accent_bar = tk.Frame(card, bg=mod["accent"], height=4)
        accent_bar.pack(fill="x", side="top")

        inner = tk.Frame(card, bg=CARD, padx=16, pady=12)
        inner.pack(fill="both", expand=True)

        lbl_tag = tk.Label(inner, text=mod["tag"], bg=CARD, fg=mod["accent"], font=("Segoe UI", 8, "bold"))
        lbl_tag.pack(anchor="w")

        lbl_title = tk.Label(inner, text=mod["title"], bg=CARD, fg=TEXT, font=("Segoe UI", 12, "bold"), wraplength=340, justify="left")
        lbl_title.pack(anchor="w", pady=(4, 4))

        lbl_desc = tk.Label(inner, text=mod["desc"], bg=CARD, fg=MUTED, font=("Segoe UI", 9), wraplength=355, justify="left")
        lbl_desc.pack(anchor="w", pady=(0, 8))

        bullets_box = tk.Frame(inner, bg=CARD)
        bullets_box.pack(fill="x", pady=(0, 8))
        bullet_labels = []
        for b in mod["bullets"]:
            bl = tk.Label(bullets_box, text=b, bg=CARD, fg="#CBD5E1", font=("Segoe UI", 8), anchor="w", justify="left")
            bl.pack(anchor="w", pady=1)
            bullet_labels.append(bl)

        footer = tk.Frame(inner, bg=CARD)
        footer.pack(fill="x", side="bottom", pady=(6, 0))
        lbl_badges = tk.Label(footer, text=mod["badges"], bg=CARD, fg="#64748B", font=("Segoe UI", 8))
        lbl_badges.pack(side="left")

        btn = tk.Button(
            footer,
            text="Abrir módulo  →",
            bg=mod["accent"],
            fg="#FFFFFF",
            activebackground=mod["accent"],
            activeforeground="#FFFFFF",
            relief="flat",
            font=("Segoe UI", 9, "bold"),
            padx=12,
            pady=5,
            cursor="hand2",
            command=lambda m=mod: self._launch_module(m),
        )
        btn.pack(side="right")

        hover_widgets = [card, inner, lbl_tag, lbl_title, lbl_desc, bullets_box, footer, lbl_badges] + bullet_labels

        def on_enter(_e=None):
            card.configure(highlightbackground=mod["accent"], bg=CARD_HI)
            for w in hover_widgets[1:]:
                w.configure(bg=CARD_HI)

        def on_leave(_e=None):
            card.configure(highlightbackground=BORDER, bg=CARD)
            for w in hover_widgets[1:]:
                w.configure(bg=CARD)

        for w in hover_widgets:
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

        return card

    def _launch_module(self, mod: dict) -> None:
        script: Path = Path(mod["script"])
        if not script.is_file():
            messagebox.showerror("Archivo no encontrado", f"No se encontró el script del módulo:\n{script}")
            self.status_var.set(f"Error: falta {script.name}")
            return

        py_exe = resolve_python_executable(prefer_windowless=True)
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        try:
            subprocess.Popen(
                [py_exe, str(script)],
                cwd=str(script.parent),
                creationflags=creationflags,
            )
            self.status_var.set(f"Módulo abierto en ventana independiente: {mod['title']}")
        except Exception as exc:
            messagebox.showerror("Error al abrir módulo", f"No se pudo iniciar {mod['title']}:\n{exc}")
            self.status_var.set(f"Error abriendo {mod['title']}")


if __name__ == "__main__":
    ErpCostosLauncher().mainloop()
