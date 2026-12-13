---
name: bytutti-brand-catalog
description: "Mantiene identidad de marca y crea catálogos, piezas comerciales y diseños publicitarios consistentes. Usar cuando se pida respetar un logotipo, comparar variantes, organizar fichas, maquetar catálogos o crear material editable. Activar ante catálogo, identidad, logotipo, variantes, ficha comercial o coherencia visual de una colección."
---

# brand-catalog

## Entradas
Guía de marca autorizada, logo original, paleta, fuentes, formatos, fotografías, catálogos fuente, nombres y variantes verificadas. Definir qué campos se publicarán y cuáles son internos.

## Flujo
No inventar variantes, precios ni logos. Transferir a tipografía y producto cuando corresponda.

1. Conservar símbolos, tipografía y proporciones del logo. Si no hay original, no inventar un sustituto; solicitarlo si es esencial y continuar con composición provisional.
2. Fijar retícula, formato, márgenes, tamaños tipográficos, tratamiento de fotos y etiquetas. Respetar campos solicitados; evitar precios, proveedores, SKU o información privada cuando no correspondan.
3. Elaborar una matriz de variantes comparando fuentes (producto, capacidad, color, acabado, medidas). Deduplicar solo equivalencias comprobadas; conservar variantes reales. Marcar discrepancias sin inventar.
4. Mantener fotografías y proporciones reales. Aplicar cambios de entorno sin rediseñar el producto; coordinar con mockups cuando haga falta.
5. Crear editable si se pide y la herramienta existe. Verificar que texto y elementos sean editables cuando corresponda; no confundir una imagen plana con editable.
6. Revisar consistencia página a página, nombres exactos, legibilidad, márgenes y ausencia de datos internos no autorizados.

## Coordinación especializada
Usar bytutti-typography para sistemas tipográficos y bytutti-color-management para colores de marca dependientes de salida. Derivar empaques a bytutti-packaging si corresponde.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Identidad original preservada, inventario de variantes rastreable, diseño coherente, datos exactos y formato solicitado. No inventar colores, capacidades, SKU, logos o características comerciales.


## Sistema de identidad reutilizable
Para colecciones nuevas, definir paleta por roles, jerarquía tipográfica, ritmo, alineación y reglas de composición. Consultar `bytutti identity list`, validar un perfil local con `bytutti identity validate PERFIL` y revisar declaraciones de páginas con `bytutti identity audit PERFIL COLECCION`. No inferir que el arte coincide a partir de declaraciones; verificar productos, variantes, nombres y legibilidad reales. Los perfiles públicos son propuestas genéricas, no colores oficiales. Mantener perfiles y activos privados fuera de repositorios públicos.
