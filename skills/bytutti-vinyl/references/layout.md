# Rendimiento rectangular conservador

## Entradas
Ancho útil W, largo disponible L, márgenes de inicio y final m1/m2, ancho de pieza w, alto h, separación g, cantidad N. Todos en la misma unidad. Excluir márgenes laterales de W antes de calcular. Validar dimensiones positivas, g no negativo y área útil suficiente.

## Cálculo
- Columnas = floor((W + g) / (w + g)).
- Filas por segmento = floor((L - m1 - m2 + g) / (h + g)).
- Capacidad = columnas × filas (si ambos son positivos).
- Filas para N = ceil(N / columnas).
- Largo requerido = m1 + m2 + filas × h + (filas - 1) × g.
- Comparar 90° solo si orientación permitida. No asumir que un patrón mixto cabe sin verificar su plano.
- Redondear compra a incrementos reales del proveedor, conservando distinción entre consumo, reserva y sobrante.

Ejemplo ficticio: W=48 cm, w=20 cm, h=22 cm, g=1 cm, m1=m2=1 cm. En L=100 cm caben 2 columnas y 4 filas: 8 diseños. Para N=17, se requieren 9 filas y 208 cm de largo (sin reserva adicional). Si se compra por múltiplos de 0.5 m, redondear a 2.5 m. La orientación de 90° también debe analizarse si se permite: 2 columnas y 5 filas cabrían en un tramo sin separación ni márgenes, pero con los márgenes y separación indicados caben 4 filas por tramo. Comparar sobre el largo total, no asumir múltiplos de 1 m independientes.

El cálculo rectangular no garantiza un óptimo de anidado real. La forma libre y mezclas de orientación requieren verificación geométrica.
