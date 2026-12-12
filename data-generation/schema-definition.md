# Definición del esquema y entendimiento de tablas

El enunciado sugiere las siguientes tablas para la BD de origen desde la que partiré:

- OPE_CONDUCTORES   | "OPERACIÓN CONDUCTORES" (?)   | 500 registros
- CLI_REMITENTES    | "CLIENTES REMITENTES" (?)     | 200 registros
- GEO_ZONAS         | "GEOGRAFÍA ZONAS" (?)         | 300 registros
- TMS_ENVIOS        | "TRANS MANAG SYS ENVIOS" (?)  | 2'000.000 registros
- GPS_RUTAS         | "GLOB POS SYS RUTAS" (?)      | 100.000 registros
- CAL_DESTINATARIOS | "CALIFIC. DESTINATATIOS" (?)  | 300.000 registros
- DIR_NOVEDADES     | "DIRECCIONES NOVEDADES" (?)   | 150.000 registros


## OPE_CONDUCTORES
Almacena información básica de los conductores que hacen las entregas.
Almacena documento de identidad enmascarado.

## CLI_REMITENTES 
Almacena información básica de los clientes que hacen los envíos.

## GEO_ZONAS
Almacena información de las zonas a las que se tiene alcance.
Almacena coordenadas del centro de la zona.
Se relaciona cada registro con una ciudad identificada por ID.

## TMS_ENVIOS
Almacena la información de envíos realizados por clientes a una zona, con un conductor asignado e información del artículo enviado.
Se relaciona con OPE_CONDUCTORES.
Se relaciona con CLI_REMITENTES.
Se relaciona con GEO_ZONAS.

## GPS_RUTAS
Almacena información de las rutas planeadas y realizadas por conductores.
Se relaciona con OPE_CONDUCTORES.

## CAL_DESTINATARIOS
Almacena la puntuación asignada por el destinatario para el servicio de envío.
Se relaciona con TMS_ENVIOS.

## DIR_NOVEDADES 
Almacena novededades registradas por asesores para los envios (?).
Se relaciona con TMS_ENVIOS.
