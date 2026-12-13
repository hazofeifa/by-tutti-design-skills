---
name: bytutti-production-costs
description: "Calcula costos de productos personalizados, lotes, materiales, desperdicio, mano de obra, recargo y margen para cotizaciones de impresión, vinil, láser o packaging. Usar al estimar consumo, costos unitarios, rentabilidad o precio de venta. Activar ante cuánto cobrar, costo de material, mano de obra, presupuesto, recargo o precio de venta de productos personalizados."
---

# production-costs

## Entradas
Cantidad, moneda común, precios de insumos y empaque, consumo real o estimado, unidades de compra, sobrante reutilizable, desperdicio, tiempos y mano de obra, costos indirectos aplicables, impuestos/comisiones si corresponden y método de fijación de precio. No asumir precios, porcentajes ni impuestos del negocio.

## Flujo
Distinguir rendimiento de material (cuántas piezas caben, longitud requerida) de una cotización de venta. No exigir precios, mano de obra o recargo para un cálculo exclusivamente geométrico; si luego se pide cotizar, integrar esos costos.

No activar generación para una cotización pura; incluir mano de obra e indirectos y distinguir margen de recargo.

1. Calcular consumo por técnica con medidas útiles, separación y rendimiento comprables; distinguir material comprado, usado, reserva, desperdicio y sobrante reutilizable. Si un sobrante se aprovecha posteriormente, separar flujo de caja y criterio de asignación de costo.
2. Incluir producto base, transporte atribuible, insumos por color y empaque, consumibles, mano de obra y gastos indirectos. Evitar duplicar un componente ya incluido; incluir mano de obra aunque la realice el propietario si corresponde al método de costos.
3. Separar costo del lote C, costo unitario c=C/n, recargo m sobre costo y precio objetivo c×(1+m). Si se pide margen sobre venta g, precio objetivo c/(1-g), con 0≤g<1, no confundir ambos porcentajes.
4. Redondear de acuerdo con moneda y política comercial. Calcular ingresos, ganancia estimada antes de costos no registrados, recargo y margen efectivos con el precio real propuesto. Si existen impuestos/comisiones, incluirlos según criterios confirmados; no afirmar utilidad neta sin todos los costos.
5. Presentar escenarios y sensibilidad al desperdicio, mano de obra o precio de material. Informar qué valores son reales, estimados o pendientes.
6. Si está disponible el repositorio, usar `python -m tools.material_optimizer --help` para rectangular y `python -m tools.cost_calculator --help` para totales con recargo. El calculador usa dos decimales y no calcula impuestos/comisiones automáticamente; para objetivo de margen usar la fórmula anterior. Consultar [plantilla de costos](references/cost-sheet.md).
7. Mantener costos, precios de proveedores y márgenes reales privados, salvo autorización expresa para compartirlos. Utilizar ejemplos ficticios en documentación pública.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Supuestos transparentes, unidades y moneda coherentes, trabajo remunerado contemplado, consumo y compra diferenciados, recargo/margen sin confusión, cálculos comprobados y costos pendientes declarados. No presentar un estimado como cotización definitiva sin requisitos confirmados.
