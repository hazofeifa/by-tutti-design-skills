---
name: bytutti-pattern-design
description: "Diseña patrones decorativos, fondos repetitivos, motivos distribuidos y mosaicos sin costuras. Usar al crear patrones de elementos pequeños, estampados completos, composiciones repetidas, motivos botánicos o tiles editables. Activar ante fondo de cositas, huellitas, corazones, motivos repetidos, estampado de elementos o patrón continuo."
---

# pattern-design

## Entradas
Tema, estilo, motivos autorizados, paleta, superficie y tamaño final, destino de impresión, proporción y si se requiere composición finita o repetición sin juntas. Definir escala de motivos y tamaño de tile si aplica.

## Flujo
Distinguir patrón continuo de decoración dispersa; compartir distribución con diseño creativo e impresión.

1. Clasificar: distribución decorativa finita (respetar límites del arte) o tile repetible (debe conectar sus bordes al repetirse). No generar un tile si solo se pide una composición.
2. Definir jerarquía de motivos principales, secundarios y relleno; balancear espacios, rotaciones y tamaños. Evitar repetición mecánica, exceso de adornos, agrupaciones involuntarias y trazos demasiado pequeños para la técnica.
3. Seleccionar repetición recta, alterna/desplazada, espejada o dirección fija de acuerdo con el brief; confirmar orientación si existe texto, vetas o figuras direccionales.
4. En repetición sin juntas, duplicar los elementos que atraviesen un borde con desplazamiento exacto del ancho o alto de la unidad, incluyendo esquinas. Para raster, respetar dimensiones enteras del tile; para vector, usar geometría y recorte editables.
5. Componer una vista repetida 3 × 3 y revisar juntas verticales, horizontales y esquinas al tamaño real. Comparar densidad y continuidad; no exigir que las columnas de píxeles opuestas sean idénticas, pues continuidad visual no equivale a identidad de borde. Si no se puede crear la vista, declarar repetición no verificada.
6. Si se incluye nombre o imagen focal en una composición finita, generar el patrón como apoyo, preservar lectura y evitar que los adornos compitan con el protagonista. Mantener fondo transparente cuando corresponda.
7. Entregar unidad repetible y vista de muestra por separado cuando se soliciten; para producción, aplicar print-ready y quality-control.

Consultar [prueba de repetición](references/repeat-check.md).

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Motivos coherentes, escala reproducible, distribución equilibrada, orientación correcta y juntas revisadas si se pidió repetición sin costuras. Archivo tile separado del mockup; no afirmar seamless sin verificar.
