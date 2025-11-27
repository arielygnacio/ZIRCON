-- schema.sql
DROP TABLE IF EXISTS Personal;
DROP TABLE IF EXISTS Escalas_Salariales;
DROP TABLE IF EXISTS Liquidaciones;
DROP TABLE IF EXISTS Retenciones;
DROP TABLE IF EXISTS Decretos;
DROP TABLE IF EXISTS Retencion_Liquidaciones;
DROP TABLE IF EXISTS Decreto_Liquidaciones;
DROP TABLE IF EXISTS Descuentos_Particulares;
DROP TABLE IF EXISTS Titulos;

CREATE TABLE Titulos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL UNIQUE,
    porcentaje REAL NOT NULL
);

CREATE TABLE Escalas_Salariales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jerarquia TEXT UNIQUE NOT NULL,
    asignacion_al_grado REAL NOT NULL,
    porcentaje_antiguedad REAL NOT NULL,
    fecha_vigencia DATE NOT NULL
);

CREATE TABLE Personal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dni TEXT,
    apellido TEXT,
    nombre TEXT,
    legajo TEXT UNIQUE,
    fecha_ingreso DATE,
    id_escala_salarial INTEGER,
    fecha_baja DATE,
    titulo TEXT,
    porcentaje_titulo REAL,
    antiguedad INTEGER,
    jerarquia TEXT,  -- 🆕 NUEVA COLUMNA AGREGADA
    FOREIGN KEY (id_escala_salarial) REFERENCES Escalas_Salariales(id)
);

CREATE TABLE Liquidaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha_liquidacion DATE,
    id_personal INTEGER,
    asignacion_grado REAL,
    FOREIGN KEY (id_personal) REFERENCES Personal(id)
);

CREATE TABLE Retenciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    detalle TEXT,
    porcentaje REAL
);

CREATE TABLE Decretos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    detalle TEXT,
    porcentaje REAL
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
    detalles TEXT,
    porcentaje REAL,
    monto REAL,
    id_personal INTEGER,
    FOREIGN KEY (id_personal) REFERENCES Personal(id)
);