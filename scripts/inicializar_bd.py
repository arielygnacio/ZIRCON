# inicializar_bd.py
import sqlite3
import pandas as pd
from datetime import datetime
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # folder sistema_liquidacion
DB_NAME = os.path.join(BASE_DIR, "liquidaciones.db")
SCHEMA_FILE = os.path.join(BASE_DIR, "sql", "schema.sql")
EXCEL_PERSONAL = os.path.join(BASE_DIR, "data", "Resumen Base.xlsx")
EXCEL_ESCALAS = os.path.join(BASE_DIR, "data", "4. ESCALA SALARIAL AGOSTO - SEPTIEMBRE 2025(2).xlsx")

# ------------------------
# PORCENTAJES SEGÚN TÍTULO
# ------------------------
MAPA_TITULOS = {
    "Primario": 3,
    "Secundario": 5,
    "Terciario": 9,
    "Universitario 4 años": 12,
    "Universitario 5 años": 15,
}

def calcular_antiguedad(fecha_ingreso):
    if pd.isna(fecha_ingreso):
        return None
    # intentamos parsear varias formas
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            fecha = datetime.strptime(str(fecha_ingreso), fmt).date()
            break
        except Exception:
            fecha = None
    if fecha is None:
        try:
            fecha = pd.to_datetime(fecha_ingreso).date()
        except Exception:
            return None
    hoy = datetime.now().date()
    anos = hoy.year - fecha.year - ((hoy.month, hoy.day) < (fecha.month, fecha.day))
    return int(anos)

def init_database():
    print("Creando/actualizando base y tablas...")
    with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        sql_script = f.read()

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.executescript(sql_script)
    conn.commit()

    cargar_titulos(conn)
    cargar_escalas_salariales(conn)
    cargar_personal(conn)

    conn.close()
    print("Base creada y datos cargados en:", DB_NAME)

def cargar_titulos(conn):
    cursor = conn.cursor()
    # Solo insertar si no existen
    cursor.execute("SELECT COUNT(1) FROM Titulos")
    if cursor.fetchone()[0] > 0:
        return
    data = [(t, p) for t, p in MAPA_TITULOS.items()]
    cursor.executemany("INSERT INTO Titulos (titulo, porcentaje) VALUES (?, ?)", data)
    conn.commit()
    print("Titulos cargados.")

def cargar_escalas_salariales(conn):
    print("Cargando escalas salariales desde Excel...")
    if not os.path.exists(EXCEL_ESCALAS):
        print("ERROR: no se encontró el archivo de escalas en:", EXCEL_ESCALAS)
        return
    df = pd.read_excel(EXCEL_ESCALAS)
    # Normalizar nombres de columnas: bajamos a minúsculas y sacamos espacios
    df.columns = [str(c).strip().lower() for c in df.columns]

    # Intentamos detectar columnas comunes (ajustá si en tu excel los nombres son distintos)
    # Buscá columnas con estas palabras clave
    def encontrar_col(colnames, keys):
        for k in keys:
            for c in colnames:
                if k in c:
                    return c
        return None

    jer_col = encontrar_col(df.columns, ["jerarquia", "jerarqu", "jerarq", "grado"])
    asign_col = encontrar_col(df.columns, ["asignacion", "asignaci", "asignación", "asign"])
    porc_col = encontrar_col(df.columns, ["antig", "antiguedad", "porcentaje"])
    fecha_col = encontrar_col(df.columns, ["fecha", "vigencia"])

    # Si no se encontraron, lanzamos un aviso y salimos
    if jer_col is None or asign_col is None or porc_col is None or fecha_col is None:
        print("No se detectaron columnas esperadas en el Excel de escalas.")
        print("Columnas encontradas:", list(df.columns))
        return

    registros = df[[jer_col, asign_col, porc_col, fecha_col]].dropna(subset=[jer_col]).drop_duplicates()
    registros = registros.rename(columns={
        jer_col: "jerarquia",
        asign_col: "asignacion_al_grado",
        porc_col: "porcentaje_antiguedad",
        fecha_col: "fecha_vigencia"
    })

    # Convertir tipos y limpiar
    registros["asignacion_al_grado"] = pd.to_numeric(registros["asignacion_al_grado"], errors="coerce").fillna(0)
    registros["porcentaje_antiguedad"] = pd.to_numeric(registros["porcentaje_antiguedad"], errors="coerce").fillna(0)
    registros["fecha_vigencia"] = pd.to_datetime(registros["fecha_vigencia"], errors="coerce").dt.date

    cursor = conn.cursor()
    # Borramos escalas anteriores para evitar duplicados en cargas repetidas
    cursor.execute("DELETE FROM Escalas_Salariales")
    conn.commit()

    cursor.executemany("""
        INSERT INTO Escalas_Salariales (jerarquia, asignacion_al_grado, porcentaje_antiguedad, fecha_vigencia)
        VALUES (?, ?, ?, ?)
    """, registros[["jerarquia", "asignacion_al_grado", "porcentaje_antiguedad", "fecha_vigencia"]].values.tolist())

    conn.commit()
    print("Escalas cargadas:", registros.shape[0])

