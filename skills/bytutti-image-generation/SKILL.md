---
name: bytutti-image-generation
description: "Genera, edita, extrae o reconstruye imágenes a partir de briefs y referencias autorizadas. Usar ante solicitudes de ilustración, variantes creativas, cambios puntuales, recortes o generación visual. Activar si piden hazme una imagen, saca ese dibujo, recrea, otra variante, cambia solo un detalle o edita la referencia."
---

# image-generation

## Entradas
Imagen original si existe, medida y relación de aspecto, destino, descripción de los elementos, texto literal, política de fondo, restricciones de estilo y zonas aprobadas.

## Flujo
Usar salida de dirección de arte; transferir a restauración si requiere alfa o limpieza y control de calidad antes de entregar.

1. Clasificar operación: creación libre, diseño con referencia, cambio localizado, extracción o reconstrucción. No presentar una recreación como extracción idéntica.
2. Describir con precisión sujeto, composición, estilo, trazo, color, escala, fondo, elementos prohibidos y salida. Usar la herramienta de imagen autorizada disponible; si no existe, no fingir haber generado.
3. En una modificación localizada, usar el original como referencia y delimitar el cambio. Mantener identidad del sujeto, composición, texto, proporción y demás elementos aprobados. Preferir edición localizada cuando sea viable.
4. Inspeccionar resultado frente a referencia, incluyendo detalles finos, extremidades, ojos, texto, bordes y fondo. Si el cambio afectó zonas protegidas, intentar corregir; si no es posible garantizar fidelidad, comunicarlo.
5. Separar tipografía editable y geometría vectorial cuando sea necesario. No convertir una imagen raster en «vector» mediante una incrustación.
6. Para impresión, transferir a image-restoration y print-ready según necesidad. Conservar originales y exportar una versión aparte.

## Herramientas opcionales
Para cambios puntuales con ambos archivos raster de igual tamaño, usar `python -m tools.design_compare original.png revised.png --allowed-box X0 Y0 X1 Y1` desde la raíz del repositorio si está disponible. Revisar cambios fuera de la zona autorizada; no confundir igualdad de píxeles con equivalencia visual o semántica.

## Revisión visual v2.2
Revisar artefactos visuales observables (anatomía, texto, bordes, geometría) sin atribuir autoría de IA por apariencia. Si se usa revisión multimodal, mantener referencias y elementos bloqueados; las sugerencias no sustituyen edición ni verificación del original.

## Motor creativo v2.3
El motor creativo genera prompts; el comando `generate` utiliza un proveedor opcional solo con consentimiento explícito. Una máscara orienta la edición pero no garantiza conservación; `merge` en candidatos raster de igual tamaño conserva los píxeles externos de la región y marca posibles costuras. Revisar también el interior. Consultar `docs/creative-engine.md`.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
El cambio solicitado es visible; no existen diferencias no autorizadas conocidas; texto verificable; proporción adecuada. Transparencia, resolución y fidelidad solo se afirman con comprobaciones reales. Una imagen generada no se considera automáticamente arte final.

