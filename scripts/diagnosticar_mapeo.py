# scripts/diagnosticar_mapeo.py
import sqlite3
import pandas as pd
import os

def diagnosticar_mapeo():
    db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
    conn = sqlite3.connect(db_path)
    
    print("🔍 DIAGNÓSTICO DEL MAPEO JERARQUÍAS - ESCALAS")
    
    # Verificar datos en Personal
    personal_df = pd.read_sql_query("""
        SELECT legajo, apellido, nombre, jerarquia, id_escala_salarial 
        FROM Personal 
        LIMIT 10
    """, conn)
    
    print("\n📋 PERSONAL (primeros 10):")
    print(personal_df)
    
    # Verificar datos en Escalas_Salariales
    escalas_df = pd.read_sql_query("SELECT id, jerarquia FROM Escalas_Salariales", conn)
    
    print("\n📊 ESCALAS SALARIALES:")
    print(escalas_df)
    
    # Verificar coincidencias
    print("\n🎯 COINCIDENCIAS ENCONTRADAS:")
    for _, personal_row in personal_df.iterrows():
        jerarquia_personal = personal_row['jerarquia']
        if pd.notna(jerarquia_personal):
            # Buscar coincidencia exacta
            coincidencia_exacta = escalas_df[escalas_df['jerarquia'].str.lower() == jerarquia_personal.lower()]
            # Buscar coincidencia parcial
            coincidencia_parcial = escalas_df[escalas_df['jerarquia'].str.lower().str.contains(jerarquia_personal.lower())]
            
            if not coincidencia_exacta.empty:
                print(f"✅ '{jerarquia_personal}' -> '{coincidencia_exacta.iloc[0]['jerarquia']}' (ID: {coincidencia_exacta.iloc[0]['id']})")
            elif not coincidencia_parcial.empty:
                print(f"⚠️ '{jerarquia_personal}' -> PARCIAL '{coincidencia_parcial.iloc[0]['jerarquia']}' (ID: {coincidencia_parcial.iloc[0]['id']})")
            else:
                print(f"❌ '{jerarquia_personal}' -> SIN COINCIDENCIA")
    
    conn.close()

if __name__ == "__main__":
    diagnosticar_mapeo()