---
name: bytutti-vector-laser
description: "Crea y revisa vectores editables para corte y grabado láser, SVG, ensambles de madera o acrílico, piezas con ranuras y formas conectadas. Usar al solicitar plantillas de corte, tolerancias, piezas, grabados o validación geométrica. Activar ante SVG, DXF, vector, corte láser, grabado, ranuras, ensamble o geometría de corte."
---

# vector-laser

## Entradas
Medida y unidad, material, espesor medido, herramienta, tipo de operación, juego o ajuste deseado, kerf de prueba, tipo de unión y formato. No asumir espesor nominal equivalente al real.

## Flujo
Coordinar tolerancias de material y revisar geometría; no entregar un raster incrustado como vector editable.

1. Definir documento en milímetros con escala coherente entre width/height y viewBox. Crear geometría editable y conservar una versión fuente.
2. Separar corte, marcado y grabado por capas o convenciones explícitas del flujo. Convertir texto a curvas para producción solo si corresponde; conservar el original editable.
3. Verificar contornos que deban estar cerrados, líneas duplicadas, autointersecciones, segmentos perdidos, elementos superpuestos, transformaciones, referencias externas e imágenes embebidas. Líneas de grabado abiertas pueden ser válidas.
4. Evaluar elementos unidos, puentes, puntos frágiles, orientación, ranuras y estabilidad física. Distinguir diseño visual de prueba estructural.
5. Usar kerf medido y tolerancia específica; evitar compensación doble entre SVG y controlador. No inventar velocidad, potencia ni parámetros de máquina. Seguir restricciones de seguridad del equipo/material; no cortar materiales desconocidos.
6. Exportar SVG o formato requerido, verificar escala, rutas y vista previa. Recomendar probeta o ensamble de muestra antes de fabricar lotes.

## Herramientas opcionales
Motor local: `bytutti vectorize original.png contorno.svg --width-mm 100 --mode dark --threshold 128`. Genera siluetas monocromas cerradas con huecos, no curvas suavizadas ni líneas centrales. `--mode alpha` usa transparencia. `bytutti svg-optimize original.svg optimizado.svg` elimina vértices exactamente colineales de polígonos/polilíneas, conserva curvas y duplicados y rechaza SVG activo o referenciado. Ambas salidas deben ser nuevas. Revisar escala, esquinas, islas, capas y kerf en el software de corte y realizar probeta. No implica aprobación de producción.

Ejecutar `python -m tools.svg_validator archivo.svg` cuando el repositorio esté disponible. Tratar hallazgos como advertencias estáticas; incluso NO_STATIC_FLAGS requiere inspección geométrica y de escala en el programa de corte.

## Coordinación especializada
Para cajas o empaques rígidos, complementar con bytutti-packaging y sus criterios de dimensiones y armado; para letras y monogramas, consultar bytutti-typography.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Geometría real editable, dimensiones verificables, operaciones diferenciadas, sin duplicados o contornos inválidos conocidos; ensamble y ajuste físico pendientes si no se ensayaron. No presentar un mockup como archivo de corte.

