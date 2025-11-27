# scripts/diagnosticar_excel.py
import pandas as pd
import os

def diagnosticar_excel_personal():
    excel_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'Personal.xlsx')
    
    if not os.path.exists(excel_path):
        print(f"❌ No se encuentra el archivo: {excel_path}")
        return
    
    df = pd.read_excel(excel_path)
    
    print("🔍 DIAGNÓSTICO DEL ARCHIVO PERSONAL.XLSX:")
    print(f"📊 Forma del DataFrame: {df.shape}")
    print(f"📋 Columnas disponibles:")
    for i, columna in enumerate(df.columns):
        print(f"   {i+1}. '{columna}'")
    
    print(f"\n📝 Primeras filas de datos:")
    print(df.head(3))
    
    # Buscar columnas que contengan "jerarquia" o "grado"
    columnas_jerarquia = [col for col in df.columns if 'jerarquia' in str(col).lower() or 'grado' in str(col).lower()]
    print(f"\n🎯 Columnas que podrían ser jerarquía: {columnas_jerarquia}")
    
    if columnas_jerarquia:
        print(f"\n📋 Valores únicos en '{columnas_jerarquia[0]}':")
        print(df[columnas_jerarquia[0]].unique())

if __name__ == "__main__":
    diagnosticar_excel_personal()