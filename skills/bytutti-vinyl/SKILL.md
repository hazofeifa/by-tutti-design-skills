---
name: bytutti-vinyl
description: "Diseña y planifica corte de vinil textil o adhesivo; calcula rendimiento por hoja o rollo, depilado, capas y consumo. Usar para estimar material, distribuir piezas, dimensionar estampados o cotizar corte. Activar ante vinil escarchado, rollo, depilado, cantidad de diseños por metro, rendimiento o corte."
---

# vinyl

## Entradas
Tipo de vinil, cantidad, dimensiones del diseño por color, ancho útil de corte, largo disponible, márgenes laterales y extremos, separación, orientación permitida y tamaño de venta. Distinguir ancho nominal de ancho utilizable.

## Flujo
Derivar medidas a diseño de producto y consumo a costos; no inferir ancho del rollo o márgenes.

1. Preparar geometría de corte por color y capa. Revisar trazos mínimos, uniones, piezas sueltas, depilado y registro. Confirmar espejo según tipo de material y flujo.
2. Usar un esquema de rectángulos envolventes como estimación conservadora; no dividir el área total para afirmar cuántas piezas caben. Para piezas iguales, calcular columnas y filas enteras, usando dimensiones netas y separación.
3. Comparar orientación 0° y 90° solo si se permite; conservar orientación del acabado, fibra o patrón. Si se mezclan orientaciones, validar con un plano real sin solapes.
4. Calcular largo requerido para el pedido completo, incluyendo margen de prueba, errores y múltiplos de compra; diferenciar área utilizada, sobrante reutilizable y material comprado. Si hay varios colores, calcular cada uno por separado.
5. Si se calcula precio, separar materiales, consumibles, mano de obra, gastos indirectos aplicables y recargo configurable. No confundir recargo con margen sobre venta.
6. Confirmar temperatura, presión y tiempo con instrucciones del fabricante y prueba de material; no dar valores universales.

Consultar [cálculo rectangular de rendimiento](references/layout.md).

## Herramientas opcionales
Para siluetas de corte locales: `bytutti vectorize original.png corte.svg --width-mm 100 --mode dark`. Umbral configurable con `--threshold`; alfa con `--mode alpha`. Optimizar polígonos con `bytutti svg-optimize corte.svg optimizado.svg`. Conserva originales; no separa colores ni calcula líneas centrales, depilado o compensaciones. Revisar huecos, islas y tamaño mínimo en el programa de corte antes de producir.

Para rectángulos envolventes, ejecutar `python -m tools.material_optimizer --help` y suministrar dimensiones, márgenes, cantidad y rotación permitida. Para costos, usar `python -m tools.cost_calculator --help`. El optimizador no prueba anidado libre ni calcula reserva automática; declarar suposiciones.

## Coordinación especializada
Cuando el objetivo sea cotizar, coordinar con bytutti-production-costs. Para determinar tamaño físico del estampado, consultar bytutti-product-design.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Cantidad de piezas físicamente realizable en el ancho útil, márgenes y separación explícitos, orientación consistente, consumo y compra diferenciados, costos identificados como estimados cuando corresponda.

