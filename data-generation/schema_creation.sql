CREATE TABLE OPE_CIUDADES (
    id_ciud VARCHAR(3) PRIMARY KEY,
    nomb_ciud VARCHAR(50) NOT NULL
);

CREATE TABLE TIPOS_CLIENTE (
    id_tipo_cliente VARCHAR(10) PRIMARY KEY,
    nomb_tipo_cliente VARCHAR(100) NOT NULL
);

CREATE TABLE TIPOS_ZONA (
    id_tipo_zona VARCHAR(10) PRIMARY KEY,
    nomb_tipo_zona VARCHAR(100) NOT NULL
);

CREATE TABLE TIPOS_DOCUMENTO (
    id_tipo_documento VARCHAR(10) PRIMARY KEY,
    nomb_tipo_documento VARCHAR(100) NOT NULL
);

CREATE TABLE TIPOS_VEHICULO (
    id_tipo_vehiculo VARCHAR(10) PRIMARY KEY,
    nomb_tipo_vehiculo VARCHAR(100) NOT NULL
);

CREATE TABLE TIPOS_PAQUETE (
    id_tipo_paquete VARCHAR(10) PRIMARY KEY,
    nomb_tipo_paquete VARCHAR(100) NOT NULL
);

CREATE TABLE ESTADOS_ENVIO (
    id_estado_envio VARCHAR(10) PRIMARY KEY,
    nomb_estado_envio VARCHAR(100) NOT NULL
);

CREATE TABLE MOTIVOS_FALLO (
    id_motivo_fallo VARCHAR(10) PRIMARY KEY,
    nomb_motivo_fallo VARCHAR(100) NOT NULL
);

CREATE TABLE CANALES_CALIFICACION (
    id_canal_calificacion VARCHAR(10) PRIMARY KEY,
    nomb_canal_calificacion VARCHAR(100) NOT NULL
);

CREATE TABLE TIPOS_NOVEDAD (
    id_tipo_novedad VARCHAR(18) PRIMARY KEY,
    nomb_tipo_novedad VARCHAR(100) NOT NULL
);

CREATE TABLE CLI_REMITENTES (
    id_remitente INTEGER PRIMARY KEY,
    razon_social VARCHAR(100) NOT NULL,
    sla_entrg_hrs SMALLINT NOT NULL CHECK (sla_entrg_hrs >= 0),
    penalidad_prc SMALLINT NOT NULL CHECK (penalidad_prc <= 100 AND penalidad_prc >= 0),
    activo BOOLEAN NOT NULL,

    tipo_cliente VARCHAR(10) NOT NULL,
    ciudad_principal VARCHAR(3) NOT NULL,

    CONSTRAINT fk_tipo_cliente
        FOREIGN KEY (tipo_cliente) REFERENCES TIPOS_CLIENTE (id_tipo_cliente),
    
    CONSTRAINT fk_ciudad_principal
        FOREIGN KEY (ciudad_principal) REFERENCES OPE_CIUDADES (id_ciud)
);

CREATE TABLE GEO_ZONAS (
    id_zona INTEGER PRIMARY KEY,
    nomb_zona TEXT NOT NULL,
    id_ciud VARCHAR(3) NULL,
    barrio_referencia TEXT NULL,
    latitud_centroide NUMERIC(9, 6) NOT NULL,
    longitud_centroide NUMERIC(9, 6) NOT NULL,
    nivel_trafico_prom SMALLINT NOT NULL CHECK (nivel_trafico_prom >= 1 AND nivel_trafico_prom <= 100),
    dist_bod_km NUMERIC(7, 2) NOT NULL CHECK (dist_bod_km >= 0),

    tipo_zona VARCHAR(10) NULL,

    CONSTRAINT fk_id_ciud
        FOREIGN KEY (id_ciud) REFERENCES OPE_CIUDADES (id_ciud),
    
    CONSTRAINT fk_tipo_zona
        FOREIGN KEY (tipo_zona) REFERENCES TIPOS_ZONA (id_tipo_zona)
);


CREATE TABLE OPE_CONDUCTORES (
    id_cond INTEGER PRIMARY KEY,
    nomb_cond VARCHAR(255) NOT NULL,
    apell_cond VARCHAR(255) NOT NULL,
    num_doc_hash_cond VARCHAR(11) NOT NULL CHECK (char_length(num_doc_hash_cond) >= 6),
    fec_ingreso_cond DATE NOT NULL,
    activo BOOLEAN NOT NULL,
    calif_prom_acum NUMERIC(10, 2),

    id_zona_asig INTEGER NULL,
    id_ciud_base VARCHAR(3) NULL,
    tip_doc_cond VARCHAR(10) NOT NULL, 
    tipo_vehi_cond VARCHAR(10) NULL,

    CONSTRAINT fk_zona_asig 
        FOREIGN KEY (id_zona_asig) REFERENCES GEO_ZONAS (id_zona),
    
    CONSTRAINT fk_ciudad_base 
        FOREIGN KEY (id_ciud_base) REFERENCES OPE_CIUDADES (id_ciud),

    CONSTRAINT fk_tipo_doc_cond
        FOREIGN KEY (tip_doc_cond) REFERENCES TIPOS_DOCUMENTO (id_tipo_documento),

    CONSTRAINT fk_tipo_vehi_cond
        FOREIGN KEY (tipo_vehi_cond) REFERENCES TIPOS_VEHICULO (id_tipo_vehiculo)
);

