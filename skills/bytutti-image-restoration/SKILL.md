---
name: bytutti-image-restoration
description: "Restaura imágenes, elimina fondos y limpia bordes para personalización, DTF, sublimación y otros usos. Usar ante halos, cuadrículas falsas, recortes, baja resolución, máscaras o fondo transparente."
---

# image-restoration

## Entradas
Original disponible, sujeto que debe conservarse, fondo a retirar, técnica y tamaño final. Mantener intacta una copia.

## Flujo
1. Inspeccionar resolución nativa, modo de color, alfa, compresión y defectos visibles. Distinguir contenido blanco interno de fondo externo; no eliminar todo blanco indiscriminadamente.
2. Usar edición con máscara o herramienta apropiada para aislar el sujeto. Refinar bordes sin mutilar detalles finos; revisar pelo, trazos, extremos y cavidades.
3. Cuando el original tiene baja resolución, restaurar lo recuperable y declarar si hubo reconstrucción o remuestreo. No inventar precisión ni recuperar información inexistente.
4. Inspeccionar el resultado en fondos contrastantes claros y oscuros y al tamaño previsto. Examinar píxeles opacos, transparentes y semitransparentes si se dispone del archivo.
5. Examinar bordes para detectar halos claros u oscuros, contorno artificial, manchas, pérdida de blanco intencional o cuadrícula pintada. No eliminar semitransparencia legítima de acuarela, pelo o antialias.
6. Exportar a formato con alfa si se requiere; verificar el archivo exportado y conservar el original. Si no se puede inspeccionar alfa, marcar pendiente.

Consultar [inspección raster y alfa](references/raster-review.md).

## Herramientas opcionales
Si está disponible la copia completa del proyecto, ejecutar `python -m tools.image_inspector archivo.png` y `python -m tools.alpha_checker archivo.png`. Revisar visualmente los candidatos; los indicadores de alfa no demuestran ausencia de halos. Si no hay herramientas, registrar verificaciones no realizadas.

## Aceptación
Fondo realmente transparente cuando sea requerido, sujeto íntegro, blancos internos preservados, sin halos visibles conocidos y resolución informada. Las métricas automáticas son indicios, no sustituyen revisión visual.

