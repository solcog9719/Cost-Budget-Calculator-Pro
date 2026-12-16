# Kardex Promedio Ponderado, Escenarios y Modelo CVU

Documentación de los módulos `engine/kardex.py` (`ui_kardex_compras.py`) y `engine/scenarios_cvu.py` (`ui_escenarios_cvu.py`).

---

## 1. Libro de Compras y Kardex Promedio Ponderado (`engine/kardex.py`)

Todos los movimientos de inventario se almacenan en `inventory_movements` y se procesan cronológicamente por `(fecha, id)`:

### Reglas de valoración (CPP)
1. **Entradas (`ENT` — Compras con Fletes o Ajustes Positivos):**
   - $\text{Total Entrada} = \text{Valor Compra} + \text{Fletes}$
   - $\text{Costo Unitario Entrada} = \frac{\text{Total Entrada}}{\text{Cantidad}}$
   - $\text{Saldo Cantidad} \leftarrow \text{Saldo Cantidad} + \text{Cantidad}$
   - $\text{Saldo Valor} \leftarrow \text{Saldo Valor} + \text{Total Entrada}$
   - $\text{CPP Vigente} \leftarrow \frac{\text{Saldo Valor}}{\text{Saldo Cantidad}}$

2. **Salidas (`SAL` — Consumo automático por Ventas POS o Bajas/Mermas):**
   - Cada venta registrada con *"Descontar receta del Kardex (CPP)"* genera automáticamente una salida por cada insumo (`ING`, `EMQ`, `BD`) de la receta del producto vendido (`cantidad_vendida * cantidad_receta`).
   - La salida se valora estrictamente al **último CPP vigente** del insumo:
     - $\text{Total Salida} = \text{Cantidad Consumida} \times \text{CPP Vigente}$
     - $\text{Saldo Cantidad} \leftarrow \text{Saldo Cantidad} - \text{Cantidad Consumida}$
     - $\text{Saldo Valor} \leftarrow \text{Saldo Valor} - \text{Total Salida}$
   - Si una salida excede las existencias disponibles, el Kardex protege el saldo contable en `0`, consume únicamente hasta el stock disponible y registra una alerta en `shortage_events` para reposición.

3. **Sincronización con Costeo:** `sync_supplies_from_kardex_cpp()` actualiza el catálogo de insumos con el costo promedio ponderado real calculado en Kardex.

---

## 2. Simulador de Escenarios de Costos y Cantidades (`simulate_cost_quantity_scenarios`)

Permite evaluar en paralelo sobre todos los productos:
- **Ajuste global de precios (%)** y/o **ajuste global de cantidades (%)**.
- **Ajustes específicos por insumo** (`price_deltas`, `qty_deltas`).
- Calcula para cada producto: `CPT Base`, `CPT Escenario`, variación `$` y `%`, margen real resultante conservando el precio de venta actual, y nuevo precio sugerido para sostener el margen objetivo original.

---

## 3. Modelo Costo–Volumen–Utilidad (`compute_cvu_model`)

Calcula el análisis **Mensual**, **Quincenal** (`× 0.5`) y **Semanal** (`× 0.25`):

- **Punto de Equilibrio Uniproducto:**
  $$\text{PE}_{\text{unidades}} = \frac{\text{Costos Fijos}}{\text{Precio} - \text{CPT}}, \qquad \text{PE}_{\$} = \frac{\text{Costos Fijos}}{\text{MC}\%}$$
- **Punto de Equilibrio Multiproducto Ponderado:**
  - Pondera el margen de contribución unitario según la participación porcentual (`share`) de cada producto en el mix planeado:
    $$\text{MC}_{\text{ponderado}} = \sum \text{share}_i \times (\text{Precio}_i - \text{CPT}_i)$$
    $$\text{PE}_{\text{total unidades}} = \frac{\text{Costos Fijos}}{\text{MC}_{\text{ponderado}}}$$
- **Comprobación Contable:** Verifica que al vender exactamente las unidades del Punto de Equilibrio multiproducto, $\text{Margen de Contribución} - \text{Costos Fijos} = \$0.00$.
- **Palancas adicionales:**
  - **Margen de Seguridad:** $\text{Ventas Planeadas} - \text{Ventas PE}$ (en `$` y `%`).
  - **GAO (Grado de Apalancamiento Operativo):** $\frac{\text{MC}}{\text{Utilidad Operativa}}$ y relación $\frac{\text{MC}}{\text{Costos Fijos}}$.
  - **Simulador de Utilidad Deseada:** $\text{Ventas Meta} = \frac{\text{Costos Fijos} + \text{Utilidad Deseada}}{\text{MC}\%}$.
