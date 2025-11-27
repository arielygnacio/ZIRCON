# scripts/corregir_escalas_completo.py
import sqlite3
import pandas as pd
import os

def corregir_escalas_completo():
    db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("🔧 CORRIGIENDO ESCALAS SALARIALES COMPLETAMENTE...")
    
    # Primero, cargar los valores correctos desde el Excel
    excel_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'ESCALA SALARIAL.xlsx')
    df = pd.read_excel(excel_path)
    
    # Mapeo de jerarquías entre Excel y BD
    mapeo_jerarquias = {
        "Jefe de Policia": "Jefe de Policia",
        "Dir Inst Penales": "Dir Inst Penales", 
        "Sub Jefe de Policia": "Sub Jefe de Policia",
        "Sub Director Inst Pen.": "Sub Director Inst Pen.",
        "Comisario General": "Comisario General",
        "Comisario Mayor": "Comisario Mayor",
        "Comisario Inspector": "Comisario Inspector",
        "Comisario Principal": "Comisario Principal",
        "Comisario": "Comisario",
        "Sub Comisario": "Sub Comisario",
        "Oficial Principal": "Oficial Principal",
        "Oficial Auxiliar": "Oficial Auxiliar",
        "Oficial Ayudante": "Oficial Ayudante",
        "Oficial Sub Ayudante": "Oficial Sub Ayudante",
        "Sub Oficial Mayor": "Sub Oficial Mayor",
        "Sub Oficial Principal": "Sub Oficial Principal",
        "Sargento Ayudante": "Sargento Ayudante",
        "Sargento Primero": "Sargento Primero",
        "Sargento": "Sargento",
        "Cabo Primero": "Cabo Primero",
        "Cabo": "Cabo",
        "Agente": "Agente",
        "Cadete": "Cadete",
        "Agente Discap.": "Agente Discap.",
        "Personal Transitorio Policial": "Personal Transitorio Policial"
    }
    
    # Actualizar cada escala
    for jerarquia_excel, jerarquia_bd in mapeo_jerarquias.items():
        fila = df[df['JERARQUIA'] == jerarquia_excel]
        if not fila.empty:
            valor = fila.iloc[0]['Asigancion al Grado']
            cursor.execute(
                "UPDATE Escalas_Salariales SET asignacion_al_grado = ? WHERE jerarquia = ?",
                (valor, jerarquia_bd)
            )
            print(f"✅ '{jerarquia_excel}' -> ${valor:,.2f}")
    
    conn.commit()
    
    # Verificar la corrección
    verificacion = pd.read_sql_query("""
        SELECT jerarquia, asignacion_al_grado 
        FROM Escalas_Salariales 
        WHERE asignacion_al_grado > 0
        ORDER BY asignacion_al_grado DESC
    """, conn)
    
    print("\n📋 VERIFICACIÓN POST-CORRECCIÓN:")
    for _, row in verificacion.iterrows():
        print(f"   {row['jerarquia']}: ${row['asignacion_al_grado']:,.2f}")
    
    conn.close()
    print(f"\n🎯 {len(verificacion)} ESCALAS CORREGIDAS!")

if __name__ == "__main__":
    corregir_escalas_completo()