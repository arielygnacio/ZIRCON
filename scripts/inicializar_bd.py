# inicializar_bd.py
import sqlite3
import pandas as pd
from datetime import datetime
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # folder sistema_liquidacion
DB_NAME = os.path.join(BASE_DIR, "liquidaciones.db")
SCHEMA_FILE = os.path.join(BASE_DIR, "sql", "schema.sql")
EXCEL_PERSONAL = os.path.join(BASE_DIR, "data", "Personal.xlsx")
EXCEL_ESCALAS = os.path.join(BASE_DIR, "data", "ESCALA SALARIAL.xlsx")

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
    
    # Agregar columna jerarquia si no existe
    try:
        cursor.execute("ALTER TABLE Personal ADD COLUMN jerarquia TEXT")
        print("✅ Columna 'jerarquia' agregada a la tabla Personal")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️ La columna 'jerarquia' ya existe")
        else:
            print(f"❌ Error al agregar columna: {e}")
    
    cursor.executescript(sql_script)
    conn.commit()

    cargar_titulos(conn)
    cargar_escalas(conn)
    cargar_personal(conn)

    conn.close()
    print("Base creada y datos cargados en:", DB_NAME)

def cargar_titulos(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(1) FROM Titulos")
    if cursor.fetchone()[0] > 0:
        return
    data = [(t, p) for t, p in MAPA_TITULOS.items()]
    cursor.executemany("INSERT INTO Titulos (titulo, porcentaje) VALUES (?, ?)", data)
    conn.commit()
    print("Titulos cargados.")

# En la función cargar_escalas, REEMPLAZA esta parte:

def cargar_escalas(conn):
    print("Cargando escalas salariales desde Excel...")

    df = pd.read_excel(EXCEL_ESCALAS)

    # Normalizar nombres de columnas
    df.columns = [c.strip().lower() for c in df.columns]

    # 🆕 CORRECCIÓN: Buscar la columna correcta (con "c" en lugar de "s")
    columna_asignacion = None
    for col in df.columns:
        if 'asigancion' in col or 'asignacion' in col:
            columna_asignacion = col
            break
    
    if not columna_asignacion:
        print("❌ No se encontró la columna de asignación al grado")
        return

    # Renombrar columnas
    df = df.rename(columns={
        "jerarquia": "jerarquia",
        columna_asignacion: "asignacion_al_grado",  # 🆕 USAR LA COLUMNA ENCONTRADA
        "coeficiente": "porcentaje_antiguedad"
    })

    if "jerarquia" not in df.columns:
        print("❌ No se encontró la columna 'JERARQUIA' en el Excel.")
        return

    cursor = conn.cursor()

    # Vaciar tabla correcta
    cursor.execute("DELETE FROM Escalas_Salariales")

    registros = []
    hoy = datetime.now().strftime("%Y-%m-%d")

    for _, row in df.iterrows():
        registros.append((
            row.get("jerarquia", None),
            row.get("asignacion_al_grado", 0),
            row.get("porcentaje_antiguedad", 0),
            hoy
        ))

    cursor.executemany("""
        INSERT INTO Escalas_Salariales
        (jerarquia, asignacion_al_grado, porcentaje_antiguedad, fecha_vigencia)
        VALUES (?, ?, ?, ?)
    """, registros)

    conn.commit()
    print(f"✔ Escalas cargadas: {len(registros)}")
    print(f"✅ Valores de asignación cargados correctamente")
def cargar_personal(conn):
    print("Cargando personal desde Excel...")
    if not os.path.exists(EXCEL_PERSONAL):
        print("ERROR: no se encontró el archivo de personal en:", EXCEL_PERSONAL)
        return

    df = pd.read_excel(EXCEL_PERSONAL)
    df.columns = [str(c).strip().lower() for c in df.columns]

    def buscar(candidates):
        for cand in candidates:
            for col in df.columns:
                if cand in col:
                    return col
        return None

    dni_col = buscar(["dni", "cuil", "documento"])
    apellido_col = buscar(["apellido"])
    nombre_col = buscar(["nombre"])
    legajo_col = buscar(["legajo", "nº cargo", "n cargo", "cargo"])
    fecha_ingreso_col = buscar(["fecha_ingreso", "fecha ingreso", "ingreso", "fecha de ingreso", "fecha alta"])
    titulo_col = buscar(["titulo", "estudio", "nivel"])
    
    # 🆕 CORRECCIÓN: Buscar EXACTAMENTE la columna jerarquia
    jerarquia_col = "jerarquia" if "jerarquia" in df.columns else None
    
    print("Columnas detectadas en Personal:", {
        "dni": dni_col, "apellido": apellido_col, "nombre": nombre_col,
        "legajo": legajo_col, "fecha_ingreso": fecha_ingreso_col,
        "titulo": titulo_col, "jerarquia": jerarquia_col
    })

    # Cargar datos
    df["dni"] = df[dni_col] if dni_col else None
    df["apellido"] = df[apellido_col] if apellido_col else ""
    df["nombre"] = df[nombre_col] if nombre_col else ""
    df["legajo"] = df[legajo_col] if legajo_col else None
    df["fecha_ingreso"] = df[fecha_ingreso_col] if fecha_ingreso_col else None
    df["titulo"] = df[titulo_col] if titulo_col else "Primario"
    
    # 🆕 CORRECCIÓN: Cargar directamente la jerarquía
    if jerarquia_col:
        df["jerarquia"] = df[jerarquia_col]
        print(f"✅ Jerarquías cargadas: {df['jerarquia'].notna().sum()} de {len(df)}")
        print("📋 Valores únicos de jerarquía:")
        print(df['jerarquia'].value_counts())
    else:
        df["jerarquia"] = "Sin jerarquía"
        print("❌ No se encontró columna de jerarquía")

    df["porcentaje_titulo"] = df["titulo"].map(MAPA_TITULOS).fillna(0)
    df["antiguedad"] = df["fecha_ingreso"].apply(calcular_antiguedad)

    escal_df = pd.read_sql_query("SELECT id, jerarquia FROM Escalas_Salariales", conn)

    def map_escala(val):
        if pd.isna(val): 
            return None
        v = str(val).strip().lower()
        for _, row in escal_df.iterrows():
            if str(row["jerarquia"]).strip().lower() in v or v in str(row["jerarquia"]).strip().lower():
                return int(row["id"])
        return None

    # 🆕 CORRECCIÓN: Usar la columna jerarquia para mapear la escala
    df["id_escala_salarial"] = df["jerarquia"].apply(map_escala)

    registros = df[[
        "dni","apellido","nombre","legajo",
        "fecha_ingreso","id_escala_salarial",
        "titulo","porcentaje_titulo","antiguedad","jerarquia"
    ]].where(pd.notnull(df), None)

    cursor = conn.cursor()
    cursor.execute("DELETE FROM Personal")
    conn.commit()

    # Convertir fecha_ingreso a texto compatible con SQLite
    if 'fecha_ingreso' in registros.columns:
        registros['fecha_ingreso'] = registros['fecha_ingreso'].apply(
            lambda x: x.strftime('%Y-%m-%d') if hasattr(x, 'strftime') else x
        )

    cursor.executemany("""
        INSERT INTO Personal (dni, apellido, nombre, legajo, fecha_ingreso, id_escala_salarial, titulo, porcentaje_titulo, antiguedad, jerarquia)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, registros.values.tolist())

    conn.commit()
    print(f"✅ Personal cargado: {registros.shape[0]} registros")
    print(f"✅ Jerarquías cargadas: {registros['jerarquia'].notna().sum()} registros con jerarquía")

    # 🆕 VERIFICACIÓN FINAL
    verificar_df = pd.read_sql_query("SELECT legajo, jerarquia FROM Personal LIMIT 10", conn)
    print("\n🔍 VERIFICACIÓN EN BASE DE DATOS (primeros 10):")
    print(verificar_df)

if __name__ == "__main__":
    init_database()