CREATE TABLE TMS_ENVIOS (
    id_env INTEGER PRIMARY KEY,
    peso_kg DECIMAL(6, 2) NOT NULL,
    fec_recep DATE NOT NULL,
    hra_recp TIME NOT NULL,
    fec_entrg_progm TIMESTAMPTZ NOT NULL,
    fec_intento1 DATE,
    hra_intento1 TIME,
    result_intento1 BOOLEAN,
    fec_intento2 DATE,
    hra_intento2 TIME,
    result_intento2 BOOLEAN,
    fec_entrg_real TIMESTAMPTZ,
    vlr_declarado INTEGER CHECK (vlr_declarado >= 0),
    
    id_remitente INTEGER NOT NULL,
    id_cond INTEGER NOT NULL,
    id_zona_dest INTEGER NOT NULL,
    tipo_paquet VARCHAR(10) NOT NULL,
    estado_final VARCHAR(10) NOT NULL,
    motivo_fall VARCHAR(10) NULL,

    CONSTRAINT fk_id_remitente
        FOREIGN KEY (id_remitente) REFERENCES CLI_REMITENTES (id_remitente),

    CONSTRAINT fk_id_cond
        FOREIGN KEY (id_cond) REFERENCES OPE_CONDUCTORES (id_cond),

    CONSTRAINT fk_id_zona_det
        FOREIGN KEY (id_zona_dest) REFERENCES GEO_ZONAS (id_zona),
    
    CONSTRAINT fk_tipo_paquet
        FOREIGN KEY (tipo_paquet) REFERENCES TIPOS_PAQUETE (id_tipo_paquete),

    CONSTRAINT fk_estado_final
        FOREIGN KEY (estado_final) REFERENCES ESTADOS_ENVIO (id_estado_envio),

    CONSTRAINT fk_motivo_fall
        FOREIGN KEY (motivo_fall) REFERENCES MOTIVOS_FALLO (id_motivo_fallo)
);


CREATE TABLE GPS_RUTAS (
    id_ruta INTEGER PRIMARY KEY,
    fec_ruta DATE NULL,
    hra_inic TIME NULL,
    hra_fin TIME NULL,
    km_recorridos DECIMAL(6, 2) NULL CHECK (km_recorridos >= 0),
    num_paradas_plan SMALLINT NULL,
    num_paradas_real SMALLINT NULL,
    desviacion_ruta_km DECIMAL(6, 2) NULL CHECK (desviacion_ruta_km >= 0),
    consumo_combustible DECIMAL(4, 1),
    
    id_cond INTEGER NULL,

    CONSTRAINT fk_id_cond
        FOREIGN KEY (id_cond) REFERENCES OPE_CONDUCTORES (id_cond)
);

CREATE TABLE CAL_DESTINATARIOS (
    id_calif INTEGER PRIMARY KEY,
    fec_calif TIMESTAMPTZ NOT NULL,
    punt_1_5 SMALLINT NOT NULL CHECK (punt_1_5 <= 5 AND punt_1_5 >= 1),
    comentario_txt TEXT NULL,

    id_env INTEGER NOT NULL,
    canal_calif VARCHAR(10),

    CONSTRAINT fk_id_env
        FOREIGN KEY (id_env) REFERENCES TMS_ENVIOS (id_env),

    CONSTRAINT fk_canal_calif
        FOREIGN KEY (canal_calif) REFERENCES CANALES_CALIFICACION (id_canal_calificacion)
);

CREATE TABLE DIR_NOVEDADES (
    id_noved INTEGER PRIMARY KEY,
    fec_noved TIMESTAMPTZ NOT NULL,
    desc_noved TEXT NULL,
    req_accion BOOLEAN NOT NULL,
    id_agente INTEGER NOT NULL, --prescindiré de esta tabla por ahora 

    id_env INTEGER NOT NULL,
    tip_noved VARCHAR(18) NOT NULL,

    CONSTRAINT fk_id_env
        FOREIGN KEY (id_env) REFERENCES TMS_ENVIOS (id_env),

    CONSTRAINT fk_tip_nov
        FOREIGN KEY (tip_noved) REFERENCES TIPOS_NOVEDAD (id_tipo_novedad)
);
