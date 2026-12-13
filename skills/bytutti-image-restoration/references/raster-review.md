# Revisión raster

1. Registrar formato original, ancho y alto en píxeles, modo de color y si existe alfa o transparencia indexada.
2. Convertir a una vista RGBA para inspección cuando sea compatible; preservar el archivo original.
3. Examinar distribución de alfa: A=0 transparente, A=255 opaco, valores intermedios semitransparentes (en canal de 8 bits).
4. La presencia del canal alfa no demuestra fondo eliminado: un alfa completamente opaco o una cuadrícula pintada no cumplen el requisito de fondo transparente.
5. Componer una vista sobre blanco, negro y un tono parecido al sustrato; examinar bordes al 100% y tamaño real. Verificar detalles blancos internos y elementos finos contra el original.
6. Marcar posibles halos y residuos para revisión manual. No eliminar blancos ni transparencias intencionales por una regla de umbral global.
7. Revisar salida exportada. Si no existe acceso a píxeles, registrar NOT_CHECKED; si solo existe preview, no certificar transparencia.

## Casos difíciles
- Acuarela: preservar zonas de alfa suave que pertenecen al diseño.
- Pelo: conservar contorno natural sin franja de fondo.
- Diseño blanco para DTF: preservar el blanco interno y eliminar solo el fondo.
- Referencia de baja resolución: diferenciar remuestreo, restauración y reconstrucción.
