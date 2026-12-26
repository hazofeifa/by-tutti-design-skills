# Technical toolkit / Herramientas técnicas

## Setup / Instalación

Requires Python 3.11+ with Pillow 13+ for raster/ICC tools and fontTools 4.69.1+ for font inspection. Run from the repository root in a virtual environment.

Requiere Python 3.11+ con Pillow 13+ para raster/ICC y fontTools 4.69.1+ para inspección tipográfica. Ejecutar desde la raíz del repositorio en un entorno virtual.

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell (instead):
# .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The eight original local tools described below return JSON; the current CLI has 19 domain commands and five administrative commands. Run `bytutti commands` for the current list. The calculators use decimal strings for exact quantities or currency amounts. Exit 0 means the command ran, **not** that artwork passed production QA. Input/read errors return 2; the skill validator returns 1 for failed structural checks. The original eight local tools do not send data over the network or modify input files. Optional remote adapters in newer tools require explicit consent.

Las ocho herramientas locales originales descritas abajo devuelven JSON; la CLI actual tiene 19 comandos de dominio y cinco administrativos. Consultar `bytutti commands`. Las calculadoras usan cadenas decimales para cantidades o dinero. Código 0 significa ejecución correcta, **no** aprobación del arte final; 2 indica error de entrada/lectura y 1 indica errores de estructura en el validador de skills. Las ocho herramientas locales originales no envían datos a la red ni modifican originales. Los adaptadores remotos opcionales posteriores requieren consentimiento explícito.

## Coordinator / Coordinador

The eight commands can also run under the version 2.0 workflow coordinator (a ninth CLI entry point); see [coordinator.md](coordinator.md). / Los ocho comandos también pueden ejecutarse bajo el coordinador v2.0; consultar [coordinator.md](coordinator.md).

## Evaluation / Evaluación

The v2.1 tenth CLI entry point records supplied human/technical observations and detects regressions without automatically grading images. See [evaluation.md](evaluation.md). / El décimo comando v2.1 estructura observaciones aportadas y detecta regresiones sin juzgar imágenes automáticamente.

## Visual review / Inteligencia visual

Version 2.2 adds two CLI entry points: local visual layout/OCR inspection and multimodal review. See [visual-review.md](visual-review.md). / Añade dos comandos de inspección y revisión visual; la API remota es opcional.

## Creative engine / Motor creativo

Version 2.3 adds the thirteenth CLI, a complete local creative plan, protected edit, fit and audit flow with opt-in generation. See [creative-engine.md](creative-engine.md). / Añade planificación, edición protegida, adaptación y auditoría con generación opcional.

## Unified CLI / Comando unificado

Version 2.4 packages all 13 existing commands under `bytutti` and includes the skill resources. See [install.md](install.md). / v2.4 empaqueta los 13 comandos en `bytutti` con las skills incluidas.

## Local font preflight / Revisión local de fuentes

Version 2.17 adds `bytutti font` for read-only TTF/OTF metadata and exact-text base Unicode cmap checks. See [font-preflight.md](font-preflight.md). / v2.17 añade inspección de fuentes sin modificarlas; no certifica licencia, conformación ni legibilidad.

## Command reference / Referencia de comandos

Paths and dimensions below are fictional examples; substitute your own local files. Use consistent units for material layouts.

Las rutas y dimensiones son ejemplos ficticios; sustituir por archivos propios locales. Usar las mismas unidades para distribución de material.

| Module / Módulo | Purpose / Propósito |
|---|---|
| `print_calculator` | Minimum pixels, effective PPI / Píxeles mínimos, PPP efectivo |
| `image_inspector` | Raster metadata and alpha / Metadatos y alfa |
| `alpha_checker` | Alpha statistics and edge candidates / Estadísticas y posibles residuos |
| `design_compare` | Pixel difference and changed region / Diferencias y región cambiada |
| `svg_validator` | Static SVG preflight / Prechequeo estático SVG |
| `material_optimizer` | Uniform rectangular layout / Distribución rectangular uniforme |
| `cost_calculator` | Batch cost, markup and margin / Costos, recargo y margen |
| `skill_validator` | Repository skill structure / Estructura de las skills |

### Print / Impresión

```bash
python -m tools.print_calculator --width-cm 22 --height-cm 14 --ppi 300 --pixels 1536 1024
python -m tools.image_inspector artwork.png --width-cm 22 --height-cm 14 --ppi 300
```

Result: minimum 2599 × 1654 pixels; given 1536 × 1024, effective 177.338 × 185.783 PPI, insufficient for that target and mismatched aspect ratio. Never interpret metadata or resampling as native detail. The raster tools analyze stored pixel axes, not automatic EXIF rotation or ICC-transformed colors, and reject multi-frame input unless `--first-frame` is explicitly set. Raster size limit: 24 million pixels.

