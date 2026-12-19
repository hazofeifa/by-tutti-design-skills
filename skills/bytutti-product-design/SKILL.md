---
name: bytutti-product-design
description: "Adapta diseños personalizados a productos físicos como tazas, vasos, botellas, textiles, cartucheras, llaveros y placas. Usar al definir zona imprimible, escala, orientación, curvatura, costuras, plantilla o colocación de un arte. Activar ante cosmetiquera, camisa, taza, botella, llavero, dimensiones o adaptación a una superficie."
---

# product-design

## Entradas
Para bandejas paramétricas de cartulina, el motor `bytutti packaging` usa medidas nominales de base y altura entre dobleces. La capacidad útil real depende del material y armado: confirmar holgura con el contenido y una probeta física antes de aprobar.

Fotografía o ficha autorizada, producto y variante exactos, dimensiones medidas, superficie útil real, técnica, orientación, plantilla del proveedor y elementos físicos que deben permanecer visibles. Distinguir tamaño externo del área de producción.

## Flujo
Dar área útil, orientación y restricciones de fabricación a especialistas; no inventar medidas.

1. Identificar geometría: plana, cilíndrica, cónica, irregular o textil deformable. Confirmar zona útil, costuras, asas, cremalleras, bordes, tapas, agujeros y tolerancias de máquina.
2. Si existe plantilla de producción verificada, usarla. Si no existe, medir el área útil; para cilindro ideal, estimar perímetro como π × diámetro medido, solo como punto de partida; no tratarlo como ancho útil sin márgenes y restricciones. No aplicar fórmula cilíndrica a formas cónicas o irregulares.
3. Definir posición del punto focal, cara frontal, dirección de lectura, área segura y límites; evitar cortes de nombres o detalles. Adaptar proporción sin deformar. Para objetos curvos, separar el arte plano de su representación en mockup.
4. Revisar escala y legibilidad en una prueba de papel a tamaño real o vista física equivalente. En textiles, no asumir que toda superficie plana es estampable; considerar costuras y método.
5. Derivar a print-ready, vector-laser, vinyl o packaging según técnica. Usar `python -m tools.print_calculator --help` para tamaño raster si está disponible.
6. Generar mockup solo si se solicita o ayuda a verificar posición; preservar variante y geometría. No inventar tamaños reales ni certificar un ajuste físico no probado.

Consultar [ficha de adaptación física](references/product-fit.md).

## Motor creativo v2.3
`tools.creative_engine fit` adapta el lienzo completo proporcionalmente al área útil y margen, sin recortar ni estirar, sin ampliar por defecto. Verificar si la composición queda físicamente pequeña; no confundir píxeles añadidos por relleno o interpolación con detalle nativo.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Producto y zona útil identificados, medidas y orientación justificadas, detalles protegidos, arte plano diferenciable de mockup y ajustes pendientes explícitos. Si faltan dimensiones esenciales, no declarar arte listo para producción.
