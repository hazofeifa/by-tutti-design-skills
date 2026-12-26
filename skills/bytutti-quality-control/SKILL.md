---
name: bytutti-quality-control
description: "Audita resultados gráficos y arte final antes de entregar: fidelidad al brief, ortografía, composición, resolución, transparencia, geometría y compatibilidad con técnica de producción. Usar al revisar cualquier archivo de diseño o corregir defectos. Activar automáticamente antes de entregar cualquier resultado de diseño o cotización y al detectar problemas; revisar solo criterios aplicables."
---

# quality-control

## Entradas
En bandejas del motor `packaging`, comprobar corte y doblez por separado, pestañas, escala en mm y ensamble con el material real. `PROTOTYPE_REQUIRED` y `REVIEW_REQUIRED` mantienen abierta la aprobación física aunque las pruebas digitales pasen.

En SVG derivados del motor local, revisar el umbral, dimensiones en mm, huecos y contornos junto con `bytutti svg archivo.svg`. Los informes de `vectorize` y `svg-optimize` no certifican fabricación. Comparar visualmente con el original y probar el material.

Brief, referencias autorizadas, elementos aprobados, archivo final real, técnica y requisitos. Distinguir inspección de archivo, revisión visual y prueba física.

## Flujo
Verificar evidencias y correcciones, utilizar critique si está disponible y no presentar PASS sin pruebas reales. Para una instalación completa, verificar la presencia de las 18 skills esperadas con el validador; una traza de activación no acredita ejecución.

1. Comparar texto, nombres, acentos, composición, estilo, dimensiones y cambios solicitados. Revisar zonas bloqueadas y elementos no pedidos.
2. Examinar a tamaño real y miniatura. Comprobar legibilidad, jerarquía, recortes, anomalías anatómicas, deformaciones, halos y detalles críticos.
3. Elegir verificaciones técnicas según el entregable: raster (píxeles, PPP efectivo, alfa, bordes), vector (unidades, geometría, duplicados, operaciones), mockup (fidelidad, perspectiva), editable (capas y texto cuando sean necesarios).
4. Registrar por criterio el resultado PASS, FAIL, NOT_CHECKED o N/A, la evidencia y la acción necesaria. Nunca presentar una comprobación no hecha como exitosa.
5. Si hay defectos críticos, reportarlos y corregir solo si el usuario solicitó una modificación; en revisión de solo lectura, no editar. Si una herramienta o archivo no está disponible, señalarlo; no afirmar aptitud final ni simular una prueba.
6. Clasificar según la tabla. Entregar archivo o propuesta con limitaciones; recomendar prueba de proveedor cuando la técnica dependa de reproducción física.

| Estado | Criterio |
|---|---|
| Aprobado digitalmente | Todas las comprobaciones digitales aplicables realizadas y superadas. No significa prueba física. |
| Requiere revisión | Requisito esencial no comprobado, dependencia externa o advertencia sin resolver. |
| Rechazado para producción | Defecto crítico conocido; no entregar como arte final. |

Consultar [registro de control](references/qa-record.md).

## Herramientas opcionales
Si el repositorio está disponible, usar las herramientas de inspección raster, alfa, comparación, cálculo de impresión o SVG descritas en `docs/tools.md`; conservar la salida pertinente como evidencia. Un código de salida 0 indica ejecución, no PASS de producción. Revisar visualmente y marcar NOT_CHECKED cuando no exista evidencia.

## Coordinación especializada
Cuando corresponda, añadir las pruebas de tipografía, color, adaptación física, continuidad de patrones, empaque y costos de sus skills especializadas. Ningún ejemplo o cálculo automatizado prueba reproducción física.

Para una fuente TTF/OTF suministrada, el preflight local `bytutti font` comprueba correspondencias cmap del texto exacto sin modificarlo. Conservar la fuente y texto vinculados a la evidencia; los glifos ausentes requieren corrección explícita. Cobertura completa y metadatos de licencia no certifican apariencia, conformación, legibilidad ni derechos de uso: mantener revisión manual.