def cargar_personal(conn):
    print("Cargando personal desde Excel...")
    if not os.path.exists(EXCEL_PERSONAL):
        print("ERROR: no se encontró el archivo de personal en:", EXCEL_PERSONAL)
        return

    df = pd.read_excel(EXCEL_PERSONAL)
    df.columns = [str(c).strip().lower() for c in df.columns]

    # ajustá estos nombres si tus columnas tienen otros títulos
    # buscamos columnas comunes
    def buscar(candidates):
        for cand in candidates:
            for col in df.columns:
                if cand in col:
                    return col
        return None

    dni_col = buscar(["dni", "cuil", "documento"])
    apellido_col = buscar(["apellido"])
    nombre_col = buscar(["nombre"])
    legajo_col = buscar(["legajo", "n° cargo", "n cargo", "n cargo"])
    fecha_ingreso_col = buscar(["fecha_ingreso", "fecha ingreso", "ingreso", "fecha de ingreso"])
    escala_col = buscar(["escala", "jerarquia", "grado"])
    titulo_col = buscar(["titulo", "estudio", "nivel"])

    # Si no encontró alguna columna crítica, avisa
    print("Columnas detectadas en Personal:", {
        "dni": dni_col, "apellido": apellido_col, "nombre": nombre_col,
        "legajo": legajo_col, "fecha_ingreso": fecha_ingreso_col, "escala": escala_col, "titulo": titulo_col
    })

    # normalizamos/creamos columnas necesarias
    df["dni"] = df[dni_col] if dni_col else None
    df["apellido"] = df[apellido_col] if apellido_col else df.get("apellido", "")
    df["nombre"] = df[nombre_col] if nombre_col else df.get("nombres", "")
    df["legajo"] = df[legajo_col] if legajo_col else None
    df["fecha_ingreso"] = df[fecha_ingreso_col] if fecha_ingreso_col else None
    df["titulo"] = df[titulo_col] if titulo_col else "Primario"  # si no existe, asignamos Primario por defecto

    # porcentaje segun titulo
    df["porcentaje_titulo"] = df["titulo"].map(MAPA_TITULOS).fillna(0)

    # antiguedad en años
    df["antiguedad"] = df["fecha_ingreso"].apply(calcular_antiguedad)

    # intentar asignar id_escala_salarial buscando jerarquia en la tabla Escalas
    # leemos escalas actuales
    escal_df = pd.read_sql_query("SELECT id, jerarquia FROM Escalas_Salariales", conn)
    def map_escala(val):
        if pd.isna(val): return None
        v = str(val).strip().lower()
        # buscar coincidencia por substring
        for _, row in escal_df.iterrows():
            if str(row["jerarquia"]).strip().lower() in v or v in str(row["jerarquia"]).strip().lower():
                return int(row["id"])
        return None

    df["id_escala_salarial"] = df[escala_col].apply(map_escala) if escala_col else None

    # preparar registros para insertar
    registros = df[["dni","apellido","nombre","legajo","fecha_ingreso","id_escala_salarial","titulo","porcentaje_titulo","antiguedad"]].fillna(None)

    cursor = conn.cursor()
    # opcional: vaciar tabla Personal antes de insertar si querés recargar
    cursor.execute("DELETE FROM Personal")
    conn.commit()

    cursor.executemany("""
        INSERT INTO Personal (dni, apellido, nombre, legajo, fecha_ingreso, id_escala_salarial, titulo, porcentaje_titulo, antiguedad)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, registros.values.tolist())

    conn.commit()
    print("Personal cargado:", registros.shape[0])

if __name__ == "__main__":
    init_database()
