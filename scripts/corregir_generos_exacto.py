import sqlite3
import pandas as pd

def corregir_generos_exacto():
    """
    Corrige los géneros leyendo EXACTAMENTE lo que está en el Excel.
    Mantiene 'M', 'F', 'Otro' según corresponda.
    """
    conn = sqlite3.connect('liquidaciones.db')
    
    print("🔧 CORRECCIÓN EXACTA DE GÉNEROS DESDE EXCEL")
    print("=" * 60)
    
    try:
        # 1. Leer el Excel ORIGINAL
        archivo_excel = 'data/personal.xlsx'
        print(f"📂 Leyendo archivo: {archivo_excel}")
        
        df_personal = pd.read_excel(archivo_excel)
        
        # Mostrar columnas para debug
        print(f"\n📋 Columnas en el Excel (originales):")
        for i, col in enumerate(df_personal.columns):
            print(f"  {i+1}. '{col}'")
        
        # 2. Encontrar la columna de género (puede tener espacios o variaciones)
        columna_genero = None
        posibles_nombres = ['GENERO ', 'GENERO', 'GÉNERO', 'GÉNERO ', 'SEXO', 'SEXO ']
        
        for col in df_personal.columns:
            col_limpia = str(col).strip().upper()
            if any(nombre in col_limpia for nombre in ['GENERO', 'GÉNERO', 'SEXO']):
                columna_genero = col
                print(f"\n✅ Columna de género encontrada: '{columna_genero}'")
                break
        
        if not columna_genero:
            print("❌ No se encontró columna de género en el Excel")
            print("   Buscando manualmente...")
            # Mostrar columnas que podrían ser de género
            for col in df_personal.columns:
                if len(df_personal[col].dropna().unique()) <= 3:  # Pocos valores únicos
                    print(f"   Posible '{col}': {df_personal[col].dropna().unique()[:5]}")
            return
        
        # 3. Procesar cada registro
        total_actualizados = 0
        total_empleados = 0
        
        print(f"\n🔍 Procesando {len(df_personal)} registros del Excel...")
        
        for idx, row in df_personal.iterrows():
            try:
                # Obtener documento (identificador único)
                doc_columnas = ['Nº DOCUMENTO', 'DOCUMENTO', 'DNI', 'Nº DOCUMENTO ']
                documento = None
                
                for doc_col in doc_columnas:
                    if doc_col in df_personal.columns and pd.notna(row[doc_col]):
                        documento = str(row[doc_col]).strip()
                        break
                
                if not documento:
                    continue  # Saltar si no tiene documento
                
                total_empleados += 1
                
                # Obtener género del Excel
                genero_excel = row[columna_genero]
                
                if pd.isna(genero_excel) or str(genero_excel).strip() == '':
                    genero_limpio = None
                else:
                    genero_str = str(genero_excel).strip().upper()
                    
                    # Estandarizar sin cambiar el valor real
                    if genero_str in ['M', 'M.', 'MASC', 'MASCULINO', 'H', 'HOMBRE', 'VARÓN', 'VARON']:
                        genero_limpio = 'M'
                    elif genero_str in ['F', 'F.', 'FEM', 'FEMENINO', 'MUJER', 'MUJER ', 'MUJ.']:
                        genero_limpio = 'F'
                    elif genero_str in ['OTRO', 'OTROS', 'O', 'X', 'OTRO ', 'OTRA']:
                        genero_limpio = 'Otro'
                    else:
                        genero_limpio = genero_str  # Mantener como está
                
                # Actualizar en la base de datos
                cursor = conn.cursor()
                
                if genero_limpio:
                    cursor.execute('''
                        UPDATE Personal 
                        SET genero = ?
                        WHERE documento = ?
                    ''', (genero_limpio, documento))
                else:
                    cursor.execute('''
                        UPDATE Personal 
                        SET genero = NULL
                        WHERE documento = ?
                    ''', (documento,))
                
                if cursor.rowcount > 0:
                    total_actualizados += 1
                    
                    # Mostrar algunos ejemplos
                    if total_actualizados <= 3:
                        apellido = row.get('APELLIDO', '') if 'APELLIDO' in df_personal.columns else ''
                        nombres = row.get('NOMBRES', '') if 'NOMBRES' in df_personal.columns else ''
                        print(f"   ✓ {apellido}, {nombres}: '{genero_excel}' → '{genero_limpio}'")
                
            except Exception as e:
                print(f"   ✗ Error en fila {idx}: {e}")
                continue
        
        conn.commit()
        
        print(f"\n✅ PROCESO COMPLETADO")
        print(f"   • Registros en Excel: {len(df_personal)}")
        print(f"   • Empleados con documento: {total_empleados}")
        print(f"   • Géneros actualizados: {total_actualizados}")
        
        # 4. Mostrar estadísticas finales
        print(f"\n📊 ESTADÍSTICAS FINALES DE GÉNEROS:")
        
        cursor = conn.cursor()
        
        # Distribución actual
        cursor.execute('''
            SELECT 
                CASE 
                    WHEN genero IS NULL OR genero = '' THEN 'NO ESPECIFICADO'
                    WHEN UPPER(genero) = 'M' THEN 'MASCULINO'
                    WHEN UPPER(genero) = 'F' THEN 'FEMENINO'
                    ELSE UPPER(genero)
                END as genero_formateado,
                COUNT(*) as cantidad,
                ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM Personal), 1) as porcentaje
            FROM Personal 
            GROUP BY 
                CASE 
                    WHEN genero IS NULL OR genero = '' THEN 'NO ESPECIFICADO'
                    WHEN UPPER(genero) = 'M' THEN 'MASCULINO'
                    WHEN UPPER(genero) = 'F' THEN 'FEMENINO'
                    ELSE UPPER(genero)
                END
            ORDER BY cantidad DESC
        ''')
        
        for row in cursor.fetchall():
            print(f"   • {row['genero_formateado']}: {row['cantidad']} ({row['porcentaje']}%)")
        
        # 5. Mostrar ejemplos de cada género
        print(f"\n👥 EJEMPLOS POR GÉNERO:")
        
        for gen in ['M', 'F', 'Otro']:
            cursor.execute('''
                SELECT apellido, nombres, genero 
                FROM Personal 
                WHERE UPPER(genero) = UPPER(?)
                LIMIT 2
            ''', (gen,))
            
            resultados = cursor.fetchall()
            if resultados:
                print(f"   {gen}: {', '.join([f'{r['apellido']}, {r['nombres']}' for r in resultados])}")
        
    except Exception as e:
        print(f"\n❌ ERROR GENERAL: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        conn.close()
    
    print(f"\n{'='*60}")
    print("🎯 Para ver los cambios, ejecuta: python sistema_empleados.py")

if __name__ == "__main__":
    corregir_generos_exacto()