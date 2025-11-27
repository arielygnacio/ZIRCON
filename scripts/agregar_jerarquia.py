# scripts/agregar_jerarquia.py
import sqlite3
import pandas as pd
import os

def agregar_columna_jerarquia():
    db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Agregar columna jerarquia si no existe
        cursor.execute("ALTER TABLE Personal ADD COLUMN jerarquia TEXT")
        print("✅ Columna 'jerarquia' agregada a la tabla Personal")
        
        # Ahora cargar los datos del Excel
        excel_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'Personal.xlsx')
        df = pd.read_excel(excel_path)
        
        # Actualizar cada registro con su jerarquía
        for index, row in df.iterrows():
            if 'JERARQUIA' in df.columns and 'legajo' in df.columns:
                legajo = row['legajo'] if 'legajo' in df.columns else row['Nº CARGO']
                jerarquia = row['JERARQUIA']
                
                cursor.execute(
                    "UPDATE Personal SET jerarquia = ? WHERE legajo = ?",
                    (jerarquia, legajo)
                )
        
        conn.commit()
        print("✅ Jerarquías actualizadas en la base de datos")
        
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print("ℹ️ La columna 'jerarquia' ya existe")
        else:
            print(f"❌ Error: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    agregar_columna_jerarquia()