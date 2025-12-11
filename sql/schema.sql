-- ============= TABLA DE LIQUIDACIONES MEJORADA =============
CREATE TABLE IF NOT EXISTS Liquidaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_personal INTEGER NOT NULL,
    periodo TEXT NOT NULL,  -- Formato: YYYY-MM
    fecha_liquidacion DATE DEFAULT CURRENT_DATE,
    
    -- DATOS BASE
    basico REAL DEFAULT 0,
    asignacion_grado REAL DEFAULT 0,
    
    -- CONCEPTOS REMUNERATIVOS
    antiguedad REAL DEFAULT 0,
    riesgo_nocturno REAL DEFAULT 0,
    titulo REAL DEFAULT 0,
    adicional_titulo REAL DEFAULT 0,
    especializacion REAL DEFAULT 0,
    
    -- ADICIONALES POR DECRETOS
    adicional_9314 REAL DEFAULT 0,
    adicional_9315 REAL DEFAULT 0,
    adicional_9316 REAL DEFAULT 0,
    adicional_9313 REAL DEFAULT 0,
    
    -- DECRETOS ESPECÍFICOS
    decreto_4_3 REAL DEFAULT 0,
    decreto_1950_3 REAL DEFAULT 0,
    decreto_621_3 REAL DEFAULT 0,
    decreto_741_3 REAL DEFAULT 0,
    decreto_174_3 REAL DEFAULT 0,
    decreto_722_3 REAL DEFAULT 0,
    decreto_590_3 REAL DEFAULT 0,
    decreto_1458_3 REAL DEFAULT 0,
    adicional_2917_3 REAL DEFAULT 0,
    
    -- TOTALES
    total_haberes REAL DEFAULT 0,
    total_descuentos REAL DEFAULT 0,
    total_bruto REAL DEFAULT 0,
    total_neto REAL DEFAULT 0,
    
    -- ESTADO
    estado TEXT DEFAULT 'BORRADOR',  -- BORRADOR, CONFIRMADA, PAGADA, ANULADA
    observaciones TEXT,
    
    FOREIGN KEY (id_personal) REFERENCES Personal(id),
    UNIQUE(id_personal, periodo, estado != 'ANULADA')
);

-- ============= TABLA DE DETALLE DE LIQUIDACIÓN =============
CREATE TABLE IF NOT EXISTS Detalle_Liquidacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_liquidacion INTEGER NOT NULL,
    tipo TEXT CHECK(tipo IN ('HABER', 'DESCUENTO', 'BONIFICACION')) NOT NULL,
    codigo_concepto TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    cantidad INTEGER DEFAULT 1,
    valor_unitario REAL DEFAULT 0,
    porcentaje REAL DEFAULT 0,
    monto REAL NOT NULL,
    aplica_desde DATE,
    aplica_hasta DATE,
    observaciones TEXT,
    
    FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id) ON DELETE CASCADE
);

-- ============= TABLA DE CONFIGURACIÓN DE LIQUIDACIÓN =============
CREATE TABLE IF NOT EXISTS Config_Liquidacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    concepto TEXT UNIQUE NOT NULL,
    codigo TEXT UNIQUE NOT NULL,
    tipo TEXT CHECK(tipo IN ('BASE', 'PORCENTAJE', 'FIJO')) NOT NULL,
    porcentaje_base REAL DEFAULT 0,
    valor_fijo REAL DEFAULT 0,
    aplica_automatico BOOLEAN DEFAULT 1,
    orden_calculo INTEGER DEFAULT 99,
    formula TEXT,
    activo BOOLEAN DEFAULT 1
);

-- ============= INSERTAR CONFIGURACIÓN DE CONCEPTOS =============
INSERT OR REPLACE INTO Config_Liquidacion (concepto, codigo, tipo, porcentaje_base, aplica_automatico, orden_calculo) VALUES
-- CONCEPTOS BASE
('Asignación al Grado', 'ASIG_GRADO', 'BASE', 100.0, 1, 1),
('Escalafón por Antigüedad (2% por año)', 'ANTIGUEDAD', 'PORCENTAJE', 2.0, 1, 2),
('Riesgo Nocturno', 'RIESGO_NOCT', 'PORCENTAJE', 10.0, 0, 3), -- No aplica automático

-- TÍTULOS (seleccionar uno según el empleado)
('Título Profesional 15%', 'TIT_PROF_15', 'PORCENTAJE', 15.0, 0, 10),
('Adicional Título Profesional 35%', 'ADIC_TIT_PROF_35', 'PORCENTAJE', 35.0, 0, 11),
('Título Terciario 4 años 12%', 'TIT_TERC_4_12', 'PORCENTAJE', 12.0, 0, 12),
('Adicional Título Terciario 4 años 28%', 'ADIC_TIT_TERC_4_28', 'PORCENTAJE', 28.0, 0, 13),
('Título Terciario 3 años 9%', 'TIT_TERC_3_9', 'PORCENTAJE', 9.0, 0, 14),
('Adicional Título Terciario 3 años 11%', 'ADIC_TIT_TERC_3_11', 'PORCENTAJE', 11.0, 0, 15),
('Título Secundario 5%', 'TIT_SEC_5', 'PORCENTAJE', 5.0, 0, 16),
('Adicional Título Secundario 12.5%', 'ADIC_TIT_SEC_12_5', 'PORCENTAJE', 12.5, 0, 17),
('Capacitación Primario 3%', 'CAP_PRIM_3', 'PORCENTAJE', 3.0, 0, 18),
('Adicional Capacitación Primario 7%', 'ADIC_CAP_PRIM_7', 'PORCENTAJE', 7.0, 0, 19),

-- ADICIONALES REMUNERATIVOS
('Adicional Rem. 9/314', 'ADIC_9_314', 'FIJO', 0, 0, 20),
('Adicional Rem. 9/315', 'ADIC_9_315', 'FIJO', 0, 0, 21),
('Adicional Rem. 9/316', 'ADIC_9_316', 'FIJO', 0, 0, 22),
('Adicional Rem. 9/313', 'ADIC_9_313', 'FIJO', 0, 0, 23),

-- DECRETOS ESPECÍFICOS
('Decreto N° 4/3 75%', 'DCTO_4_3', 'PORCENTAJE', 75.0, 0, 30),
('Decreto N° 1950/3 20%', 'DCTO_1950_3', 'PORCENTAJE', 20.0, 0, 31),
('Decreto N° 621/3 40%', 'DCTO_621_3', 'PORCENTAJE', 40.0, 0, 32),

-- ESPECIALIZACIONES
('Especialización Dcto 1170/3', 'ESP_1170_3', 'FIJO', 0, 0, 40),

-- DESCUENTOS
('Aporte Jubilatorio (11%)', 'APORTE_JUB', 'PORCENTAJE', 11.0, 1, 90),
('Obra Social (3%)', 'OBRA_SOC', 'PORCENTAJE', 3.0, 1, 91),
('Aporte Sindical (2.5%)', 'SINDICAL', 'PORCENTAJE', 2.5, 0, 92);

-- ============= TABLA DE RECIBOS =============
CREATE TABLE IF NOT EXISTS Recibos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_liquidacion INTEGER NOT NULL,
    numero_recibo TEXT UNIQUE NOT NULL,
    fecha_emision DATE DEFAULT CURRENT_DATE,
    lugar_emision TEXT DEFAULT 'SAN LUIS, ARGENTINA',
    formato TEXT DEFAULT 'PDF',
    ruta_archivo TEXT,
    hash_verificacion TEXT,
    
    FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id),
    UNIQUE(id_liquidacion)
);