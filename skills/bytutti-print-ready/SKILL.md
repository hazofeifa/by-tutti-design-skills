---
name: bytutti-print-ready
description: "Prepara y verifica artes finales para DTF textil, DTF UV, sublimación, vinil imprimible e impresión en papel. Usar ante solicitudes de archivos imprimibles, dimensiones físicas, PPP, sangrado, perfiles o transparencias. Activar ante listo para imprimir, alta resolución para producción, DTF, sublimación, PPP, área útil o fondo transparente para estampado."
---

# print-ready

## Entradas
Técnica, medidas finales del arte y área útil, resolución objetivo, sustrato, requisitos de proveedor, formato y fondo. Confirmar instrucciones de espejo, sangrado y color según el proceso; no universalizarlas.

## Flujo
Recibir arte y dimensiones, identificar técnica incierta y ejecutar comprobaciones disponibles antes de entregar.

1. Calcular dimensiones mínimas: ceil(cm / 2.54 × PPP), por eje. Calcular PPP efectivo con los píxeles nativos y las dimensiones finales. No confundir metadatos PPP con detalle real ni el PPP de imagen con resolución del dispositivo (DPI).
2. Comprobar proporción y decidir con el usuario si un cambio significativo requiere recorte, expansión o márgenes. No deformar.
3. Examinar resolución, transparencia, defectos de borde, legibilidad, perfil de color y detalles mínimos reproducibles según la técnica. Inspeccionar el archivo exportado, no únicamente una vista previa.
4. Para DTF y DTF UV, revisar alfa cuando corresponda y componentes blancos intencionales. Para sublimación, verificar sustrato, orientación y configuración del operador. Para papel, revisar sangrado y márgenes si aplica. Para vinil imprimible, verificar contornos y registro conforme al proveedor.
5. Exportar de acuerdo con el flujo real; si requiere color específico, perfil ICC, blanco de apoyo, espejo, sangrado o marcas, confirmar con quien produce. No prometer equivalencia de color sin prueba.
6. Registrar píxeles, tamaño, PPP efectivo, formato, alfa, comprobaciones, ajustes y pendientes. Remuestrear puede cambiar dimensiones, no prueba que aumentó el detalle.

Consultar [perfiles y cálculo de impresión](references/production.md).

## Herramientas opcionales
Para archivos con ICC usar `bytutti color inspect`; convertir con el perfil del proveedor mediante `bytutti color convert`, no con una conversión RGB/CMYK genérica. Revisar opciones del RIP para evitar doble gestión; una transformación ICC válida no reemplaza la prueba sobre el material real.

Para restauración local usar `bytutti restore original.png salida.png --remove-background --crop --width-px X --width-cm W`. Consultar `bytutti-image-restoration` para máscaras y halos. Registrar `effective_source_ppi` separado de `output_ppi`: un escalado no recupera detalle. Revisar alfa exportado, blancos intencionales y color; no implica aprobación física.

Si las herramientas del repositorio están disponibles, usar `python -m tools.print_calculator --width-cm W --height-cm H --ppi P --pixels X Y` y `python -m tools.image_inspector archivo.png --width-cm W --height-cm H --ppi P` con valores reales. Recordar que PPP efectivo no prueba detalle nativo ni aptitud física.

## Coordinación especializada
Para coincidencia cromática o perfiles, consultar bytutti-color-management. Para dimensiones útiles de superficies físicas o empaques, consultar bytutti-product-design o bytutti-packaging antes de calcular PPP.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Archivo inspeccionado, medidas y técnica coherentes, parámetros confirmados o pendientes identificados. No llamar arte final apto si hay defectos críticos, falta archivo real o quedan requisitos esenciales desconocidos.

