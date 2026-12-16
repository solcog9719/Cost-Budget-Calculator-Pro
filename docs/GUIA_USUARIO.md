# Guía del Usuario — Calculadora de Costos y Presupuestos Pro

Manual práctico paso a paso para operar el sistema.

---

## 1. Puesta en marcha

1. Tener **Python 3.11 o 3.12** instalado en Windows.
2. Instalar dependencias en un entorno virtual:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Ejecutar con doble clic en `run_app.bat`, desde `Menu Maestro Pro` (tarjeta **CALCULADORA DE COSTOS**), o por consola:
   ```powershell
   .\.venv\Scripts\pythonw.exe desktop_app.py
   ```

---

## 2. Personalización inicial (Logo y Nombre del Negocio)

1. En la barra superior derecha haz clic en **🏢 Subir Logo** (o directamente sobre el cuadro `SIN LOGO`) y elige la imagen de tu marca (`.png`, `.jpg`, `.jpeg`, `.webp`).
2. Haz clic en **✏️ Nombre** para escribir el nombre de tu empresa.
3. Elige el modo de fijación de precio en **Precio**:
   - **Margen sobre Venta (%):** Calcula el precio manteniendo margen real sobre venta.
   - **Markup sobre Costo (%):** Aplica recargo directo sobre el costo total (`CPT`).

---

## 3. Flujo operativo diario recomendado

1. **Insumos, MOD y Costos Fijos (Pestañas 4, 5 y 6):**
   - Mantén actualizados lotes y mermas en **📦 Insumos**.
   - Ajusta cargos, horas/día y días hábiles en **👷 MOD**.
   - Registra arriendos, nómina y servicios en **🏢 Costos Fijos**.
2. **Costeo de Productos con Foto (Pestañas 2 y 3):**
   - En **🥩 Costeo (+ Foto)** sube la fotografía de cada plato/producto, arma su receta con `ING`, `EMQ`, `BD`, `MOD` (minutos) y `CIF`, y guarda.
   - En **📸 Catálogo** revisa las tarjetas con foto y ajusta metas mensuales de venta (`doble clic` en la tabla inferior).
3. **Compras y Kardex Promedio Ponderado (Pestaña 7):**
   - Registra cada factura de compra con fletes y proveedor; revisa el Kardex por insumo y usa **⚡ Sincronizar Costos Catalogo desde CPP** cuando cambien tus precios reales de compra.
4. **Escenarios & CVU (Pestaña 8):**
   - Simula subidas de precios o cambios de gramaje en ingredientes y verifica tu Punto de Equilibrio Uniproducto y Multiproducto.
5. **Contabilidad & Estados Financieros (Pestañas 9 y 10):**
   - Registra ventas diarias en **📒 Contabilidad (POS)** (descontando automáticamente los insumos de la receta del Kardex) y registra los pagos de costos fijos.
   - Consulta en tiempo real el **Estado de Resultados**, **Flujo de Caja**, **Balance General cuadrado** y el **Dashboard KPI** en **📈 3 Estados Fin. & KPIs**, o exporta todo el libro de 9 hojas a Excel con **📥 Exportar Excel (.xlsx)**.
