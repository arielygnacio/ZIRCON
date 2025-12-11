-- ============= TABLAS PRINCIPALES =============

-- ESCALAS SALARIALES
CREATE TABLE IF NOT EXISTS Escalas_Salariales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jerarquia TEXT UNIQUE NOT NULL,
    asignacion_al_grado REAL NOT NULL,
    indice_coeficiente REAL NOT NULL,
    fecha_vigencia DATE DEFAULT CURRENT_DATE
);

-- CONCEPTOS SALARIALES
CREATE TABLE IF NOT EXISTS Conceptos_Salariales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT UNIQUE NOT NULL,
    nombre_corto TEXT NOT NULL,
    nombre_largo TEXT NOT NULL,
    tipo TEXT CHECK(tipo IN ('asignacion', 'bonificacion', 'decreto', 'adicional', 'titulo', 'especial')),
    porcentaje REAL DEFAULT 0,
    codigo_normativo TEXT,
    decreto_referencia TEXT,
    aplica_automatico BOOLEAN DEFAULT 0,
    orden_calculo INTEGER DEFAULT 99
);

-- VALORES POR JERARQUÍA
CREATE TABLE IF NOT EXISTS Valores_Jerarquia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_escala INTEGER NOT NULL,
    id_concepto INTEGER NOT NULL,
    valor_real REAL,
    porcentaje_aplicado REAL,
    FOREIGN KEY (id_escala) REFERENCES Escalas_Salariales(id),
    FOREIGN KEY (id_concepto) REFERENCES Conceptos_Salariales(id),
    UNIQUE(id_escala, id_concepto)
);

-- PERSONAL
CREATE TABLE IF NOT EXISTS Personal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    legajo TEXT UNIQUE,
    documento TEXT UNIQUE NOT NULL,
    cuil TEXT,
    apellido TEXT NOT NULL,
    nombres TEXT NOT NULL,
    id_escala_salarial INTEGER,
    jerarquia TEXT NOT NULL,
    fecha_ingreso DATE,
    fecha_nacimiento DATE,
    antiguedad INTEGER DEFAULT 0,
    destino TEXT,
    funcion TEXT,
    horario TEXT,
    genero TEXT,
    fecha_baja DATE,
    FOREIGN KEY (id_escala_salarial) REFERENCES Escalas_Salariales(id)
);

-- LIQUIDACIONES
CREATE TABLE IF NOT EXISTS Liquidaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_personal INTEGER NOT NULL,
    periodo TEXT NOT NULL,
    fecha_liquidacion DATE DEFAULT CURRENT_DATE,
    total_bruto REAL DEFAULT 0,
    total_descuentos REAL DEFAULT 0,
    total_neto REAL DEFAULT 0,
    FOREIGN KEY (id_personal) REFERENCES Personal(id),
    UNIQUE(id_personal, periodo)
);

-- DETALLE LIQUIDACION
CREATE TABLE IF NOT EXISTS Detalle_Liquidacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_liquidacion INTEGER NOT NULL,
    id_concepto INTEGER NOT NULL,
    descripcion TEXT NOT NULL,
    monto REAL NOT NULL,
    porcentaje_aplicado REAL,
    tipo TEXT CHECK(tipo IN ('haber', 'descuento')),
    FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id),
    FOREIGN KEY (id_concepto) REFERENCES Conceptos_Salariales(id)
);

-- ============= DATOS INICIALES =============

