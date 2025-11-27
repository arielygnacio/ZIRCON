# scripts/verificar_escalas.py
import sqlite3
import pandas as pd
import os

def verificar_escalas():
    db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
    conn = sqlite3.connect(db_path)
    
    print("🔍 VERIFICANDO DATOS DEL AGENTE 21200001...")
    
    # Consulta exacta que usa la calculadora
    query = """
    SELECT p.*, es.jerarquia, es.asignacion_al_grado
    FROM Personal p 
    LEFT JOIN Escalas_Salariales es ON p.id_escala_salarial = es.id 
    WHERE p.legajo = '21200001'
    """
    
    agente = pd.read_sql_query(query, conn)
    print("📋 DATOS DEL AGENTE:")
    print(agente)
    print(f"\n🔍 id_escala_salarial: {agente.iloc[0]['id_escala_salarial']}")
    print(f"🔍 asignacion_al_grado: {agente.iloc[0]['asignacion_al_grado']}")
    
    # Verificar la escala específica
    escala_query = "SELECT * FROM Escalas_Salariales WHERE id = 5"
    escala = pd.read_sql_query(escala_query, conn)
    print(f"\n📊 ESCALA SALARIAL ID 5:")
    print(escala)
    
    conn.close()

if __name__ == "__main__":
    verificar_escalas()