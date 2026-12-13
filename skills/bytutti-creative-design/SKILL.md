---
name: bytutti-creative-design
description: "Diseña composiciones, ilustraciones, nombres personalizados, patrones y tipografía. Usar al plantear arte original, alternativas, paletas, jerarquía o ajustes de equilibrio visual. Activar ante hazme un diseño, otra opción, delicado, coqueto, armonioso o trazos delgados."
---

# creative-design

## Entradas
Brief, proporción física, público, tono, textos exactos, referencias y método de reproducción. Si el cliente impone un estilo, priorizarlo frente a preferencias genéricas.

## Flujo
Entregar composición a generación, tipografía y patrones según lo solicitado; no rediseñar si se pide solo una corrección.

1. Definir una idea visual central y un orden de lectura. Elegir un punto focal, apoyos y adornos; descartar lo que no aporta.
2. Trazar una estructura de alineación, márgenes seguros y espacio negativo. Equilibrar masas, contraste y ritmo sin distribuir adornos mecánicamente.
3. Elegir paleta según el sustrato y finalidad. Mantener legibilidad en el tamaño real; evitar contrastes insuficientes. No prometer que pantalla e impresión coincidirán.
4. Seleccionar tipografías con licencia adecuada para el uso. Revisar ortografía, acentos, ligaduras, kerning, espaciado y tamaño; considerar componer texto editable por separado si el generador lo deforma.
5. En ilustración, cuidar anatomía, coherencia de trazos, textura y escala. Usar líneas delicadas solo si la técnica puede reproducirlas. En patrones, combinar escalas, mantener ritmo y verificar continuidad si se requiere repetición sin juntas.
6. Si se piden alternativas, cambiar estructura, estilo o jerarquía, no solo color. Mantener constantes el brief y las características aprobadas.
7. Revisar a tamaño real y en miniatura; derivar a quality-control y al módulo de producción.

## Coordinación especializada
Derivar nombres, lettering y textos a bytutti-typography; una repetición sin juntas a bytutti-pattern-design; decisiones cromáticas dependientes del perfil o sustrato a bytutti-color-management.

## Revisión visual v2.2
Al revisar propuestas, usar criterios de jerarquía y coherencia y, si está disponible, `tools.visual_review` con perfiles delicado, catálogo limpio o gráfico marcado. Exigir dos composiciones genuinamente distintas, no solo cambio de colores; las direcciones textuales no equivalen a arte generado.

## Motor creativo v2.3
Usar las tres direcciones compositivas de `tools.creative_engine plan` como punto de partida: protagonista lateral, emblema central y campo decorativo. Adaptarlas al encargo, sin cambiar texto literal ni elementos bloqueados. No ofrecer variantes no solicitadas al hacer una edición puntual.

## Handoff coordinado
Si el agente entrega un paquete de orquestación, conservar el contexto común (texto exacto, elementos bloqueados, alcance permitido, medidas y restricciones). Consumir los resultados upstream pertinentes y entregar únicamente el resultado propio solicitado con evidencia o limitaciones explícitas. Si detectás un conflicto anterior, pedir corrección acotada sin modificar lo bloqueado. También funciona de forma independiente; no afirmar que se ejecutó una herramienta o revisión que no se realizó.

## Aceptación
Punto focal reconocible, texto correcto y legible, composición proporcionada, adornos intencionales y ninguna interferencia con costuras, cortes o zonas de seguridad. No imponer un estilo visual único a todos los clientes.

## Evaluación visual avanzada v2.7
Entregar candidatos nativos para revisión comparativa con la misma rúbrica y contrato. Corregir observaciones específicas sin alterar elementos aprobados; no confundir métricas con buen diseño. Control de calidad puede usar `bytutti critique` para registrar regresiones.

## Identidad y propuestas
En encargos nuevos con identidad o coherencia de colección, usar `bytutti identity plan BRIEF` para sugerir un perfil compatible, o un perfil local autorizado. Si la paleta viene explícita, no reemplazarla. Conservar texto, referencias, fondo, medidas y las propuestas realmente distintas. En ediciones puntuales, no aplicar una identidad nueva. Los perfiles son guía, no arte generado ni aprobación.
