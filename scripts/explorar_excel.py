import pandas as pd
import os

def explorar_excel(archivo, nombre):
    print(f"\n{'='*50}")
    print(f"📊 EXPLORANDO: {nombre}")
    print(f"📁 Archivo: {archivo}")
    
    if not os.path.exists(archivo):
        print(f"❌ El archivo no existe: {archivo}")
        return None
    
    try:
        # Leer el archivo Excel
        df = pd.read_excel(archivo)
        
        print(f"✅ Archivo cargado exitosamente")
        print(f"📐 Dimensiones: {df.shape[0]} filas x {df.shape[1]} columnas")
        
        print("\n📋 COLUMNAS:")
        for i, col in enumerate(df.columns.tolist()):
            print(f"  {i+1}. '{col}'")
        
        print("\n👀 MUESTRA DE DATOS (primeras 3 filas):")
        print(df.head(3))
        
        print("\n📝 INFO DETALLADA:")
        print(df.info())
        
        print("\n🔢 VALORES ÚNICOS en primeras columnas:")
        for col in df.columns[:5]:  # Primeras 5 columnas
            valores_unicos = df[col].dropna().unique()
            print(f"\n  Columna '{col}':")
            print(f"    Tipo: {df[col].dtype}")
            print(f"    No nulos: {df[col].notna().sum()}")
            if len(valores_unicos) <= 10:
                print(f"    Valores únicos: {valores_unicos}")
            else:
                print(f"    Valores únicos: {len(valores_unicos)} (mostrando primeros 5: {valores_unicos[:5]})")
        
        return df
        
    except Exception as e:
        print(f"❌ Error al leer el archivo: {e}")
        return None

def main():
    print("🔍 EXPLORADOR DE ARCHIVOS EXCEL DEL SISTEMA")
    
    # Explorar ESCALA SALARIAL
    df_escala = explorar_excel('data/ESCALA SALARIAL.xlsx', 'ESCALA SALARIAL')
    
    # Explorar PERSONAL
    df_personal = explorar_excel('data/personal.xlsx', 'PERSONAL')
    
    print(f"\n{'='*50}")
    print("💡 SUGERENCIAS:")
    
    if df_escala is not None:
        print("\nPara ESCALA SALARIAL, las columnas disponibles son:")
        print(f"  {list(df_escala.columns)}")
        
    if df_personal is not None:
        print("\nPara PERSONAL, las columnas disponibles son:")
        print(f"  {list(df_personal.columns)}")

if __name__ == "__main__":
    main()