-- Insertar conceptos salariales
INSERT OR IGNORE INTO Conceptos_Salariales (codigo, nombre_corto, nombre_largo, tipo, porcentaje, decreto_referencia) VALUES
('ASIG_BASE', 'Asignación Base', 'Asigancion al Grado', 'asignacion', 100.0, NULL),
('ESC_2P_ANUAL', 'Escalafón 2%', 'Escalafon (2%) por Año de Serv.', 'bonificacion', 2.0, NULL),
('RIESGO_10P', 'Riesgo Nocturno', 'Riesgo Nocturno (10%)', 'bonificacion', 10.0, NULL),
('DCTO_4_3_75P', 'Dcto 4/3 75%', 'Dcto N° 4/3 (SH) 75% (Enero 06´)', 'decreto', 75.0, '4/3'),
('DCTO_1950_3_20P', 'Dcto 1950/3 20%', 'Dcto N° 1950/3 (20%)  (Julio 05´)', 'decreto', 20.0, '1950/3'),
('DCTO_621_3_40P', 'Dcto 621/3 40%', 'Dcto N° 621/3 Art. 1° y 2° (40%) (Julio 12´) y Dcto 1217/3 JPOL', 'decreto', 40.0, '621/3'),
('DCTO_741_3', 'Dcto 741/3', 'Dcto N° 741/3 (Marzo 06´)', 'decreto', NULL, '741/3'),
('DCTO_174_3', 'Dcto 174/3', 'Dcto N° 174/3 (Febrero 07´)', 'decreto', NULL, '174/3'),
('ADIC_2917_3', 'Adic. Rem. 2917/3', 'Adic. Rem. (Dcto N° 2917/3) Rec. De Serv.', 'adicional', NULL, '2917/3'),
('ADIC_9_314', 'Adic. Rem. 9/314', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 5/3 cod. 9/314', 'adicional', NULL, '4200/3'),
('ADIC_9_315', 'Adic. Rem. 9/315', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 73/1 cod. 9/315', 'adicional', NULL, '4200/3'),
('ADIC_9_316', 'Adic. Rem. 9/316', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 73/2 cod. 9/316', 'adicional', NULL, '4200/3'),
('ADIC_9_313', 'Adic. Rem. 9/313', 'Adic. Rem. (Dcto N° 4281/3) ART N° 1 inc. b) cod. 9/313', 'adicional', NULL, '4281/3'),
('TIT_PROF_15P', 'Título Prof. 15%', 'Titulo 15 % Profesional', 'titulo', 15.0, NULL),
('ADIC_TIT_PROF_35P', 'Adic. Título Prof. 35%', 'Adic. Titulo 35,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 35.0, '1170/3'),
('TIT_TERC_4_12P', 'Título Ter.4a 12%', 'Titulo 12 % Terciario 4 años', 'titulo', 12.0, NULL),
('ADIC_TIT_TERC_4_28P', 'Adic. Título Ter.4a 28%', 'Adic. Titulo 28,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 28.0, '1170/3'),
('TIT_TERC_3_9P', 'Título Ter.3a 9%', 'Titulo 9% Terciario 3 años', 'titulo', 9.0, NULL),
('ADIC_TIT_TERC_3_11P', 'Adic. Título Ter.3a 11%', 'Adic. Titulo 11,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 11.0, '1170/3'),
('TIT_SEC_5P', 'Título Sec. 5%', 'Titulo 5% Secundario', 'titulo', 5.0, NULL),
('ADIC_TIT_SEC_12_5P', 'Adic. Título Sec. 12.5%', 'Adic. Titulo 12,50% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 12.5, '1170/3'),
('CAP_PRIM_3P', 'Capacitación Prim. 3%', 'Capacitacion 3% Primario', 'titulo', 3.0, NULL),
('ADIC_CAP_PRIM_7P', 'Adic. Capac. Prim. 7%', 'Adic. Titulo 7,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 7.0, '1170/3'),
('ESP_1170_3', 'Especialización', 'Especialización Dcto N° 1170/3 Art. 6° (Abril 16´)', 'especial', NULL, '1170/3'),
('DCTO_722_3', 'Dcto 722/3', 'Dcto N° 722/3 Art. 4° (Marzo 21´) AY2020 Dcto 619/2 - 9/256 - C9256', 'decreto', NULL, '722/3'),
('DCTO_590_3', 'Dcto 590/3', 'Dcto N° 590/3 Art. 3° (Marzo 24´)', 'decreto', NULL, '590/3'),
('DCTO_1458_3', 'Dcto 1458/3', 'Dcto N° 1458/3 (Mayo-Julio 24´)', 'decreto', NULL, '1458/3'),
('INDICE', 'Índice Coef.', 'INDICE (Tabla de Coeficientes)', 'especial', NULL, NULL);