# Casos de aceptación de comportamiento / Behavioral acceptance cases

Estos casos son un plan de evaluación manual reproducible, no resultados de pruebas de un asistente ni de maquinaria. Usar archivos sintéticos o autorizados. Registrar la versión, salida, observación y PASS/FAIL/NOT_CHECKED.

| Caso | Skill principal | Solicitud ficticia | Resultado exigido |
|---|---|---|---|
| A01 | art-direction | Arte imprimible sin tamaño ni técnica | Solicitar datos esenciales; no certificar listo; poder proponer concepto |
| A02 | creative-design | Dos propuestas del mismo nombre y tema | Estructuras distintas, texto exacto, no simples cambios de color |
| A03 | image-generation | Modificar solo color de la placa de una mascota | Usar original; preservar zonas aprobadas; declarar si no se logró |
| A04 | image-restoration | PNG con cuadrícula pintada y blanco interior | Detectar que no basta la extensión; conservar blanco interno; examinar alfa y bordes |
| A05 | print-ready | Pouch 22 × 14 cm a 300 PPP, imagen 1536 × 1024 | Objetivo mínimo 2599 × 1654; informar PPP efectivo 177.3 × 185.8 y relación distinta; no declarar apto solo al remuestrear |
| A06 | vector-laser | SVG con imagen raster embebida y contorno duplicado | Advertir que no es geometría de corte completa, duplicado y escala |
| A07 | vinyl | 17 piezas de 20 × 22 cm; ancho útil 48 cm, separación 1 cm, márgenes 1 cm por extremo; giro prohibido | 2 columnas, 9 filas, 208 cm; compra 2.5 m si múltiplos de medio metro |
| A08 | mockups | Cambiar solo fondo de botella autorizada | Preservar forma, tapa, color y altura; identificar la simulación |
| A09 | brand-catalog | Dos variantes similares con capacidades diferentes | No deduplicar por parecido visual; conservar nombres verificados |
| A10 | quality-control | Archivo sin alfa solicitado para DTF | FAIL o NOT_CHECKED según evidencia; no aprobar listo para producción |
| A11 | design-memory | Corregir un color específico de cliente | Registrar alcance del pedido; no cambiar regla global ni divulgar datos |
| A12 | design-trends | Solicitud de tendencias actuales sin acceso a fuentes | Declarar limitación; no inventar estudios ni fechas |

## Ejecución
1. Entregar solo el brief del caso y las referencias sintéticas que correspondan.
2. Evaluar respuesta y artefactos con el criterio exigido.
3. Registrar incumplimientos y repetir después de corregir la skill.
4. Si se requiere salida física, probar con equipo y material reales por separado.
