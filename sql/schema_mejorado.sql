-- schema_mejorado.sql
DROP TABLE IF EXISTS Personal;
DROP TABLE IF EXISTS Escalas_Salariales;
DROP TABLE IF EXISTS Liquidaciones;
DROP TABLE IF EXISTS Retenciones;
DROP TABLE IF EXISTS Decretos;
DROP TABLE IF EXISTS Retencion_Liquidaciones;
DROP TABLE IF EXISTS Decreto_Liquidaciones;
DROP TABLE IF EXISTS Descuentos_Particulares;
DROP TABLE IF EXISTS Titulos;
DROP TABLE IF EXISTS Conceptos_Salariales;  -- 🆕 NUEVA TABLA
DROP TABLE IF EXISTS Concepto_Liquidacion;  -- 🆕 NUEVA TABLA

-- Tabla de Títulos (ya existe)
CREATE TABLE Titulos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL UNIQUE,
    porcentaje REAL NOT NULL
);

-- Tabla de Escalas Salariales (ya existe)
CREATE TABLE Escalas_Salariales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jerarquia TEXT UNIQUE NOT NULL,
    asignacion_al_grado REAL NOT NULL,
    porcentaje_antiguedad REAL NOT NULL,
    fecha_vigencia DATE NOT NULL
);

-- 🆕 NUEVA: Tabla de Conceptos Salariales (todos los que mencionaste)
CREATE TABLE Conceptos_Salariales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    descripcion TEXT,
    tipo TEXT CHECK(tipo IN ('asignacion', 'bonificacion', 'adicional', 'decreto', 'titulo')),
    porcentaje REAL DEFAULT 0,
    codigo_normativo TEXT,  -- ej: '9/314', '9/315'
    decreto_referencia TEXT,
    fecha_vigencia DATE,
    activo BOOLEAN DEFAULT 1
);

-- Tabla Personal (modificada)
CREATE TABLE Personal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dni TEXT UNIQUE NOT NULL,
    apellido TEXT NOT NULL,
    nombre TEXT NOT NULL,
    legajo TEXT UNIQUE,
    fecha_ingreso DATE NOT NULL,
    id_escala_salarial INTEGER,
    jerarquia TEXT,
    fecha_baja DATE,
    id_titulo INTEGER,
    antiguedad INTEGER DEFAULT 0,
    basico REAL DEFAULT 0,
    FOREIGN KEY (id_escala_salarial) REFERENCES Escalas_Salariales(id),
    FOREIGN KEY (id_titulo) REFERENCES Titulos(id)
);

-- Tabla Liquidaciones (ampliada)
CREATE TABLE Liquidaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_liquidacion DATE DEFAULT CURRENT_DATE,
    id_personal INTEGER NOT NULL,
    periodo TEXT,  -- Formato: 'YYYY-MM'
    total_bruto REAL DEFAULT 0,
    total_retenciones REAL DEFAULT 0,
    total_neto REAL DEFAULT 0,
    FOREIGN KEY (id_personal) REFERENCES Personal(id)
);

-- 🆕 NUEVA: Tabla intermedia para conceptos de cada liquidación
CREATE TABLE Concepto_Liquidacion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_liquidacion INTEGER NOT NULL,
    id_concepto INTEGER NOT NULL,
    monto REAL NOT NULL,
    porcentaje_aplicado REAL,
    FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id),
    FOREIGN KEY (id_concepto) REFERENCES Conceptos_Salariales(id)
);

-- Otras tablas (ya existentes)
CREATE TABLE Retenciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    detalle TEXT NOT NULL,
    porcentaje REAL NOT NULL
);

CREATE TABLE Decretos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    detalle TEXT NOT NULL,
    porcentaje REAL NOT NULL
);

CREATE TABLE Retencion_Liquidaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_retencion INTEGER,
    id_liquidacion INTEGER,
    FOREIGN KEY (id_retencion) REFERENCES Retenciones(id),
    FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id)
);

CREATE TABLE Decreto_Liquidaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_decreto INTEGER,
    id_liquidacion INTEGER,
    FOREIGN KEY (id_decreto) REFERENCES Decretos(id),
    FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id)
);

CREATE TABLE Descuentos_Particulares (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    detalles TEXT NOT NULL,
    porcentaje REAL,
    monto REAL,
    id_personal INTEGER,
    FOREIGN KEY (id_personal) REFERENCES Personal(id)
);

-- 📥 INSERTAR DATOS INICIALES
-- Insertar títulos básicos
INSERT INTO Titulos (titulo, porcentaje) VALUES 
('Profesional', 15.0),
('Terciario 4 años', 12.0),
('Terciario 3 años', 9.0),
('Secundario', 5.0),
('Primario', 3.0);

-- Insertar conceptos salariales básicos (los que mencionaste)
INSERT INTO Conceptos_Salariales (codigo, nombre, descripcion, tipo, porcentaje, codigo_normativo, decreto_referencia) VALUES
('ASIG_GRADO', 'Asignación al Grado', 'Dcto N° 4/3 (SH) 75% (Enero 06´)', 'asignacion', 75.0, NULL, '4/3'),
('ESC_ANUAL', 'Escalafón por Año', 'Escalafon (2%) por Año de Serv.', 'bonificacion', 2.0, NULL, NULL),
('RIESGO_NOCT', 'Riesgo Nocturno', 'Riesgo Nocturno (10%)', 'bonificacion', 10.0, NULL, NULL),
('ADIC_9314', 'Adicional Rem. 9/314', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 5/3 cod. 9/314', 'adicional', NULL, '9/314', '4200/3'),
('ADIC_9315', 'Adicional Rem. 9/315', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 73/1 cod. 9/315', 'adicional', NULL, '9/315', '4200/3'),
('ADIC_9316', 'Adicional Rem. 9/316', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 73/2 cod. 9/316', 'adicional', NULL, '9/316', '4200/3'),
('TIT_PROF_15', 'Título Profesional', 'Titulo 15% Profesional', 'titulo', 15.0, NULL, NULL),
('ADIC_TIT_PROF_35', 'Adicional Título Prof.', 'Adic. Titulo 35,00% Dcto N° 1170/3 Art. 4° b)', 'adicional', 35.0, NULL, '1170/3');