## Informe coordinado
Si está disponible la copia completa del repositorio, `python -m tools.design_workflow brief.json --run` recoge evidencia de los controles planificados. Solo PASS confirma la comprobación digital correspondiente; los estados ERROR, FAIL, REVIEW y NOT_CHECKED requieren corrección o revisión. Incluso DIGITAL_CHECKS_PASSED no implica aprobación física. Integrar manualmente los controles visuales, del proveedor y las pruebas reales.

## Evaluación reproducible (v2.1)
Cuando exista un caso local, usar `python -m tools.design_evaluation plan caso.json` para seleccionar criterios y `evaluate caso.json observaciones.json --baseline anterior.json` para contrastar versiones del mismo caso. Registrar evidencia real por criterio, incluido el informe técnico pertinente; omisiones son NOT_CHECKED. No usar un promedio para ocultar defectos. Una regresión de PASS a NOT_CHECKED exige recuperar evidencia; REVIEW_PASSED solo refleja observaciones aportadas y no autoriza producción. Ver `docs/evaluation.md` en la copia completa.

## Revisión visual v2.2
Usar `tools.visual_inspector` para métricas de distribución y OCR local cuando corresponda; nunca inferir calidad estética o autoría de IA por métricas. `tools.visual_review` prepara una rúbrica multimodal y sugerencias provisionales; verificar contra originales antes de pasar evidencia a la evaluación. Consultar `docs/visual-review.md`.

## Motor creativo v2.3
`tools.creative_engine audit` usa el coordinador y una medición aproximada de margen, y devuelve plantilla humana pendiente. Revisar candidato nativo además del lienzo adaptado, fidelidad, texto y prueba física. Un lienzo con dimensiones correctas no garantiza calidad de la imagen original.

## Revisión cruzada v2.5
Si recibís un paquete del orquestador, revisar el contexto fijo y resultados upstream. Registrar cada criterio requerido con evidencia real; no completar con FAIL o NOT_CHECKED. Si un defecto procede de una etapa anterior, solicitar corrección acotada a un cambio permitido. Repetir controles técnicos si cambia el archivo. El estado de revisión completada es un registro de observaciones, no aprobación de producción.

## Retroalimentación v2.6
Después de revisión real, distinguir un defecto del pedido, una excepción y una preferencia duradera. Proponer un aprendizaje con evidencia y ámbito mínimo; no confirmar ni generalizar por un PASS técnico o una sola corrección sin autorización explícita. No publicar el registro privado.

## Evaluación visual avanzada v2.7
Si está disponible, usar `bytutti critique inspect/template/assess/compare` para vincular comprobaciones y observaciones reales al contrato y archivo. Revisar jerarquía, ritmo, proporción, texto, fidelidad, bordes y artefactos; marcar NOT_CHECKED cuando no haya evidencia. Las métricas de islas y contraste son indicios, no veredictos. Corregir solo la zona autorizada, reinspeccionar y contrastar regresiones; consultar `docs/advanced-critique.md`. Nunca interpretar el informe como aprobación de producción.

## Aceptación
Estados sustentados con evidencia, defectos críticos corregidos o declarados y revisión física distinguida de revisión digital. No usar una puntuación global como sustituto de controles esenciales.


## Retroalimentación para diseño futuro (v2.10)
Tras la revisión, separar hallazgo técnico, criterio estético del pedido y corrección confirmada por el usuario. Un PASS técnico o aprobación de un diseño no confirma una regla permanente. Si el usuario autoriza almacenamiento privado, pasar observaciones mínimas a design-memory; no cambiar silenciosamente la guía global.

## Control de coherencia visual
Contrastar el arte real contra la dirección elegida; una auditoría de declaraciones de `bytutti identity audit` solo compara colores y categorías tipográficas declarados. Inspeccionar composición, fidelidad, medidas, legibilidad y proceso. Excepciones requieren revisión, nunca aprobación automática. El contraste sRGB de una paleta no demuestra resultado físico.
