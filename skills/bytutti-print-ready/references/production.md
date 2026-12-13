# Perfiles de producción y resolución

## Fórmulas
- Píxeles mínimos por eje = techo(cm / 2.54 × PPP objetivo).
- PPP efectivo por eje = píxeles nativos / (cm / 2.54).
- Reportar ambos ejes si difieren; 300 PPP es una referencia frecuente, no una exigencia universal. Validar con el proveedor.
- 22 × 14 cm a 300 PPP: mínimo 2599 × 1654 px si se redondea hacia arriba.
- 20 × 12.5 cm a 300 PPP: mínimo 2363 × 1477 px.

Una imagen de 1200 × 800 px impresa a 20 × 13.333… cm tiene aproximadamente 152.4 PPP. Cambiar metadatos o interpolar no recupera detalle nativo.

## Perfiles
| Técnica | Revisar | Confirmar externamente |
|---|---|---|
| DTF textil | Alfa, contorno, detalle, dimensiones, color | RIP, blanco de apoyo, mínimos de trazo y separación, formato |
| DTF UV | Alfa, definición, escala y adhesión al sustrato previsto | Requisitos de blanco, barniz, transferencia y proveedor |
| Sublimación | Proporción, color y zona útil | Material compatible, espejo según flujo, perfil y parámetros |
| Papel | Margen seguro, resolución y extensión al borde | Sangrado, ICC, formato y marcas |
| Vinil imprimible | Arte, contorno y registro | Requisitos de corte y registro, material, perfil |

No imponer CMYK, RGB, espejo, sangrado ni perfil ICC universalmente. No prometer coincidencia exacta de color sin gestión de color y prueba. Cualquier dato técnico esencial no comprobado debe quedar pendiente.
