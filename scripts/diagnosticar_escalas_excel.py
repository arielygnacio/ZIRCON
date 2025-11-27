# scripts/diagnosticar_escalas_excel.py
import pandas as pd
import os

def diagnosticar_escalas_excel():
    excel_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'ESCALA SALARIAL.xlsx')
    
    print("🔍 DIAGNÓSTICO DEL EXCEL DE ESCALAS SALARIALES:")
    
    df = pd.read_excel(excel_path)
    
    print(f"📊 Forma del DataFrame: {df.shape}")
    print(f"📋 Columnas disponibles:")
    for i, col in enumerate(df.columns):
        print(f"   {i+1}. '{col}'")
    
    print(f"\n📝 Primeras filas de datos:")
    print(df.head(3))
    
    # Verificar específicamente la columna de asignación al grado
    print(f"\n🎯 COLUMNA 'Asignacion al Grado':")
    if 'Asignacion al Grado' in df.columns:
        print(f"   Valores: {df['Asignacion al Grado'].head(5).tolist()}")
        print(f"   Tipo de datos: {df['Asignacion al Grado'].dtype}")
    else:
        print("   ❌ No se encontró la columna 'Asignacion al Grado'")
        
    # Buscar columnas que puedan contener los valores
    posibles_columnas = [col for col in df.columns if 'asignacion' in str(col).lower() or 'grado' in str(col).lower()]
    print(f"\n🔍 Posibles columnas de asignación: {posibles_columnas}")
    
    for col in posibles_columnas:
        print(f"   '{col}': {df[col].head(3).tolist()}")

if __name__ == "__main__":
    diagnosticar_escalas_excel()