Resultado: mínimo 2599 × 1654 píxeles; con 1536 × 1024, se obtienen 177.338 × 185.783 PPP efectivos, insuficientes para ese objetivo y con relación de aspecto distinta. El remuestreo no recupera detalle real. Se analizan ejes originales, sin rotación EXIF automática ni conversión ICC; archivos multiframe requieren `--first-frame`. Límite: 24 millones de píxeles.

### Alpha and targeted revisions / Alfa y revisiones puntuales

```bash
python -m tools.alpha_checker artwork.png
python -m tools.design_compare original.png revised.png --threshold 5 --allowed-box 20 20 200 180
```

Alpha checker counts fully clear, opaque and intermediate-alpha pixels, plus very light/dark semi-transparent neighbors of fully transparent pixels. These are **candidates**, not confirmed halos. It does not classify painted checkerboards or opaque/color fringes. A fully opaque result is not a transparent background. Inspect visually on contrasting backgrounds. The comparison requires equal stored raster sizes, uses 8-bit compositing with no ICC conversion, ignores completely invisible RGB, and returns changed pixel count, bounding box and changed pixels outside the optional rectangle. Coordinates use zero-based half-open bounds (x0,y0,x1,y1); threshold is a channel difference 0–255, not a percentage.

El verificador contabiliza alfa y posibles residuos claros/oscuros semitransparentes cercanos a píxeles transparentes; **no confirma halos**, ni reconoce cuadrículas pintadas o halos opacos/de color. Revisar visualmente. La comparación requiere dimensiones iguales, usa composición de 8 bits sin gestión ICC, ignora RGB completamente invisible y reporta cambios fuera de una zona permitida. Coordenadas desde cero, extremo superior exclusivo; umbral de 0 a 255 por canal.

### SVG

```bash
python -m tools.svg_validator cut.svg
```

Flags missing or ambiguous physical dimensions/viewBox, image elements, possible exact textual geometry duplicates, open primitives, unclosed path subpaths, and certain elements/references needing inspection. Rejects malformed XML and DTD/entity declarations. It does not render, parse complete path grammar, resolve CSS, prove intersections, determine kerf, detect every duplicate, or verify mechanical stability. NO_STATIC_FLAGS does not mean cut-ready.

Señala dimensiones/viewBox ambiguos, imágenes, posibles duplicados textuales, primitivas abiertas, subtrayectos sin cierre explícito y referencias/elementos a revisar. Rechaza XML mal formado y declaraciones DTD/entidades. No renderiza ni resuelve CSS, no valida toda la geometría, duplicados, kerf, intersecciones ni estabilidad. NO_STATIC_FLAGS no equivale a listo para corte.

### Material

```bash
python -m tools.material_optimizer --roll-width 50 --piece-width 20 --piece-height 22 --quantity 17 --gap 1 --side-margin 1 --end-margin 1 --purchase-increment 50
# If allowed by material/design, compare uniform rotated orientation:
python -m tools.material_optimizer --roll-width 50 --piece-width 20 --piece-height 22 --quantity 17 --gap 1 --side-margin 1 --end-margin 1 --purchase-increment 50 --rotate
# For separate sheets, use --segment-length instead of --purchase-increment.
```

The first example (cm): 2 columns, 9 rows, 208 cm continuous length, 250 cm purchase. Rectangular bounding boxes only, not free-form nesting. Reserve trial cuts separately.

Primer ejemplo (cm): 2 columnas, 9 filas, 208 cm de largo continuo, 250 cm de compra. Solo cajas rectangulares, no anidado de formas libres. Añadir reserva de pruebas aparte.

### Costs / Costos

```bash
python -m tools.cost_calculator --quantity 10 --materials 500 --consumables 100 --labor 200 --overhead 200 --markup 30
```

All inputs are batch totals, except optional `--sale-price` (per item) and markup (percent). Example: cost 1000, target 130/item, 300 batch profit before unlisted costs, 23.0769% margin on sales. Cost markup and sales margin are not the same. Monetary outputs use two decimal places without imposing a specific currency.

Todos los costos se ingresan como totales del lote; `--sale-price` es unitario y recargo es porcentual. Ejemplo: costo 1000, objetivo 130/unidad, ganancia 300 antes de costos no contemplados, margen sobre ventas 23.0769%. Recargo y margen son conceptos distintos.

### Skills and tests / Skills y pruebas

```bash
python -m tools.skill_validator
python -m unittest discover -s tests -v
```

The structural validator uses the simple frontmatter convention of this repository. Behavioral acceptance cases and physical printing/cutting tests remain separate. Synthetic image and SVG fixtures are generated in temporary directories during tests. No private files are needed.

El validador comprueba la convención de metadatos de este repositorio. Los casos de aceptación conductual y las pruebas de impresión/corte físico son independientes. Las pruebas generan archivos sintéticos temporales sin datos privados.

## Advanced critique (v2.7)
`bytutti critique inspect/template/assess/compare` records local raster gates and manual evidence, with optional OCR. See [advanced critique](advanced-critique.md). No automatic production approval.
