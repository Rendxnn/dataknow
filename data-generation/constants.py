class Constants:
    CIUDADES = [
        ["BOG", "BOGOTÁ"],
        ["CLO", "CALI"],
        ["BAQ", "BARRANQUILLA"],
        ["MDE", "MEDELLÍN"],
        ["BGA", "BUCARAMANGA"],
        ["PEI", "PEREIRA"],
        ["MZL", "MANIZALES"],
        ["CTG", "CARTAGENA"],
        ["SMR", "SANTA MARTA"],
        ["CUC", "CÚCUTA"],
    ]

    TIPOS_CLIENTES = [
        ["ECOMMERCE", "ECOMMERCE"],
        ["FARMA", "FARMACÉUTICO"],
        ["RETAIL", "RETAIL"],
        ["TELECOM", "TELECOMUNICACIONES"],
        ["OTRO", "OTRO"],
    ]

    TIPOS_ZONAS = [
        ["URB", "ZONA URBANA"],
        ["RUR", "ZONA RURAL"],
    ]

    TIPOS_DOCUMENTOS = [
        ["CC", "CÉDULA DE CIUDADANÍA"],
        ["CE", "CÉDULA DE EXTRANJERÍA"],
        ["PAS", "PASAPORTE"],
        ["TI", "TARJETA DE IDENTIDAD"],
    ]

    TIPOS_VEHICULOS = [
        ["MOTO", "MOTO"],
        ["BICI", "BICICLETA"],
        ["VAN", "VAN"],
        ["CAMION", "CAMIÓN"],
    ]

    TIPOS_PAQUETES = [
        ["DOCUMENTO", "DOCUMENTO"],
        ["PEQUENO", "PAQUETE PEQUEÑO"],
        ["MEDIANO", "PAQUETE MEDIANO"],
        ["GRANDE", "PAQUETE GRANDE"],
    ]

    ESTADOS_ENVIO = [
        ["PENDIENTE", "PENDIENTE"],
        ["EN_TRANS", "EN TRÁNSITO"],
        ["ENTREGADO", "ENTREGADO"],
        ["FALLIDO", "FALLIDO"],
        ["DEVUELTO", "DEVUELTO"],
    ]

    MOTIVOS_FALLO = [
        ["AUSENTE", "DESTINATARIO AUSENTE"],
        ["DIR_ERR", "DIRECCIÓN INCORRECTA"],
        ["ACCESO", "ZONA DE DIFÍCIL ACCESO"],
        ["RECHAZADO", "PAQUETE RECHAZADO"],
        ["OTRO", "OTRO"],
    ]

    CANALES_CALIFICACION = [
        ["APP", "APLICACIÓN"],
        ["WEB", "SITIO WEB"],
        ["WHATSAPP", "WHATSAPP"],
        ["SMS", "MENSAJE DE TEXTO"],
    ]

    TIPOS_NOVEDADES = [
        ["DIR_CORREGIDA", "DIRECCIÓN CORREGIDA"],
        ["REPROGRAMACION", "ENTREGA REPROGRAMADA"],
        ["CONTACTO", "CONTACTO CON EL DESTINATARIO"],
        ["DEV_SOLICITADA", "DEVOLUCIÓN SOLICITADA"],
        ["INCIDENCIA", "INCIDENCIA OPERATIVA"],
    ]

    VOLUMENES_MINIMOS = {
        "ope_conductores": 500,
        "cli_remitentes": 200,
        "geo_zonas": 300,
        "tms_envios": 2_000_000,
        "gps_rutas": 100_000,
        "cal_destinatarios": 300_000,
        "dir_novedades": 150_000,
    }

    TASA_FALLO_ENVIO = 0.143
    TASA_NULOS_NO_CRITICOS = 0.05

    PESOS_MOTIVOS_FALLO = {
        "AUSENTE": 41,
        "DIR_ERR": 27,
        "ACCESO": 18,
        "RECHAZADO": 9,
        "OTRO": 5,
    }
