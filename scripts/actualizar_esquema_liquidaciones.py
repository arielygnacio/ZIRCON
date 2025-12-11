import sqlite3
import os

def actualizar_esquema_liquidaciones():
    """Actualizar la base de datos con el nuevo esquema de liquidaciones"""
    
    db_path = 'liquidaciones.db'
    
    # Verificar si existe la base de datos
    if not os.path.exists(db_path):
        print(f"❌ La base de datos no existe: {db_path}")
        print("   Ejecuta primero: python scripts/inicializar_sistema.py")
        return False
    
    print("🔧 ACTUALIZANDO ESQUEMA PARA LIQUIDACIONES")
    print("=" * 60)
    
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 1. Verificar si ya existen las tablas nuevas
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='Liquidaciones'")
        if cursor.fetchone():
            print("⚠️  Las tablas de liquidaciones ya existen")
            respuesta = input("¿Deseas recrearlas? (s/n): ")
            if respuesta.lower() != 's':
                print("✅ Cancelado por el usuario")
                return True
        
        # 2. Crear nuevas tablas
        print("\n📋 CREANDO TABLAS DE LIQUIDACIONES...")
        
        # Tabla Liquidaciones mejorada
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Liquidaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_personal INTEGER NOT NULL,
                periodo TEXT NOT NULL,
                fecha_liquidacion DATE DEFAULT CURRENT_DATE,
                
                basico REAL DEFAULT 0,
                asignacion_grado REAL DEFAULT 0,
                
                antiguedad REAL DEFAULT 0,
                riesgo_nocturno REAL DEFAULT 0,
                titulo REAL DEFAULT 0,
                adicional_titulo REAL DEFAULT 0,
                especializacion REAL DEFAULT 0,
                
                adicional_9314 REAL DEFAULT 0,
                adicional_9315 REAL DEFAULT 0,
                adicional_9316 REAL DEFAULT 0,
                adicional_9313 REAL DEFAULT 0,
                
                decreto_4_3 REAL DEFAULT 0,
                decreto_1950_3 REAL DEFAULT 0,
                decreto_621_3 REAL DEFAULT 0,
                decreto_741_3 REAL DEFAULT 0,
                decreto_174_3 REAL DEFAULT 0,
                decreto_722_3 REAL DEFAULT 0,
                decreto_590_3 REAL DEFAULT 0,
                decreto_1458_3 REAL DEFAULT 0,
                adicional_2917_3 REAL DEFAULT 0,
                
                total_haberes REAL DEFAULT 0,
                total_descuentos REAL DEFAULT 0,
                total_bruto REAL DEFAULT 0,
                total_neto REAL DEFAULT 0,
                
                estado TEXT DEFAULT 'BORRADOR',
                observaciones TEXT,
                
                FOREIGN KEY (id_personal) REFERENCES Personal(id),
                UNIQUE(id_personal, periodo)
            )
        ''')
        print("   ✅ Tabla 'Liquidaciones' creada")
        
        # Tabla Detalle_Liquidacion
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Detalle_Liquidacion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_liquidacion INTEGER NOT NULL,
                tipo TEXT CHECK(tipo IN ('HABER', 'DESCUENTO', 'BONIFICACION')) NOT NULL,
                codigo_concepto TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                cantidad INTEGER DEFAULT 1,
                valor_unitario REAL DEFAULT 0,
                porcentaje REAL DEFAULT 0,
                monto REAL NOT NULL,
                aplica_desde DATE,
                aplica_hasta DATE,
                observaciones TEXT,
                
                FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id) ON DELETE CASCADE
            )
        ''')
        print("   ✅ Tabla 'Detalle_Liquidacion' creada")
        
        # Tabla Config_Liquidacion
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Config_Liquidacion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                concepto TEXT UNIQUE NOT NULL,
                codigo TEXT UNIQUE NOT NULL,
                tipo TEXT CHECK(tipo IN ('BASE', 'PORCENTAJE', 'FIJO')) NOT NULL,
                porcentaje_base REAL DEFAULT 0,
                valor_fijo REAL DEFAULT 0,
                aplica_automatico BOOLEAN DEFAULT 1,
                orden_calculo INTEGER DEFAULT 99,
                formula TEXT,
                activo BOOLEAN DEFAULT 1
            )
        ''')
        print("   ✅ Tabla 'Config_Liquidacion' creada")
        
        # Tabla Recibos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS Recibos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_liquidacion INTEGER NOT NULL,
                numero_recibo TEXT UNIQUE NOT NULL,
                fecha_emision DATE DEFAULT CURRENT_DATE,
                lugar_emision TEXT DEFAULT 'SAN LUIS, ARGENTINA',
                formato TEXT DEFAULT 'PDF',
                ruta_archivo TEXT,
                hash_verificacion TEXT,
                
                FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id),
                UNIQUE(id_liquidacion)
            )
        ''')
        print("   ✅ Tabla 'Recibos' creada")
        
        # 3. Insertar configuración inicial
        print("\n📝 INSERTANDO CONFIGURACIÓN INICIAL...")
        
        config_conceptos = [
            # CONCEPTOS BASE
            ('Asignación al Grado', 'ASIG_GRADO', 'BASE', 100.0, 0, 1, 1, '', 1),
            ('Escalafón por Antigüedad (2% por año)', 'ANTIGUEDAD', 'PORCENTAJE', 2.0, 0, 1, 2, 'basico * 0.02 * antiguedad', 1),
            ('Riesgo Nocturno', 'RIESGO_NOCT', 'PORCENTAJE', 10.0, 0, 0, 3, 'basico * 0.10', 1),
            
            # TÍTULOS
            ('Título Profesional 15%', 'TIT_PROF_15', 'PORCENTAJE', 15.0, 0, 0, 10, 'basico * 0.15', 1),
            ('Adicional Título Profesional 35%', 'ADIC_TIT_PROF_35', 'PORCENTAJE', 35.0, 0, 0, 11, 'basico * 0.35', 1),
            ('Título Terciario 4 años 12%', 'TIT_TERC_4_12', 'PORCENTAJE', 12.0, 0, 0, 12, 'basico * 0.12', 1),
            ('Adicional Título Terciario 4 años 28%', 'ADIC_TIT_TERC_4_28', 'PORCENTAJE', 28.0, 0, 0, 13, 'basico * 0.28', 1),
            ('Título Terciario 3 años 9%', 'TIT_TERC_3_9', 'PORCENTAJE', 9.0, 0, 0, 14, 'basico * 0.09', 1),
            ('Adicional Título Terciario 3 años 11%', 'ADIC_TIT_TERC_3_11', 'PORCENTAJE', 11.0, 0, 0, 15, 'basico * 0.11', 1),
            ('Título Secundario 5%', 'TIT_SEC_5', 'PORCENTAJE', 5.0, 0, 0, 16, 'basico * 0.05', 1),
            ('Adicional Título Secundario 12.5%', 'ADIC_TIT_SEC_12_5', 'PORCENTAJE', 12.5, 0, 0, 17, 'basico * 0.125', 1),
            ('Capacitación Primario 3%', 'CAP_PRIM_3', 'PORCENTAJE', 3.0, 0, 0, 18, 'basico * 0.03', 1),
            ('Adicional Capacitación Primario 7%', 'ADIC_CAP_PRIM_7', 'PORCENTAJE', 7.0, 0, 0, 19, 'basico * 0.07', 1),
            
            # ADICIONALES REMUNERATIVOS
            ('Adicional Rem. 9/314', 'ADIC_9_314', 'FIJO', 0, 0, 0, 20, '', 1),
            ('Adicional Rem. 9/315', 'ADIC_9_315', 'FIJO', 0, 0, 0, 21, '', 1),
            ('Adicional Rem. 9/316', 'ADIC_9_316', 'FIJO', 0, 0, 0, 22, '', 1),
            ('Adicional Rem. 9/313', 'ADIC_9_313', 'FIJO', 0, 0, 0, 23, '', 1),
            
            # DECRETOS ESPECÍFICOS
            ('Decreto N° 4/3 75%', 'DCTO_4_3', 'PORCENTAJE', 75.0, 0, 0, 30, 'asignacion_grado * 0.75', 1),
            ('Decreto N° 1950/3 20%', 'DCTO_1950_3', 'PORCENTAJE', 20.0, 0, 0, 31, 'basico * 0.20', 1),
            ('Decreto N° 621/3 40%', 'DCTO_621_3', 'PORCENTAJE', 40.0, 0, 0, 32, 'basico * 0.40', 1),
            
            # ESPECIALIZACIONES
            ('Especialización Dcto 1170/3', 'ESP_1170_3', 'FIJO', 0, 0, 0, 40, '', 1),
            
            # DESCUENTOS
            ('Aporte Jubilatorio (11%)', 'APORTE_JUB', 'PORCENTAJE', 11.0, 0, 1, 90, 'total_bruto * 0.11', 1),
            ('Obra Social (3%)', 'OBRA_SOC', 'PORCENTAJE', 3.0, 0, 1, 91, 'total_bruto * 0.03', 1),
            ('Aporte Sindical (2.5%)', 'SINDICAL', 'PORCENTAJE', 2.5, 0, 0, 92, 'total_bruto * 0.025', 1)
        ]
        
        cursor.executemany('''
            INSERT OR REPLACE INTO Config_Liquidacion 
            (concepto, codigo, tipo, porcentaje_base, valor_fijo, aplica_automatico, orden_calculo, formula, activo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', config_conceptos)
        
        print(f"   ✅ {len(config_conceptos)} conceptos configurados")
        
        # 4. Crear índices para mejor rendimiento
        print("\n⚡ CREANDO ÍNDICES PARA MEJOR RENDIMIENTO...")
        
        indices = [
            "CREATE INDEX IF NOT EXISTS idx_liquidaciones_personal ON Liquidaciones(id_personal)",
            "CREATE INDEX IF NOT EXISTS idx_liquidaciones_periodo ON Liquidaciones(periodo)",
            "CREATE INDEX IF NOT EXISTS idx_liquidaciones_estado ON Liquidaciones(estado)",
            "CREATE INDEX IF NOT EXISTS idx_detalle_liquidacion ON Detalle_Liquidacion(id_liquidacion)",
            "CREATE INDEX IF NOT EXISTS idx_config_codigo ON Config_Liquidacion(codigo)",
            "CREATE INDEX IF NOT EXISTS idx_recibos_liquidacion ON Recibos(id_liquidacion)"
        ]
        
        for idx_sql in indices:
            cursor.execute(idx_sql)
        
        print("   ✅ Índices creados")
        
        conn.commit()
        
        # 5. Verificar la actualización
        print("\n🔍 VERIFICANDO ACTUALIZACIÓN...")
        
        cursor.execute("SELECT COUNT(*) FROM Config_Liquidacion")
        conceptos_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'")
        tablas_count = cursor.fetchone()[0]
        
        print(f"   • Tablas en la base de datos: {tablas_count}")
        print(f"   • Conceptos de liquidación: {conceptos_count}")
        
        print("\n" + "=" * 60)
        print("✅ ESQUEMA DE LIQUIDACIONES ACTUALIZADO EXITOSAMENTE")
        print("\n📋 TABLAS CREADAS:")
        print("   1. Liquidaciones - Liquidaciones principales")
        print("   2. Detalle_Liquidacion - Detalle de cada concepto")
        print("   3. Config_Liquidacion - Configuración de conceptos")
        print("   4. Recibos - Recibos de sueldo generados")
        
        return True
        
    except Exception as e:
        print(f"❌ Error al actualizar el esquema: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    print("🚀 ACTUALIZACIÓN DEL SISTEMA DE LIQUIDACIONES")
    print("=" * 60)
    
    if actualizar_esquema_liquidaciones():
        print("\n🎯 PRÓXIMOS PASOS:")
        print("   1. Ejecutar: python sistema_empleados.py")
        print("   2. El botón '💰 Calcular Liquidación' ahora funcionará")
        print("   3. Podrás generar recibos de sueldo")
    else:
        print("\n❌ La actualización falló. Verifica los errores arriba.")