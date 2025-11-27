# scripts/corregir_escalas.py
import sqlite3
import pandas as pd
import os

def corregir_escalas_salariales():
    db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
    conn = sqlite3.connect(db_path)
    
    print("🔧 CORRIGIENDO ESCALAS SALARIALES...")
    
    # Mapeo corregido
    mapeo_corregido = {
        "Comisario General": 5,
        "Comisario Mayor": 6,
        "Comisario Inspector": 7, 
        "Comisario Principal": 8,
        "Comisario": 9,
        "Subcomisario": 10,
        "Of. Principal": 11,
        "Of. Auxiliar": 12,
        "Of. Ayudante": 13,
        "Of. Subayudante": 14,
        "Subof.Mayor": 15,
        "Subof.Ppal": 16,
        "Sgto Ayte": 17,
        "Sargento 1º": 18,
        "Sargento": 19,
        "Cabo 1º": 20,
        "Cabo": 21,
        "Agente": 22,
        "Per Trans Pol": 25
    }
    
    cursor = conn.cursor()
    
    for jerarquia, escala_id in mapeo_corregido.items():
        cursor.execute(
            "UPDATE Personal SET id_escala_salarial = ? WHERE jerarquia = ?",
            (escala_id, jerarquia)
        )
        print(f"✅ '{jerarquia}' -> ID: {escala_id}")
    
    conn.commit()
    
    # Verificar la corrección
    verificacion = pd.read_sql_query("""
        SELECT jerarquia, id_escala_salarial, COUNT(*) as cantidad
        FROM Personal 
        GROUP BY jerarquia, id_escala_salarial
        ORDER BY id_escala_salarial
    """, conn)
    
    print("\n📋 VERIFICACIÓN POST-CORRECCIÓN:")
    print(verificacion)
    
    conn.close()
    print("\n🎯 CORRECCIÓN COMPLETADA!")

if __name__ == "__main__":
    corregir_escalas_salariales()