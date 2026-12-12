# FASE 1

## Sector seleccionado: Escenario 4. Logística y cadena de suministro.

He seleccionado este sector ya que en el pasado tuve experiencia productiva con un cliente de logística, además, su lógica de negocio está cargada y siento que puede ser un buen desafío.

Leyendo el enunciado planeo:
- Crear la estructura de las tablas
- Definir claramente las reglas para la generación
- Usar Python para la generación inicial

Entiendo por ahora que la ingesta de datos nuevos entre ejecuciones queda a criterio, luego definiré una generación de ingesta diaria y actualización de datos para simular los cambios y nuevos envíos y rutas de cada día.

Veo muchos campos que implican tipos o enums, para ellos perdí un poco de tiempo pensando en hacerlo con tablas PARAMETROS Y TIPOS_PARAMETROS para compartir estructura del catálogo de enumerables y opciones fijas, sin embargo pensando en pasos futuros de la solución y necesidad de validaciones en diferentes capas de la lógica, decidí mejor proceder con la creación de tablas dedicadas para catálogo de tipos encontrados en la especificación. 





