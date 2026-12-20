---
name: bytutti-image-restoration
description: "Restaura imágenes, elimina fondos y limpia bordes para personalización, DTF, sublimación y otros usos. Usar ante halos, cuadrículas falsas, recortes, baja resolución, máscaras o fondo transparente. Activar ante sin fondo, HD, quita fondo, se ve pixelado, borde blanco, halo o extraer elementos para imprimir."
---

# image-restoration

## Entradas
Original disponible, sujeto que debe conservarse, fondo a retirar, técnica y tamaño final. Mantener intacta una copia.

## Flujo
Usar restauración no destructiva; respetar blancos interiores y transferir a impresión si se requiere arte final.

1. Inspeccionar resolución nativa, modo de color, alfa, compresión y defectos visibles. Distinguir contenido blanco interno de fondo externo; no eliminar todo blanco indiscriminadamente.
2. Usar edición con máscara o herramienta apropiada para aislar el sujeto. Refinar bordes sin mutilar detalles finos; revisar pelo, trazos, extremos y cavidades.
3. Cuando el original tiene baja resolución, restaurar lo recuperable y declarar si hubo reconstrucción o remuestreo. No inventar precisión ni recuperar información inexistente.
4. Inspeccionar el resultado en fondos contrastantes claros y oscuros y al tamaño previsto. Examinar píxeles opacos, transparentes y semitransparentes si se dispone del archivo.
5. Examinar bordes para detectar halos claros u oscuros, contorno artificial, manchas, pérdida de blanco intencional o cuadrícula pintada. No eliminar semitransparencia legítima de acuarela, pelo o antialias.
6. Exportar a formato con alfa si se requiere; verificar el archivo exportado y conservar el original. Si no se puede inspeccionar alfa, marcar pendiente.

Consultar [inspección raster y alfa](references/raster-review.md).

## Herramientas opcionales
Si el archivo tiene ICC CMYK/LAB u otro espacio incompatible, convertir primero con `bytutti color convert` a un perfil RGB conocido. El motor de restauración no debe convertir canales genéricamente conservando un ICC incompatible. La conversión ICC y la limpieza de bordes son operaciones separadas.

Motor local v2.13: `bytutti restore original.png salida.png --remove-background --crop`. Conserva blancos encerrados por conectividad a bordes. Para regiones claras conectadas al exterior usar `--protect-mask mascara.png` (mismo tamaño, blanco protege). Limpieza optativa: `--halo-radius 1 --halo-strength 0.25`; reduce alfa y puede afectar detalles claros. `--width-px 2400 --width-cm 20` escala proporcionalmente e informa PPI de origen y salida separados. La salida debe ser un PNG nuevo. Máscara aplicada antes de recorte/escalado. No reconstruye detalle ni aprueba producción. Sin servicios externos.

Si está disponible la copia completa del proyecto, ejecutar `python -m tools.image_inspector archivo.png` y `python -m tools.alpha_checker archivo.png`. Revisar visualmente los candidatos; los indicadores de alfa no demuestran ausencia de halos. Si no hay herramientas, registrar verificaciones no realizadas.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Fondo realmente transparente cuando sea requerido, sujeto íntegro, blancos internos preservados, sin halos visibles conocidos y resolución informada. Las métricas automáticas son indicios, no sustituyen revisión visual.

