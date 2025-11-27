# scripts/calculadora_liquidaciones.py
import sqlite3
import pandas as pd
from datetime import datetime
import os

class CalculadoraLiquidacion:
    def __init__(self, db_path):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        
    def calcular_escalafon(self, fecha_ingreso):
        """Calcula años y días de escalafón desde la fecha de ingreso"""
        if not fecha_ingreso:
            return 0, 0
            
        hoy = datetime.now().date()
        
        # Convertir fecha_ingreso a objeto date
        if isinstance(fecha_ingreso, str):
            try:
                fecha_ingreso = datetime.strptime(fecha_ingreso, '%Y-%m-%d').date()
            except ValueError:
                return 0, 0
        
        # Calcular diferencia total en días
        dias_totales = (hoy - fecha_ingreso).days
        
        if dias_totales <= 0:
            return 0, 0
            
        # Calcular años completos y días restantes
        años = dias_totales // 365
        dias_restantes = dias_totales % 365
        
        return años, dias_restantes
    
    def obtener_escala_salarial(self, id_escala_salarial):
        """Obtiene escala salarial por ID"""
        query = "SELECT * FROM Escalas_Salariales WHERE id = ?"
        try:
            df = pd.read_sql_query(query, self.conn, params=[id_escala_salarial])
            return df.iloc[0] if not df.empty else None
        except Exception as e:
            print(f"Error buscando escala ID {id_escala_salarial}: {e}")
            return None
    
    def calcular_conceptos_variables(self, asignacion_grado, años_escalafon, dias_escalafon, porcentaje_titulo):
        """Calcula conceptos que dependen de porcentajes sobre asignación al grado"""
        
        # Escalafón proporcional
        escalafon_anual = asignacion_grado * años_escalafon * 0.02
        escalafon_dias = asignacion_grado * (dias_escalafon / 365.25) * 0.02
        total_escalafon = escalafon_anual + escalafon_dias
        
        # Título (usando porcentaje_titulo de la base de datos)
        titulo = asignacion_grado * (porcentaje_titulo / 100) if porcentaje_titulo else 0
        
        # Riesgo Nocturno (10% fijo)
        riesgo_nocturno = asignacion_grado * 0.10
        
        # Dcto 1950/3 (20% fijo)
        dcto_1950 = asignacion_grado * 0.20
        
        return {
            'escalafon': total_escalafon,
            'titulo': titulo,
            'riesgo_nocturno': riesgo_nocturno,
            'dcto_1950': dcto_1950
        }
    
    def liquidar_personal(self, legajo, periodo):
        """Calcula la liquidación completa para personal policial"""
        
        try:
            # 1. Obtener datos del personal con JOIN CORREGIDO
            query_personal = """
            SELECT p.*, es.jerarquia, es.asignacion_al_grado
            FROM Personal p 
            LEFT JOIN Escalas_Salariales es ON p.id_escala_salarial = es.id 
            WHERE p.legajo = ?
            """
            personal_df = pd.read_sql_query(query_personal, self.conn, params=[legajo])
            
            if personal_df.empty:
                return {"error": f"Personal con legajo {legajo} no encontrado"}
            
            personal = personal_df.iloc[0]
            
            # Verificar que tiene escala salarial asignada
            if pd.isna(personal['id_escala_salarial']) or not personal['asignacion_al_grado']:
                return {"error": f"Personal sin escala salarial asignada"}
            
            # 2. Calcular años y días de escalafón
            años_escalafon, dias_escalafon = self.calcular_escalafon(personal['fecha_ingreso'])
            
            # 3. Obtener asignación al grado
            asignacion_grado = personal['asignacion_al_grado']
            
            # 4. Calcular conceptos variables
            conceptos_variables = self.calcular_conceptos_variables(
                asignacion_grado, años_escalafon, dias_escalafon, personal['porcentaje_titulo']
            )
            
            # 5. Calcular adicionales fijos (por ahora vacío)
            adicionales_fijos = {}
            
            # 6. Calcular totales
            total_conceptos_variables = sum(conceptos_variables.values())
            total_adicionales_fijos = sum(adicionales_fijos.values())
            total_haberes = asignacion_grado + total_conceptos_variables + total_adicionales_fijos
            
            # 7. Estructurar resultado - CORREGIDO
            jerarquia_limpia = str(personal['jerarquia']).split('\n')[0].strip()
            
            liquidacion = {
                'legajo': legajo,
                'nombre': f"{personal['apellido']}, {personal['nombre']}",
                'jerarquia': jerarquia_limpia,
                'periodo': periodo,
                'años_escalafon': años_escalafon,
                'dias_escalafon': dias_escalafon,
                'sueldo_basico': asignacion_grado,
                'conceptos_variables': conceptos_variables,
                'adicionales_fijos': adicionales_fijos,
                'total_conceptos_variables': total_conceptos_variables,
                'total_adicionales_fijos': total_adicionales_fijos,
                'total_haberes': total_haberes,
                'fecha_calculo': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return liquidacion
            
        except Exception as e:
            return {"error": f"Error en liquidación: {str(e)}"}
    
    def cerrar_conexion(self):
        """Cierra la conexión a la base de datos"""
        self.conn.close()

# Función de prueba
def probar_calculadora():
    db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
    
    # Verificar que la base de datos existe
    if not os.path.exists(db_path):
        print(f"❌ ERROR: No se encuentra la base de datos en {db_path}")
        return
    
    calculadora = CalculadoraLiquidacion(db_path)
    
    # Listar personal disponible
    try:
        query_personal = """
        SELECT p.legajo, p.apellido, p.nombre, es.jerarquia, es.asignacion_al_grado
        FROM Personal p 
        LEFT JOIN Escalas_Salariales es ON p.id_escala_salarial = es.id 
        LIMIT 5
        """
        personal = pd.read_sql_query(query_personal, calculadora.conn)
        
        print("👥 PERSONAL ACTIVO DISPONIBLE:")
        for _, persona in personal.iterrows():
            print(f"  - Legajo: {persona['legajo']}, Nombre: {persona['apellido']}, {persona['nombre']}, Jerarquía: {persona['jerarquia']}, Sueldo Base: ${persona['asignacion_al_grado']:,.2f}")
        
        # Probar con el primer personal
        if not personal.empty:
            primer_legajo = personal.iloc[0]['legajo']
            print(f"\n🧪 PROBANDO CON LEGAJO: {primer_legajo}")
            
            resultado = calculadora.liquidar_personal(primer_legajo, '2024-03')
            
            print("\n🔍 RESULTADO DE LIQUIDACIÓN:")
            if 'error' in resultado:
                print(f"❌ ERROR: {resultado['error']}")
            else:
                print(f"✅ LIQUIDACIÓN EXITOSA!")
                print(f"   Personal: {resultado['nombre']}")
                print(f"   Jerarquía: {resultado['jerarquia']}")
                print(f"   Años escalafón: {resultado['años_escalafon']} años, {resultado['dias_escalafon']} días")
                print(f"   Sueldo básico: ${resultado['sueldo_basico']:,.2f}")
                
                print("\n📊 CONCEPTOS VARIABLES:")
                for concepto, valor in resultado['conceptos_variables'].items():
                    print(f"   - {concepto}: ${valor:,.2f}")
                
                print(f"\n💰 TOTAL HABERES: ${resultado['total_haberes']:,.2f}")
    
    except Exception as e:
        print(f"❌ Error en consulta: {e}")
    
    calculadora.cerrar_conexion()

if __name__ == "__main__":
    probar_calculadora()