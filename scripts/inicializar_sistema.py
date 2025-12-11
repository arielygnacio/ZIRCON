import sqlite3
import os
import pandas as pd
from datetime import datetime
import traceback

class SistemaInicializacion:
    def __init__(self):
        self.db_path = 'liquidaciones.db'
        self.conn = None
        
    def eliminar_db_existente(self):
        """Eliminar base de datos existente"""
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
                print("🗑️  Base de datos anterior eliminada")
                return True
            except Exception as e:
                print(f"⚠️  No se pudo eliminar la BD: {e}")
                return False
        return True
    
    def crear_conexion(self):
        """Crear nueva conexión a base de datos"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.row_factory = sqlite3.Row
            print("🔗 Conexión a base de datos creada")
            return True
        except Exception as e:
            print(f"❌ Error al conectar: {e}")
            return False
    
    def ejecutar_schema(self):
        """Ejecutar schema completo"""
        try:
            with open('sql/schema_completo.sql', 'r', encoding='utf-8') as f:
                schema = f.read()
            
            cursor = self.conn.cursor()
            cursor.executescript(schema)
            self.conn.commit()
            print("✅ Esquema de base de datos creado")
            return True
            
        except Exception as e:
            print(f"❌ Error en schema: {e}")
            return False
    
    def importar_escala_salarial(self):
        """Importar escala salarial desde Excel"""
        try:
            archivo = 'data/ESCALA SALARIAL.xlsx'
            if not os.path.exists(archivo):
                print(f"❌ Archivo no encontrado: {archivo}")
                return False
            
            print("\n📥 IMPORTANDO ESCALA SALARIAL...")
            df = pd.read_excel(archivo)
            
            # Limpiar nombres de columnas
            df.columns = [str(col).strip() for col in df.columns]
            
            # Primero, obtener mapeo de conceptos
            cursor = self.conn.execute('SELECT id, nombre_largo FROM Conceptos_Salariales')
            conceptos_map = {row['nombre_largo']: row['id'] for row in cursor.fetchall()}
            
            # Importar cada jerarquía
            total_jerarquias = 0
            total_conceptos = 0
            
            for idx, row in df.iterrows():
                try:
                    jerarquia = str(row['JERARQUIA']).strip()
                    
                    # Insertar escala
                    self.conn.execute('''
                        INSERT OR REPLACE INTO Escalas_Salariales 
                        (jerarquia, asignacion_al_grado, indice_coeficiente)
                        VALUES (?, ?, ?)
                    ''', (
                        jerarquia,
                        float(row['Asigancion al Grado']),
                        float(row['INDICE (Tabla de Coeficientes)'])
                    ))
                    
                    # Obtener ID de la escala recién insertada
                    cursor = self.conn.execute('SELECT id FROM Escalas_Salariales WHERE jerarquia = ?', (jerarquia,))
                    escala_id = cursor.fetchone()['id']
                    
                    # Insertar valores para cada concepto
                    for col in df.columns:
                        if col not in ['JERARQUIA', 'Asigancion al Grado', 'INDICE (Tabla de Coeficientes)']:
                            concepto_id = conceptos_map.get(col)
                            if concepto_id and pd.notna(row[col]):
                                try:
                                    valor = float(row[col])
                                    self.conn.execute('''
                                        INSERT OR REPLACE INTO Valores_Jerarquia 
                                        (id_escala, id_concepto, valor_real)
                                        VALUES (?, ?, ?)
                                    ''', (escala_id, concepto_id, valor))
                                    total_conceptos += 1
                                except:
                                    continue  # Saltar valores no numéricos
                    
                    total_jerarquias += 1
                    print(f"   ✓ {jerarquia}")
                    
                except Exception as e:
                    print(f"   ✗ Error en fila {idx}: {e}")
                    continue
            
            self.conn.commit()
            print(f"\n✅ Importadas {total_jerarquias} jerarquías con {total_conceptos} valores")
            return True
            
        except Exception as e:
            print(f"❌ Error importando escala: {e}")
            traceback.print_exc()
            return False
    
    def importar_personal(self):
        """Importar personal desde Excel"""
        try:
            archivo = 'data/personal.xlsx'
            if not os.path.exists(archivo):
                print(f"❌ Archivo no encontrado: {archivo}")
                return False
            
            print("\n📥 IMPORTANDO PERSONAL...")
            df = pd.read_excel(archivo)
            
            # Limpiar nombres de columnas
            df.columns = [str(col).strip() for col in df.columns]
            
            total_importados = 0
            errores = 0
            
            for idx, row in df.iterrows():
                try:
                    # Obtener datos básicos
                    documento = str(row['Nº DOCUMENTO']).strip() if pd.notna(row['Nº DOCUMENTO']) else ''
                    apellido = str(row['APELLIDO']).strip() if pd.notna(row['APELLIDO']) else ''
                    nombres = str(row['NOMBRES']).strip() if pd.notna(row['NOMBRES']) else ''
                    jerarquia = str(row['JERARQUIA']).strip() if pd.notna(row['JERARQUIA']) else ''
                    
                    # Validar datos mínimos
                    if not documento or not apellido:
                        errores += 1
                        continue
                    
                    # Buscar legajo (usar Nº CARGO si existe)
                    legajo = ''
                    if 'Nº CARGO' in df.columns and pd.notna(row['Nº CARGO']):
                        legajo = str(int(row['Nº CARGO'])) if pd.notna(row['Nº CARGO']) else f"TEMP_{idx}"
                    else:
                        legajo = f"TEMP_{idx}"
                    
                    # Obtener otros datos
                    cuil = str(row['CUIL']).strip() if 'CUIL' in df.columns and pd.notna(row['CUIL']) else ''
                    
                    # Fechas
                    fecha_ingreso = None
                    if 'FECHA ALTA' in df.columns and pd.notna(row['FECHA ALTA']):
                        fecha_ingreso = row['FECHA ALTA']
                        if isinstance(fecha_ingreso, pd.Timestamp):
                            fecha_ingreso = fecha_ingreso.date()
                    
                    fecha_nacimiento = None
                    if 'FECHA NACIM.' in df.columns and pd.notna(row['FECHA NACIM.']):
                        fecha_nacimiento = row['FECHA NACIM.']
                        if isinstance(fecha_nacimiento, pd.Timestamp):
                            fecha_nacimiento = fecha_nacimiento.date()
                    
                    # Buscar escala por jerarquía
                    escala_id = None
                    if jerarquia:
                        cursor = self.conn.execute(
                            'SELECT id FROM Escalas_Salariales WHERE jerarquia LIKE ?',
                            (f'%{jerarquia}%',)
                        )
                        resultado = cursor.fetchone()
                        if resultado:
                            escala_id = resultado['id']
                    
                    # Calcular antigüedad
                    antiguedad = 0
                    if fecha_ingreso:
                        try:
                            if isinstance(fecha_ingreso, str):
                                fecha_ing = datetime.strptime(fecha_ingreso, '%Y-%m-%d').date()
                            else:
                                fecha_ing = fecha_ingreso
                            
                            hoy = datetime.now().date()
                            antiguedad = hoy.year - fecha_ing.year
                            if hoy.month < fecha_ing.month or (hoy.month == fecha_ing.month and hoy.day < fecha_ing.day):
                                antiguedad -= 1
                        except:
                            antiguedad = 0
                    
                    # Insertar personal
                    self.conn.execute('''
                        INSERT OR REPLACE INTO Personal 
                        (legajo, documento, cuil, apellido, nombres, jerarquia,
                         id_escala_salarial, fecha_ingreso, fecha_nacimiento, antiguedad,
                         destino, funcion, horario, genero)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        legajo,
                        documento,
                        cuil,
                        apellido,
                        nombres,
                        jerarquia,
                        escala_id,
                        fecha_ingreso,
                        fecha_nacimiento,
                        antiguedad,
                        str(row.get('DESTINO ACTUAL ', '')).strip() if 'DESTINO ACTUAL ' in df.columns else '',
                        str(row.get('FUNCION', '')).strip() if 'FUNCION' in df.columns else '',
                        str(row.get('HORARIO', '')).strip() if 'HORARIO' in df.columns else '',
                        str(row.get('GENERO ', '')).strip() if 'GENERO ' in df.columns else ''
                    ))
                    
                    total_importados += 1
                    
                except Exception as e:
                    errores += 1
                    print(f"   ✗ Error fila {idx}: {e}")
                    continue
            
            self.conn.commit()
            print(f"\n✅ Personal importado: {total_importados} registros")
            if errores > 0:
                print(f"⚠️  Errores: {errores} registros no importados")
            return True
            
        except Exception as e:
            print(f"❌ Error importando personal: {e}")
            traceback.print_exc()
            return False
    
    def verificar_importacion(self):
        """Verificar resultados de la importación"""
        print("\n🔍 VERIFICANDO IMPORTACIÓN...")
        
        try:
            # Contar escalas
            cursor = self.conn.execute('SELECT COUNT(*) as total FROM Escalas_Salariales')
            escalas = cursor.fetchone()['total']
            print(f"📊 Escalas salariales: {escalas}")
            
            # Contar conceptos
            cursor = self.conn.execute('SELECT COUNT(*) as total FROM Conceptos_Salariales')
            conceptos = cursor.fetchone()['total']
            print(f"📋 Conceptos salariales: {conceptos}")
            
            # Contar valores
            cursor = self.conn.execute('SELECT COUNT(*) as total FROM Valores_Jerarquia')
            valores = cursor.fetchone()['total']
            print(f"💰 Valores por jerarquía: {valores}")
            
            # Contar personal
            cursor = self.conn.execute('SELECT COUNT(*) as total FROM Personal')
            personal = cursor.fetchone()['total']
            print(f"👥 Personal: {personal}")
            
            # Coincidencia jerarquías
            print("\n🎯 COINCIDENCIA JERARQUÍAS:")
            cursor = self.conn.execute('''
                SELECT p.jerarquia, COUNT(*) as cantidad,
                       CASE WHEN e.id IS NULL THEN 'SIN ESCALA' ELSE 'CON ESCALA' END as estado
                FROM Personal p
                LEFT JOIN Escalas_Salariales e ON p.jerarquia = e.jerarquia
                GROUP BY p.jerarquia, estado
                ORDER BY cantidad DESC
            ''')
            
            for row in cursor.fetchall():
                icon = "✅" if row['estado'] == 'CON ESCALA' else "⚠️ "
                print(f"   {icon} {row['jerarquia']}: {row['cantidad']} ({row['estado']})")
            
            return True
            
        except Exception as e:
            print(f"❌ Error verificando: {e}")
            return False
    
    def cerrar(self):
        """Cerrar conexión"""
        if self.conn:
            self.conn.close()
            print("\n🔒 Conexión cerrada")
    
    def ejecutar_completo(self):
        """Ejecutar todo el proceso de inicialización"""
        print("🚀 INICIALIZACIÓN COMPLETA DEL SISTEMA")
        print("=" * 50)
        
        # 1. Eliminar BD existente
        if not self.eliminar_db_existente():
            print("⚠️  Continuando con BD existente...")
        
        # 2. Crear conexión
        if not self.crear_conexion():
            return False
        
        # 3. Ejecutar schema
        if not self.ejecutar_schema():
            self.cerrar()
            return False
        
        # 4. Importar escala
        if not self.importar_escala_salarial():
            print("⚠️  Continuando sin escala salarial...")
        
        # 5. Importar personal
        if not self.importar_personal():
            print("⚠️  Continuando sin personal...")
        
        # 6. Verificar
        self.verificar_importacion()
        
        # 7. Cerrar
        self.cerrar()
        
        print("\n" + "=" * 50)
        print("🎉 INICIALIZACIÓN COMPLETADA!")
        print("\n📋 EJECUTA EL SISTEMA:")
        print("   python scripts/sistema_empleados.py")
        
        return True

# Ejecutar
if __name__ == "__main__":
    sistema = SistemaInicializacion()
    sistema.ejecutar_completo()