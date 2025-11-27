# scripts/verificar_schema.py
import sqlite3
import os

def verificar_schema():
    db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("🔍 VERIFICANDO ESQUEMA DE LA TABLA PERSONAL:")
    
    # Verificar columnas de Personal
    cursor.execute("PRAGMA table_info(Personal)")
    columnas = cursor.fetchall()
    
    print("📋 Columnas en la tabla Personal:")
    for col in columnas:
        print(f"   - {col[1]} ({col[2]})")
    
    # Verificar si jerarquia existe
    columnas_nombres = [col[1] for col in columnas]
    if 'jerarquia' in columnas_nombres:
        print("✅ La columna 'jerarquia' SÍ existe en la tabla")
    else:
        print("❌ La columna 'jerarquia' NO existe en la tabla")
    
    conn.close()

if __name__ == "__main__":
    verificar_schema()