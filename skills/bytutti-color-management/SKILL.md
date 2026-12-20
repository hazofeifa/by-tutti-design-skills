---
name: bytutti-color-management
description: "Gestiona paletas, perfiles de color, RGB y CMYK, diferencias de reproducción, colores de marca y preparación cromática para impresión o pantalla. Usar al solicitar coincidencia de color, perfiles ICC, conversiones, colores de sustrato o pruebas cromáticas. Activar ante cambio de color, paleta, contraste, ICC, color del material o preparación cromática para impresión."
---

# color-management

## Entradas
Paleta aprobada o referencia autorizada, valores con su espacio de color, destino digital o físico, sustrato, técnica y requisitos del proveedor. Si se requiere coincidencia, confirmar perfil de origen, perfil de salida, condiciones de observación y tolerancia acordada.

## Flujo
Si es una revisión, conservar los demás colores y elementos; no prometer color físico exacto.

1. Distinguir el color digital de referencia, apariencia en pantalla y reproducción física. Identificar si hay perfil ICC incrustado; no interpretar valores RGB/CMYK sin su espacio cuando la precisión lo requiera.
2. Evaluar armonía, contraste y legibilidad con el fondo real. Considerar sustrato blanco, coloreado, transparente, metalizado o absorbente; no inventar el efecto de tinta blanca, barniz o acabados.
3. Para cambios de perfil distinguir asignar (interpretar números existentes) de convertir (transformar números preservando apariencia dentro de límites). No asignar un perfil desconocido ni convertir a CMYK de forma universal.
4. Usar perfil de destino e instrucciones del proveedor cuando se conozcan; respetar opciones del RIP/controlador y evitar doble gestión de color. Mantener maestro con perfil identificado cuando sea viable y exportar una copia.
5. Si las herramientas permiten prueba en pantalla con perfil correcto, identificarla como simulación. Píxeles fuera de gama, iluminación, tinta, material y pantalla pueden variar. No prometer equivalencia exacta ni valores medidos sin medición.
6. Para pedidos sensibles al color, solicitar una prueba sobre material real y acordar criterio de aceptación; si hay mediciones, registrar método, iluminante y tolerancia especificada, sin inventar una tolerancia universal.
7. Registrar espacio de origen/destino, perfiles conocidos, conversiones reales, requisitos pendientes y aprobación.

Consultar [registro cromático](references/color-record.md). Motor local v2.16: `bytutti color inspect archivo.png`; `bytutti color assign original.png asignado.png --destination sRGB` conserva números; `bytutti color convert original.png convertido.tif --destination destino.icc` transforma mediante LittleCMS. Si falta ICC de origen, exigir `--source-profile origen.icc` explícito. No mezclar origen incrustado y explícito. PNG admite RGB/RGBA; CMYK/LAB requieren TIFF. Se conserva alfa RGB; no descartar alfa para CMYK/LAB. Perfil y modo deben coincidir; no asumir CMYK universal ni aprobar color físico. El coordinador admite motor `color` en `operations`, con perfiles locales y `--run --process`. La revisión de prueba física permanece pendiente.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Paleta fiel al brief, contraste adecuado, perfiles y conversiones trazables cuando correspondan; incertidumbres y pruebas físicas indicadas. No garantizar una coincidencia de color sin evidencia adecuada.
