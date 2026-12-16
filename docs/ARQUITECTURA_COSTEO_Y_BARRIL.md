# Arquitectura de Costeo, Mano de Obra Directa (MOD), CIF y Activos Visuales

Este documento detalla el motor de costeo unitario (`engine/costing.py`) y la persistencia SQLite/multimedia (`engine/storage.py`), migrados desde `BARRILAZO.xlsm` y `BARRIL_V2`.

---

## 1. Conversión de insumos y margen de error (`calc_supply_unit_prices`)

Cada insumo se compra por lote (`precio_lote`, `unidades_lote`) y contempla un porcentaje de merma o desperdicio (`margen_error`):

- `precio_sin_error = precio_lote / unidades_lote` *(si `unidades_lote > 0`)*
- `precio_con_error = precio_sin_error * (1 + margen_error)`

---

## 2. Estructura de receta (BOM) y precio de venta (`calc_product_costing`)

Cada producto combina líneas de 5 elementos (`ELEMENT_CODES`):
- `ING`: Ingredientes / Materia Prima Directa (`MPD`)
- `EMQ`: Empaques / Materia Prima Indirecta (`MPI`)
- `BD`: Bebidas
- `MOD`: Mano de Obra Directa (cantidad en minutos × valor minuto con factor)
- `CIF`: Costos Indirectos de Fabricación asignados mediante tasa CIF

$$\text{CPT} = \sum \text{cantidad}_i \times \text{costo\_unitario}_i$$

La aplicación soporta dos modos de fijación de precio configurables desde el encabezado:

| Modo | Fórmula de Precio de Venta | Comportamiento |
|---|---|---|
| **`margin` (Margen Real sobre Venta)** | $\text{Precio} = \frac{\text{CPT}}{1 - m}$ | Garantiza que $\frac{\text{Precio} - \text{CPT}}{\text{Precio}} = m$ |
| **`markup` (Recargo sobre Costo)** | $\text{Precio} = \text{CPT} \times (1 + m)$ | Replica el comportamiento original de Google Sheets / Excel |

---

## 3. Mano de Obra Directa (MOD) y Factor Prestacional Colombia

### Factor Prestacional (`calc_prestacional_factor`)
Valores base configurados (`DEFAULT_PRESTACIONAL`):
- **Prestaciones Sociales (`21.8333%`):** Primas (`1/12`), Vacaciones (`1/24`), Cesantías (`1/12`), Intereses Cesantías (`cesantias * 12%` = `1.00%`).
- **Seguridad Social y Parafiscales (`25.5440%`):** Salud (`12.0%`), Pensión (`8.5%`), ARL (`1.044%`), Caja de Compensación (`4.0%`).
- **Recargo Total:** `47.3773%` → **Factor Prestacional = `1.473773`**.

### Días hábiles y tarifa por hora/minuto (`calc_workdays_summary`, `calc_labor_hourly_rate`)
- Modo **`corregido`** (por defecto): $\text{días\_hábiles} = \text{días\_totales} - \text{festivos} - \text{fin\_semana}$ (`243` días/año).
- Modo **`exacto_sheets`** (auditoría 1:1): replica `EH = SUM(EF:EG)` (`122` días/año).
- $\text{valor\_hora\_sin\_factor} = \frac{\text{salario}}{\text{horas\_mensuales\_netas}}$
- $\text{valor\_hora\_con\_factor} = \text{valor\_hora\_sin\_factor} \times \text{factor\_prestacional}$
- $\text{valor\_minuto\_con\_factor} = \frac{\text{valor\_hora\_con\_factor}}{60}$

---

## 4. Costos Fijos y Tasas CIF (`FREQUENCIES`)

Conversión automática de cualquier costo fijo a su equivalente mensual:

| Frecuencia | Multiplicador mensual |
|---|---|
| `semanal` | `360 / 7 / 12` (`≈ 4.285714`) |
| `quincenal` | `2` |
| `mensual` | `1` |
| `bimestral` | `1 / 2` |
| `trimestral` | `1 / 3` |
| `cuatrimestral` | `1 / 4` |
| `semestral` | `1 / 6` |
| `anual` | `1 / 12` |

Las **Tasas CIF** dividen el costo fijo mensual total entre cada volumen base configurado en `cif_bases` (`Gramos de carne`, `Clientes`, `Platos vendidos`).

---

## 5. Gestión de Logo del Negocio y Fotos de Productos

Al subir una imagen (`.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`):
1. **Pillow** verifica que la imagen sea válida.
2. `CostingRepository.save_logo` / `save_product_photo` copia el archivo con nombre único UUID a `data/media/logos/` o `data/media/productos/` para evitar enlaces rotos aunque el usuario mueva el archivo original.
3. Las miniaturas se renderizan con relación de aspecto preservada en el encabezado, la ficha de costeo, las tarjetas visuales del catálogo y la hoja `RESUMEN_PRODUCTOS` al exportar a Excel.
