import sqlite3
import os

def corregir_tabla_liquidaciones():
    """Corregir la tabla Liquidaciones para agregar columna estado si falta"""
    
    db_path = 'liquidaciones.db'
    
    if not os.path.exists(db_path):
        print(f"❌ La base de datos no existe: {db_path}")
        return False
    
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print("🔧 CORRIGIENDO TABLA LIQUIDACIONES")
        print("=" * 50)
        
        # Verificar estructura actual
        cursor.execute('PRAGMA table_info(Liquidaciones)')
        columnas = [col[1] for col in cursor.fetchall()]
        
        print("Columnas actuales:", columnas)
        
        # Agregar columna 'estado' si no existe
        if 'estado' not in columnas:
            print("   Agregando columna 'estado'...")
            cursor.execute('ALTER TABLE Liquidaciones ADD COLUMN estado TEXT DEFAULT "BORRADOR"')
            print("   ✅ Columna 'estado' agregada")
        else:
            print("   ✅ Columna 'estado' ya existe")
        
        # Agregar otras columnas importantes si faltan
        columnas_necesarias = ['observaciones', 'fecha_liquidacion']
        for columna in columnas_necesarias:
            if columna not in columnas:
                tipo = 'TEXT' if columna == 'observaciones' else 'DATE'
                valor_default = "''" if columna == 'observaciones' else 'CURRENT_DATE'
                print(f"   Agregando columna '{columna}'...")
                cursor.execute(f'ALTER TABLE Liquidaciones ADD COLUMN {columna} {tipo} DEFAULT {valor_default}')
                print(f"   ✅ Columna '{columna}' agregada")
        
        # Crear índice en estado (sin IF NOT EXISTS porque dio error)
        print("   Creando índice en columna 'estado'...")
        try:
            cursor.execute('CREATE INDEX idx_liquidaciones_estado ON Liquidaciones(estado)')
            print("   ✅ Índice creado")
        except sqlite3.OperationalError as e:
            if "already exists" in str(e):
                print("   ℹ️  Índice ya existe")
            else:
                raise e
        
        conn.commit()
        
        # Verificar corrección
        cursor.execute('PRAGMA table_info(Liquidaciones)')
        columnas_final = [col[1] for col in cursor.fetchall()]
        
        print("\n✅ TABLA CORREGIDA")
        print("Columnas finales:", columnas_final)
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("🚀 CORRECCIÓN DE TABLA LIQUIDACIONES")
    print("=" * 50)
    
    if corregir_tabla_liquidaciones():
        print("\n" + "=" * 50)
        print("✅ CORRECCIÓN COMPLETADA")
        print("\n🎯 AHORA EJECUTA:")
        print("   python sistema_empleados.py")
    else:
        print("\n❌ LA CORRECCIÓN FALLÓ")