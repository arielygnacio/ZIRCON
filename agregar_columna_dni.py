#!/usr/bin/env python3
"""
Script para agregar la columna dni a la tabla Personal
"""

import sqlite3
import os

def agregar_columna_dni():
    """Agregar columna dni si no existe"""
    db_path = 'liquidaciones.db'
    
    if not os.path.exists(db_path):
        print(f"❌ La base de datos no existe: {db_path}")
        return False
    
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("🔧 AGREGANDO COLUMNA 'dni' A TABLA 'Personal'")
        print("=" * 50)
        
        # 1. Verificar si ya existe la columna dni
        cursor.execute("PRAGMA table_info(Personal)")
        columnas = [col[1] for col in cursor.fetchall()]
        
        if 'dni' in columnas:
            print("✅ La columna 'dni' ya existe en la tabla 'Personal'")
            return True
        
        # 2. Agregar la columna dni
        print("   Agregando columna 'dni' de tipo TEXT...")
        cursor.execute('ALTER TABLE Personal ADD COLUMN dni TEXT')
        
        # 3. Actualizar valores existentes (opcional)
        # Si quieres asignar un valor por defecto a los registros existentes:
        cursor.execute("UPDATE Personal SET dni = '' WHERE dni IS NULL")
        
        conn.commit()
        
        # 4. Verificar
        cursor.execute("PRAGMA table_info(Personal)")
        columnas_final = [col[1] for col in cursor.fetchall()]
        
        if 'dni' in columnas_final:
            print("✅ Columna 'dni' agregada exitosamente")
            print(f"   Columnas actuales: {', '.join(columnas_final)}")
            return True
        else:
            print("❌ Error: No se pudo agregar la columna")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
        
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("🚀 SCRIPT PARA AGREGAR COLUMNA DNI")
    print("=" * 50)
    
    if agregar_columna_dni():
        print("\n" + "=" * 50)
        print("✅ PROCESO COMPLETADO")
        print("\n📋 SIGUIENTES PASOS:")
        print("   1. Ejecutar: python scripts/actualizar_esquema_liquidaciones.py")
        print("   2. Cuando pregunte '¿Deseas recrearlas? (s/n):' responder 's'")
        print("   3. Ejecutar: python sistema_empleados.py")
    else:
        print("\n❌ EL PROCESO FALLÓ")