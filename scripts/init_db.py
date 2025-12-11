import sqlite3
import os
import pandas as pd
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path='liquidaciones.db'):
        self.db_path = db_path
        self.conn = None
        
    def conectar(self):
        """Conectar a la base de datos"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        return self.conn
    
    def crear_esquema_completo(self):
        """Crear esquema completo del sistema"""
        schema = '''
        -- ============= TABLAS PRINCIPALES =============
        
        -- ESCALAS SALARIALES (estructura base)
        CREATE TABLE IF NOT EXISTS Escalas_Salariales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jerarquia TEXT UNIQUE NOT NULL,
            asignacion_al_grado REAL NOT NULL,
            indice_coeficiente REAL NOT NULL,
            fecha_vigencia DATE DEFAULT CURRENT_DATE
        );
        
        -- CONCEPTOS SALARIALES (todos los conceptos del Excel)
        CREATE TABLE IF NOT EXISTS Conceptos_Salariales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT UNIQUE NOT NULL,
            nombre_corto TEXT NOT NULL,
            nombre_largo TEXT NOT NULL,
            tipo TEXT CHECK(tipo IN ('asignacion', 'bonificacion', 'decreto', 'adicional', 'titulo', 'especial')),
            porcentaje REAL DEFAULT 0,
            codigo_normativo TEXT,
            decreto_referencia TEXT,
            aplica_automatico BOOLEAN DEFAULT 0,
            orden_calculo INTEGER DEFAULT 99
        );
        
        -- VALORES POR JERARQUÍA (valores específicos para cada jerarquía)
        CREATE TABLE IF NOT EXISTS Valores_Jerarquia (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_escala INTEGER NOT NULL,
            id_concepto INTEGER NOT NULL,
            valor_real REAL,
            porcentaje_aplicado REAL,
            FOREIGN KEY (id_escala) REFERENCES Escalas_Salariales(id),
            FOREIGN KEY (id_concepto) REFERENCES Conceptos_Salariales(id),
            UNIQUE(id_escala, id_concepto)
        );
        
        -- PERSONAL
        CREATE TABLE IF NOT EXISTS Personal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            legajo TEXT UNIQUE,
            documento TEXT UNIQUE NOT NULL,
            cuil TEXT,
            apellido TEXT NOT NULL,
            nombres TEXT NOT NULL,
            id_escala_salarial INTEGER,
            jerarquia TEXT NOT NULL,
            fecha_ingreso DATE NOT NULL,
            fecha_nacimiento DATE,
            antiguedad INTEGER DEFAULT 0,
            destino TEXT,
            funcion TEXT,
            horario TEXT,
            genero TEXT,
            fecha_baja DATE,
            FOREIGN KEY (id_escala_salarial) REFERENCES Escalas_Salariales(id)
        );
        
        -- LIQUIDACIONES
        CREATE TABLE IF NOT EXISTS Liquidaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_personal INTEGER NOT NULL,
            periodo TEXT NOT NULL,  -- Formato: YYYY-MM
            fecha_liquidacion DATE DEFAULT CURRENT_DATE,
            total_bruto REAL DEFAULT 0,
            total_descuentos REAL DEFAULT 0,
            total_neto REAL DEFAULT 0,
            FOREIGN KEY (id_personal) REFERENCES Personal(id),
            UNIQUE(id_personal, periodo)
        );
        
        -- DETALLE LIQUIDACION (cada concepto aplicado)
        CREATE TABLE IF NOT EXISTS Detalle_Liquidacion (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_liquidacion INTEGER NOT NULL,
            id_concepto INTEGER NOT NULL,
            descripcion TEXT NOT NULL,
            monto REAL NOT NULL,
            porcentaje_aplicado REAL,
            tipo TEXT CHECK(tipo IN ('haber', 'descuento')),
            FOREIGN KEY (id_liquidacion) REFERENCES Liquidaciones(id),
            FOREIGN KEY (id_concepto) REFERENCES Conceptos_Salariales(id)
        );
        
        -- ============= INSERCIONES INICIALES =============
        
        -- Insertar escalas salariales básicas (se completarán con Excel)
        INSERT OR IGNORE INTO Escalas_Salariales (jerarquia, asignacion_al_grado, indice_coeficiente) VALUES
        ('Jefe de Policia', 0, 3.413331),
        ('Dir Inst Penales', 0, 3.413331),
        ('Sub Jefe de Policia', 0, 2.918567);
        
        -- Insertar TODOS los conceptos del Excel
        INSERT OR IGNORE INTO Conceptos_Salariales (codigo, nombre_corto, nombre_largo, tipo, porcentaje, decreto_referencia) VALUES
        -- ASIGNACIONES
        ('ASIG_BASE', 'Asignación Base', 'Asigancion al Grado', 'asignacion', 100.0, NULL),
        ('ESC_2P_ANUAL', 'Escalafón 2%', 'Escalafon (2%) por Año de Serv.', 'bonificacion', 2.0, NULL),
        ('RIESGO_10P', 'Riesgo Nocturno', 'Riesgo Nocturno (10%)', 'bonificacion', 10.0, NULL),
        
        -- DECRETOS ESPECÍFICOS
        ('DCTO_4_3_75P', 'Dcto 4/3 75%', 'Dcto N° 4/3 (SH) 75% (Enero 06´)', 'decreto', 75.0, '4/3'),
        ('DCTO_1950_3_20P', 'Dcto 1950/3 20%', 'Dcto N° 1950/3 (20%)  (Julio 05´)', 'decreto', 20.0, '1950/3'),
        ('DCTO_621_3_40P', 'Dcto 621/3 40%', 'Dcto N° 621/3 Art. 1° y 2° (40%) (Julio 12´) y Dcto 1217/3 JPOL', 'decreto', 40.0, '621/3'),
        ('DCTO_741_3', 'Dcto 741/3', 'Dcto N° 741/3 (Marzo 06´)', 'decreto', NULL, '741/3'),
        ('DCTO_174_3', 'Dcto 174/3', 'Dcto N° 174/3 (Febrero 07´)', 'decreto', NULL, '174/3'),
        
        -- ADICIONALES REMUNERATIVOS
        ('ADIC_2917_3', 'Adic. Rem. 2917/3', 'Adic. Rem. (Dcto N° 2917/3) Rec. De Serv.', 'adicional', NULL, '2917/3'),
        ('ADIC_9_314', 'Adic. Rem. 9/314', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 5/3 cod. 9/314', 'adicional', NULL, '4200/3'),
        ('ADIC_9_315', 'Adic. Rem. 9/315', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 73/1 cod. 9/315', 'adicional', NULL, '4200/3'),
        ('ADIC_9_316', 'Adic. Rem. 9/316', 'Adic. Rem. (Dcto N° 4200/3) Dcto N° 73/2 cod. 9/316', 'adicional', NULL, '4200/3'),
        ('ADIC_9_313', 'Adic. Rem. 9/313', 'Adic. Rem. (Dcto N° 4281/3) ART N° 1 inc. b) cod. 9/313', 'adicional', NULL, '4281/3'),
        
        -- TÍTULOS
        ('TIT_PROF_15P', 'Título Prof. 15%', 'Titulo 15 % Profesional', 'titulo', 15.0, NULL),
        ('ADIC_TIT_PROF_35P', 'Adic. Título Prof. 35%', 'Adic. Titulo 35,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 35.0, '1170/3'),
        ('TIT_TERC_4_12P', 'Título Ter.4a 12%', 'Titulo 12 % Terciario 4 años', 'titulo', 12.0, NULL),
        ('ADIC_TIT_TERC_4_28P', 'Adic. Título Ter.4a 28%', 'Adic. Titulo 28,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 28.0, '1170/3'),
        ('TIT_TERC_3_9P', 'Título Ter.3a 9%', 'Titulo 9% Terciario 3 años', 'titulo', 9.0, NULL),
        ('ADIC_TIT_TERC_3_11P', 'Adic. Título Ter.3a 11%', 'Adic. Titulo 11,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 11.0, '1170/3'),
        ('TIT_SEC_5P', 'Título Sec. 5%', 'Titulo 5% Secundario', 'titulo', 5.0, NULL),
        ('ADIC_TIT_SEC_12_5P', 'Adic. Título Sec. 12.5%', 'Adic. Titulo 12,50% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 12.5, '1170/3'),
        ('CAP_PRIM_3P', 'Capacitación Prim. 3%', 'Capacitacion 3% Primario', 'titulo', 3.0, NULL),
        ('ADIC_CAP_PRIM_7P', 'Adic. Capac. Prim. 7%', 'Adic. Titulo 7,00% Dcto N° 1170/3 Art. 4° b) (Abril 16´)', 'titulo', 7.0, '1170/3'),
        
        -- ESPECIALIZACIONES Y OTROS
        ('ESP_1170_3', 'Especialización', 'Especialización Dcto N° 1170/3 Art. 6° (Abril 16´)', 'especial', NULL, '1170/3'),
        ('DCTO_722_3', 'Dcto 722/3', 'Dcto N° 722/3 Art. 4° (Marzo 21´) AY2020 Dcto 619/2 - 9/256 - C9256', 'decreto', NULL, '722/3'),
        ('DCTO_590_3', 'Dcto 590/3', 'Dcto N° 590/3 Art. 3° (Marzo 24´)', 'decreto', NULL, '590/3'),
        ('DCTO_1458_3', 'Dcto 1458/3', 'Dcto N° 1458/3 (Mayo-Julio 24´)', 'decreto', NULL, '1458/3');
        
        -- ÍNDICE
        ('INDICE', 'Índice Coef.', 'INDICE (Tabla de Coeficientes)', 'especial', NULL, NULL);
        '''
        
        try:
            cursor = self.conn.cursor()
            cursor.executescript(schema)
            self.conn.commit()
            print("✅ Esquema completo creado exitosamente")
        except Exception as e:
            print(f"❌ Error al crear esquema: {e}")
    
    def importar_escala_salarial(self):
        """Importar ESCALA SALARIAL completa"""
        try:
            archivo = 'data/ESCALA SALARIAL.xlsx'
            if not os.path.exists(archivo):
                print(f"❌ Archivo no encontrado: {archivo}")
                return
            
            print(f"\n📥 IMPORTANDO ESCALA SALARIAL...")
            df = pd.read_excel(archivo)
            
            # Limpiar nombres de columnas
            df.columns = [str(col).strip() for col in df.columns]
            
            # 1. Primero, importar las escalas base
            print("  1. Importando escalas base...")
            for idx, row in df.iterrows():
                jerarquia = str(row['JERARQUIA']).strip()
                asignacion_base = float(row['Asigancion al Grado']) if pd.notna(row['Asigancion al Grado']) else 0
                indice = float(row['INDICE (Tabla de Coeficientes)']) if pd.notna(row['INDICE (Tabla de Coeficientes)']) else 1.0
                
                # Insertar/actualizar escala
                self.conn.execute('''
                    INSERT OR REPLACE INTO Escalas_Salariales 
                    (jerarquia, asignacion_al_grado, indice_coeficiente)
                    VALUES (?, ?, ?)
                ''', (jerarquia, asignacion_base, indice))
            
            # 2. Obtener mapeo de escalas
            cursor = self.conn.execute('SELECT id, jerarquia FROM Escalas_Salariales')
            escalas_map = {row['jerarquia']: row['id'] for row in cursor.fetchall()}
            
            # 3. Obtener mapeo de conceptos
            cursor = self.conn.execute('SELECT id, nombre_largo FROM Conceptos_Salariales')
            conceptos_map = {row['nombre_largo']: row['id'] for row in cursor.fetchall()}
            
            # 4. Importar valores por jerarquía
            print("  2. Importando valores por concepto y jerarquía...")
            conceptos_importados = 0
            
            # Mapeo de columnas a conceptos (basado en nombre_largo)
            for col in df.columns:
                if col not in ['JERARQUIA', 'INDICE (Tabla de Coeficientes)']:
                    concepto_id = conceptos_map.get(col)
                    
                    if concepto_id:
                        for idx, row in df.iterrows():
                            jerarquia = str(row['JERARQUIA']).strip()
                            escala_id = escalas_map.get(jerarquia)
                            valor = row[col]
                            
                            if pd.notna(valor) and escala_id:
                                try:
                                    valor_num = float(valor)
                                    self.conn.execute('''
                                        INSERT OR REPLACE INTO Valores_Jerarquia 
                                        (id_escala, id_concepto, valor_real)
                                        VALUES (?, ?, ?)
                                    ''', (escala_id, concepto_id, valor_num))
                                    conceptos_importados += 1
                                except:
                                    # Si no es numérico, guardar como porcentaje?
                                    pass
            
            self.conn.commit()
            print(f"✅ Escala salarial importada: {len(df)} jerarquías, {conceptos_importados} valores")
            
            # Mostrar resumen
            print("\n📊 RESUMEN DE IMPORTACIÓN:")
            cursor = self.conn.execute('SELECT COUNT(*) as total FROM Escalas_Salariales')
            print(f"   • Escalas: {cursor.fetchone()['total']}")
            
            cursor = self.conn.execute('SELECT COUNT(DISTINCT id_concepto) as total FROM Valores_Jerarquia')
            print(f"   • Conceptos con valores: {cursor.fetchone()['total']}")
            
        except Exception as e:
            print(f"❌ Error al importar escala salarial: {e}")
            import traceback
            traceback.print_exc()
    
    def importar_personal(self):
        """Importar PERSONAL completo"""
        try:
            archivo = 'data/personal.xlsx'
            if not os.path.exists(archivo):
                print(f"❌ Archivo no encontrado: {archivo}")
                return
            
            print(f"\n📥 IMPORTANDO PERSONAL...")
            df = pd.read_excel(archivo)
            
            # Limpiar nombres de columnas
            df.columns = [str(col).strip() for col in df.columns]
            
            # Mapear columnas del Excel a nuestra estructura
            mapeo_columnas = {
                'Nº DOCUMENTO': 'documento',
                'APELLIDO': 'apellido', 
                'NOMBRES': 'nombres',
                'JERARQUIA': 'jerarquia',
                'CUIL': 'cuil',
                'FECHA ALTA': 'fecha_ingreso',
                'FECHA NACIM.': 'fecha_nacimiento',
                'DESTINO ACTUAL ': 'destino',
                'FUNCION': 'funcion',
                'HORARIO': 'horario',
                'GENERO ': 'genero'
            }
            
            # Buscar posible columna de legajo
            posibles_legajos = ['Nº CARGO', 'LEGAJO', 'NRO ']
            columna_legajo = None
            for col in posibles_legajos:
                if col in df.columns:
                    columna_legajo = col
                    break
            
            personal_importado = 0
            
            for idx, row in df.iterrows():
                try:
                    # Construir datos básicos
                    datos = {}
                    for col_excel, col_db in mapeo_columnas.items():
                        if col_excel in df.columns and pd.notna(row[col_excel]):
                            datos[col_db] = str(row[col_excel]).strip()
                        else:
                            datos[col_db] = ''
                    
                    # Legajo
                    if columna_legajo:
                        datos['legajo'] = str(row[columna_legajo]).strip() if pd.notna(row[columna_legajo]) else f"TEMP_{idx}"
                    else:
                        datos['legajo'] = f"TEMP_{idx}"
                    
                    # Verificar datos mínimos
                    if not datos['documento'] or not datos['apellido']:
                        print(f"⚠️  Fila {idx}: Sin documento o apellido, saltando...")
                        continue
                    
                    # Buscar escala salarial por jerarquía
                    jerarquia_limpia = datos['jerarquia'].strip()
                    cursor = self.conn.execute(
                        'SELECT id FROM Escalas_Salariales WHERE jerarquia LIKE ?',
                        (f'%{jerarquia_limpia}%',)
                    )
                    
                    escala = cursor.fetchone()
                    id_escala = escala['id'] if escala else None
                    
                    # Calcular antigüedad si hay fecha de ingreso
                    antiguedad = 0
                    if datos['fecha_ingreso']:
                        try:
                            if isinstance(datos['fecha_ingreso'], str):
                                fecha_ing = datetime.strptime(datos['fecha_ingreso'], '%Y-%m-%d')
                            else:
                                fecha_ing = datos['fecha_ingreso']
                            
                            hoy = datetime.now()
                            antiguedad = hoy.year - fecha_ing.year
                            if hoy.month < fecha_ing.month or (hoy.month == fecha_ing.month and hoy.day < fecha_ing.day):
                                antiguedad -= 1
                        except:
                            antiguedad = 0
                    
                    # Insertar/actualizar personal
                    self.conn.execute('''
                        INSERT OR REPLACE INTO Personal 
                        (legajo, documento, cuil, apellido, nombres, id_escala_salarial, 
                         jerarquia, fecha_ingreso, fecha_nacimiento, antiguedad,
                         destino, funcion, horario, genero)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        datos['legajo'],
                        datos['documento'],
                        datos['cuil'],
                        datos['apellido'],
                        datos['nombres'],
                        id_escala,
                        datos['jerarquia'],
                        datos['fecha_ingreso'],
                        datos['fecha_nacimiento'],
                        antiguedad,
                        datos['destino'],
                        datos['funcion'],
                        datos['horario'],
                        datos['genero']
                    ))
                    
                    personal_importado += 1
                    
                except Exception as e:
                    print(f"⚠️  Error en fila {idx}: {e}")
                    continue
            
            self.conn.commit()
            print(f"✅ Personal importado: {personal_importado} registros")
            
            # Mostrar resumen
            print("\n👥 RESUMEN PERSONAL:")
            cursor = self.conn.execute('''
                SELECT jerarquia, COUNT(*) as cantidad 
                FROM Personal 
                GROUP BY jerarquia 
                ORDER BY cantidad DESC
            ''')
            
            for row in cursor.fetchall():
                print(f"   • {row['jerarquia']}: {row['cantidad']}")
            
        except Exception as e:
            print(f"❌ Error al importar personal: {e}")
            import traceback
            traceback.print_exc()
    
    def verificar_importacion(self):
        """Verificar que la importación fue correcta"""
        print("\n🔍 VERIFICANDO IMPORTACIÓN...")
        
        # Verificar escalas
        cursor = self.conn.execute('''
            SELECT COUNT(*) as total, 
                   COUNT(DISTINCT jerarquia) as jerarquias_unicas
            FROM Escalas_Salariales
        ''')
        escalas = cursor.fetchone()
        print(f"📊 Escalas salariales: {escalas['total']} registros, {escalas['jerarquias_unicas']} jerarquías únicas")
        
        # Verificar conceptos
        cursor = self.conn.execute('SELECT COUNT(*) as total FROM Conceptos_Salariales')
        print(f"📋 Conceptos salariales: {cursor.fetchone()['total']}")
        
        # Verificar valores por jerarquía
        cursor = self.conn.execute('''
            SELECT COUNT(*) as total_valores,
                   COUNT(DISTINCT id_escala) as escalas_con_valores,
                   COUNT(DISTINCT id_concepto) as conceptos_con_valores
            FROM Valores_Jerarquia
        ''')
        valores = cursor.fetchone()
        print(f"💰 Valores por jerarquía: {valores['total_valores']} valores")
        print(f"   • Escalas con valores: {valores['escalas_con_valores']}")
        print(f"   • Conceptos con valores: {valores['conceptos_con_valores']}")
        
        # Verificar personal
        cursor = self.conn.execute('SELECT COUNT(*) as total FROM Personal')
        print(f"👥 Personal: {cursor.fetchone()['total']} registros")
        
        # Verificar coincidencia jerarquías
        cursor = self.conn.execute('''
            SELECT p.jerarquia, COUNT(*) as cantidad,
                   CASE WHEN e.id IS NULL THEN 'SIN ESCALA' ELSE 'CON ESCALA' END as estado
            FROM Personal p
            LEFT JOIN Escalas_Salariales e ON p.jerarquia LIKE '%' || e.jerarquia || '%'
            GROUP BY p.jerarquia, estado
            ORDER BY cantidad DESC
        ''')
        
        print("\n🎯 COINCIDENCIA JERARQUÍAS:")
        for row in cursor.fetchall():
            icon = "✅" if row['estado'] == 'CON ESCALA' else "⚠️ "
            print(f"   {icon} {row['jerarquia']}: {row['cantidad']} ({row['estado']})")
    
    def cerrar(self):
        """Cerrar conexión a la base de datos"""
        if self.conn:
            self.conn.close()
            print("\n🔒 Conexión a base de datos cerrada")

# Ejecutar inicialización completa
if __name__ == "__main__":
    print("🚀 INICIALIZACIÓN COMPLETA DEL SISTEMA")
    print("=" * 50)
    
    db = DatabaseManager()
    db.conectar()
    db.crear_esquema_completo()
    db.importar_escala_salarial()
    db.importar_personal()
    db.verificar_importacion()
    db.cerrar()
    
    print("\n" + "=" * 50)
    print("🎉 INICIALIZACIÓN COMPLETADA")
    print("\n📋 PRÓXIMOS PASOS:")
    print("1. Ejecutar sistema de empleados: python scripts/sistema_empleados.py")
    print("2. Revisar la verificación de importación arriba")
    print("3. Si hay advertencias ⚠️, ajustar los mapeos de jerarquías")