import sqlite3
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
import json

class LiquidacionCore:
    """Motor central para cálculos de liquidaciones"""
    
    def __init__(self, db_path='liquidaciones.db'):
        self.db_path = db_path
        self.conn = None
        self.conectar()
    
    def conectar(self):
        """Conectar a la base de datos"""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        return self.conn
    
    def cerrar(self):
        """Cerrar conexión"""
        if self.conn:
            self.conn.close()
    
    def obtener_datos_empleado(self, empleado_id):
        """Obtener todos los datos necesarios del empleado"""
        cursor = self.conn.cursor()
        
        # Obtener datos básicos del empleado
        cursor.execute('''
            SELECT p.*, e.jerarquia as jerarquia_escala,
                   e.asignacion_al_grado, e.indice_coeficiente
            FROM Personal p
            LEFT JOIN Escalas_Salariales e ON p.id_escala_salarial = e.id
            WHERE p.id = ?
        ''', (empleado_id,))
        
        empleado = cursor.fetchone()
        
        if not empleado:
            return None
        
        # Convertir a diccionario
        empleado_dict = dict(empleado)
        
        # Obtener conceptos salariales del empleado
        cursor.execute('''
            SELECT cs.nombre_corto, vj.valor_real
            FROM Valores_Jerarquia vj
            JOIN Conceptos_Salariales cs ON vj.id_concepto = cs.id
            WHERE vj.id_escala = ?
        ''', (empleado_dict['id_escala_salarial'],))
        
        conceptos = cursor.fetchall()
        empleado_dict['conceptos'] = {row['nombre_corto']: float(row['valor_real']) for row in conceptos}
        
        return empleado_dict
    
    def calcular_liquidacion(self, empleado_id, periodo, conceptos_aplicar=None):
        """
        Calcular liquidación completa para un empleado
        
        Args:
            empleado_id: ID del empleado
            periodo: Período en formato YYYY-MM
            conceptos_aplicar: Lista de códigos de conceptos a aplicar (None = todos automáticos)
        
        Returns:
            dict con la liquidación calculada
        """
        # 1. Obtener datos del empleado
        empleado = self.obtener_datos_empleado(empleado_id)
        if not empleado:
            raise ValueError(f"Empleado con ID {empleado_id} no encontrado")
        
        # 2. Obtener configuración de conceptos
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM Config_Liquidacion 
            WHERE activo = 1 
            ORDER BY orden_calculo
        ''')
        config_conceptos = [dict(row) for row in cursor.fetchall()]
        
        # 3. Inicializar estructura de liquidación
        basico = float(empleado.get('asignacion_al_grado', 0))
        antiguedad_anios = empleado.get('antiguedad', 0)
        
        liquidacion = {
            'id_personal': empleado_id,
            'periodo': periodo,
            'fecha_liquidacion': date.today().isoformat(),
            'basico': basico,
            'asignacion_grado': basico,
            'antiguedad_anios': antiguedad_anios,
            'detalles': [],
            'haberes': [],
            'descuentos': [],
            'totales': {
                'basico': 0,
                'haberes': 0,
                'adicionales': 0,
                'bonificaciones': 0,
                'descuentos': 0,
                'bruto': 0,
                'neto': 0
            }
        }
        
        # 4. Calcular cada concepto según configuración
        for concepto in config_conceptos:
            codigo = concepto['codigo']
            tipo = concepto['tipo']
            porcentaje = concepto['porcentaje_base'] or 0
            aplica_auto = concepto['aplica_automatico']
            
            # Si se especificaron conceptos, verificar si este debe aplicarse
            if conceptos_aplicar and codigo not in conceptos_aplicar and not aplica_auto:
                continue
            
            monto = 0
            descripcion = concepto['concepto']
            
            # Cálculo según tipo
            if tipo == 'BASE':
                monto = basico
                
            elif tipo == 'PORCENTAJE':
                base_calculo = basico
                
                # Casos especiales
                if codigo == 'ANTIGUEDAD':
                    # 2% por año de antigüedad
                    años = antiguedad_anios
                    monto = base_calculo * (porcentaje / 100) * años
                    descripcion = f"{descripcion} ({años} años)"
                    
                elif codigo == 'DCTO_4_3':
                    # 75% de la asignación al grado
                    monto = basico * (porcentaje / 100)
                    
                else:
                    # Porcentaje simple sobre básico
                    monto = base_calculo * (porcentaje / 100)
                    
            elif tipo == 'FIJO':
                # Buscar valor en conceptos del empleado
                nombre_corto = self.codigo_a_nombre_corto(codigo)
                if nombre_corto in empleado.get('conceptos', {}):
                    monto = empleado['conceptos'][nombre_corto]
                else:
                    monto = concepto['valor_fijo'] or 0
            
            # Redondear a 2 decimales
            monto = Decimal(str(monto)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            monto_float = float(monto)
            
            if monto_float == 0:
                continue  # Saltar conceptos con monto 0
            
            # Determinar tipo de concepto
            if codigo in ['APORTE_JUB', 'OBRA_SOC', 'SINDICAL']:
                tipo_concepto = 'DESCUENTO'
                liquidacion['descuentos'].append({
                    'codigo': codigo,
                    'descripcion': descripcion,
                    'monto': monto_float,
                    'porcentaje': porcentaje
                })
                liquidacion['totales']['descuentos'] += monto_float
            else:
                tipo_concepto = 'HABER'
                liquidacion['haberes'].append({
                    'codigo': codigo,
                    'descripcion': descripcion,
                    'monto': monto_float,
                    'porcentaje': porcentaje
                })
                
                if codigo == 'ASIG_GRADO':
                    liquidacion['totales']['basico'] += monto_float
                elif 'ADIC' in codigo or 'TIT_' in codigo or 'CAP_' in codigo:
                    liquidacion['totales']['adicionales'] += monto_float
                elif 'DCTO' in codigo:
                    liquidacion['totales']['bonificaciones'] += monto_float
                else:
                    liquidacion['totales']['haberes'] += monto_float
            
            # Agregar al detalle
            liquidacion['detalles'].append({
                'tipo': tipo_concepto,
                'codigo': codigo,
                'descripcion': descripcion,
                'porcentaje': porcentaje,
                'monto': monto_float
            })
        
        # 5. Calcular totales
        liquidacion['totales']['bruto'] = (
            liquidacion['totales']['basico'] +
            liquidacion['totales']['haberes'] +
            liquidacion['totales']['adicionales'] +
            liquidacion['totales']['bonificaciones']
        )
        
        liquidacion['totales']['neto'] = (
            liquidacion['totales']['bruto'] - 
            liquidacion['totales']['descuentos']
        )
        
        # 6. Redondear todos los montos
        for key in ['basico', 'asignacion_grado']:
            if key in liquidacion:
                liquidacion[key] = float(Decimal(str(liquidacion[key])).quantize(Decimal('0.01')))
        
        for total_key in liquidacion['totales']:
            liquidacion['totales'][total_key] = float(
                Decimal(str(liquidacion['totales'][total_key])).quantize(Decimal('0.01'))
            )
        
        return liquidacion
    
    def codigo_a_nombre_corto(self, codigo):
        """Mapear código de configuración a nombre corto de concepto"""
        mapeo = {
            'ADIC_9_314': 'Adic. Rem. 9/314',
            'ADIC_9_315': 'Adic. Rem. 9/315',
            'ADIC_9_316': 'Adic. Rem. 9/316',
            'ADIC_9_313': 'Adic. Rem. 9/313',
            'ESP_1170_3': 'Especialización',
            'DCTO_4_3': 'Dcto 4/3 75%',
            'DCTO_1950_3': 'Dcto 1950/3 20%',
            'DCTO_621_3': 'Dcto 621/3 40%',
            'RIESGO_NOCT': 'Riesgo Nocturno'
        }
        return mapeo.get(codigo, codigo)
    
    def guardar_liquidacion(self, liquidacion_calculada, estado='BORRADOR', observaciones=''):
        """Guardar liquidación calculada en la base de datos - VERSIÓN CORREGIDA"""
        cursor = self.conn.cursor()
        
        try:
            # 1. Insertar liquidación principal (usando el esquema correcto)
            cursor.execute('''
                INSERT INTO Liquidaciones (
                    id_personal, periodo, fecha_liquidacion,
                    total_bruto, total_descuentos, total_neto,
                    estado, observaciones, basico
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                liquidacion_calculada['id_personal'],
                liquidacion_calculada['periodo'],
                liquidacion_calculada['fecha_liquidacion'],
                liquidacion_calculada['totales']['bruto'],
                liquidacion_calculada['totales']['descuentos'],
                liquidacion_calculada['totales']['neto'],
                estado,
                observaciones,
                liquidacion_calculada.get('basico', 0)
            ))
            
            liquidacion_id = cursor.lastrowid
            
            # 2. Insertar detalles (usando el nombre correcto de tabla)
            for detalle in liquidacion_calculada['detalles']:
                cursor.execute('''
                    INSERT INTO Liquidacion_Detalle (
                        id_liquidacion, codigo, descripcion, tipo, monto, porcentaje
                    ) VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    liquidacion_id,
                    detalle['codigo'],
                    detalle['descripcion'],
                    detalle['tipo'],
                    detalle['monto'],
                    detalle.get('porcentaje', 0)
                ))
            
            self.conn.commit()
            
            return {
                'success': True,
                'liquidacion_id': liquidacion_id,
                'mensaje': 'Liquidación guardada exitosamente',
                'totales': liquidacion_calculada['totales']
            }
            
        except sqlite3.IntegrityError as e:
            self.conn.rollback()
            if "UNIQUE constraint failed" in str(e):
                return {
                    'success': False,
                    'error': 'Ya existe una liquidación para este empleado en el período seleccionado'
                }
            return {
                'success': False,
                'error': f'Error de integridad: {str(e)}'
            }
        except Exception as e:
            self.conn.rollback()
            return {
                'success': False,
                'error': str(e)
            }
    
    def obtener_historial(self, empleado_id=None, periodo=None, estado=None, limit=100):
        """Obtener historial de liquidaciones"""
        cursor = self.conn.cursor()
        
        query = '''
            SELECT l.*, p.apellido, p.nombres, p.jerarquia
            FROM Liquidaciones l
            JOIN Personal p ON l.id_personal = p.id
            WHERE 1=1
        '''
        params = []
        
        if empleado_id:
            query += ' AND l.id_personal = ?'
            params.append(empleado_id)
        
        if periodo:
            query += ' AND l.periodo = ?'
            params.append(periodo)
        
        if estado:
            query += ' AND l.estado = ?'
            params.append(estado)
        
        query += ' ORDER BY l.periodo DESC, l.fecha_liquidacion DESC LIMIT ?'
        params.append(limit)
        
        cursor.execute(query, params)
        liquidaciones = cursor.fetchall()
        
        # Convertir a lista de diccionarios
        resultado = []
        for liq in liquidaciones:
            liq_dict = dict(liq)
            
            # Obtener detalles de cada liquidación
            cursor.execute('''
                SELECT * FROM Liquidacion_Detalle
                WHERE id_liquidacion = ?
                ORDER BY CASE tipo 
                    WHEN 'HABER' THEN 1
                    WHEN 'BONIFICACION' THEN 2
                    WHEN 'DESCUENTO' THEN 3
                    ELSE 4 END
            ''', (liq_dict['id'],))
            
            detalles = cursor.fetchall()
            liq_dict['detalles'] = [dict(det) for det in detalles]
            
            resultado.append(liq_dict)
        
        return resultado
    
    def obtener_liquidacion(self, liquidacion_id):
        """Obtener una liquidación específica por ID"""
        cursor = self.conn.cursor()
        
        # Obtener liquidación principal
        cursor.execute('''
            SELECT l.*, p.apellido, p.nombres, p.jerarquia, p.dni
            FROM Liquidaciones l
            JOIN Personal p ON l.id_personal = p.id
            WHERE l.id = ?
        ''', (liquidacion_id,))
        
        liq = cursor.fetchone()
        if not liq:
            return None
        
        liquidacion = dict(liq)
        
        # Obtener detalles
        cursor.execute('''
            SELECT * FROM Liquidacion_Detalle
            WHERE id_liquidacion = ?
            ORDER BY CASE tipo 
                WHEN 'HABER' THEN 1
                WHEN 'BONIFICACION' THEN 2
                WHEN 'DESCUENTO' THEN 3
                ELSE 4 END
        ''', (liquidacion_id,))
        
        detalles = cursor.fetchall()
        liquidacion['detalles'] = [dict(det) for det in detalles]
        
        return liquidacion
    
    def cambiar_estado_liquidacion(self, liquidacion_id, nuevo_estado):
        """Cambiar el estado de una liquidación"""
        cursor = self.conn.cursor()
        
        estados_validos = ['BORRADOR', 'CONFIRMADA', 'PAGADA', 'ANULADA']
        if nuevo_estado not in estados_validos:
            return {'success': False, 'error': f'Estado inválido. Válidos: {estados_validos}'}
        
        try:
            cursor.execute('''
                UPDATE Liquidaciones 
                SET estado = ?
                WHERE id = ?
            ''', (nuevo_estado, liquidacion_id))
            
            self.conn.commit()
            
            if cursor.rowcount > 0:
                return {'success': True, 'mensaje': f'Estado cambiado a {nuevo_estado}'}
            else:
                return {'success': False, 'error': 'Liquidación no encontrada'}
                
        except Exception as e:
            self.conn.rollback()
            return {'success': False, 'error': str(e)}
    
    def eliminar_liquidacion(self, liquidacion_id):
        """Eliminar una liquidación (solo si está en estado BORRADOR)"""
        cursor = self.conn.cursor()
        
        try:
            # Verificar que esté en estado BORRADOR
            cursor.execute('SELECT estado FROM Liquidaciones WHERE id = ?', (liquidacion_id,))
            resultado = cursor.fetchone()
            
            if not resultado:
                return {'success': False, 'error': 'Liquidación no encontrada'}
            
            if resultado['estado'] != 'BORRADOR':
                return {'success': False, 'error': 'Solo se pueden eliminar liquidaciones en estado BORRADOR'}
            
            # Primero eliminar los detalles
            cursor.execute('DELETE FROM Liquidacion_Detalle WHERE id_liquidacion = ?', (liquidacion_id,))
            
            # Luego eliminar la liquidación principal
            cursor.execute('DELETE FROM Liquidaciones WHERE id = ?', (liquidacion_id,))
            
            self.conn.commit()
            
            return {'success': True, 'mensaje': 'Liquidación eliminada'}
            
        except Exception as e:
            self.conn.rollback()
            return {'success': False, 'error': str(e)}
    
    def generar_numero_recibo(self):
        """Generar número de recibo secuencial"""
        cursor = self.conn.cursor()
        
        cursor.execute("SELECT MAX(CAST(SUBSTR(numero_recibo, 3) AS INTEGER)) FROM Recibos")
        resultado = cursor.fetchone()
        
        ultimo_numero = resultado[0] if resultado[0] else 0
        nuevo_numero = ultimo_numero + 1
        
        return f"R-{nuevo_numero:06d}"
    
    def crear_recibo(self, liquidacion_id, formato='PDF', lugar_emision='SAN LUIS, ARGENTINA'):
        """Crear registro de recibo para una liquidación"""
        cursor = self.conn.cursor()
        
        try:
            # Verificar que la liquidación existe y está confirmada
            cursor.execute('''
                SELECT estado FROM Liquidaciones WHERE id = ?
            ''', (liquidacion_id,))
            
            liq = cursor.fetchone()
            if not liq:
                return {'success': False, 'error': 'Liquidación no encontrada'}
            
            if liq['estado'] != 'CONFIRMADA':
                return {'success': False, 'error': 'Solo se pueden generar recibos para liquidaciones CONFIRMADAS'}
            
            # Verificar que no exista ya un recibo
            cursor.execute('SELECT id FROM Recibos WHERE id_liquidacion = ?', (liquidacion_id,))
            if cursor.fetchone():
                return {'success': False, 'error': 'Ya existe un recibo para esta liquidación'}
            
            # Generar número de recibo
            numero_recibo = self.generar_numero_recibo()
            
            # Insertar recibo
            cursor.execute('''
                INSERT INTO Recibos (
                    id_liquidacion, numero_recibo, fecha_emision,
                    lugar_emision, formato
                ) VALUES (?, ?, DATE('now'), ?, ?)
            ''', (liquidacion_id, numero_recibo, lugar_emision, formato))
            
            recibo_id = cursor.lastrowid
            
            # Cambiar estado de liquidación a PAGADA
            cursor.execute('''
                UPDATE Liquidaciones 
                SET estado = 'PAGADA'
                WHERE id = ?
            ''', (liquidacion_id,))
            
            self.conn.commit()
            
            return {
                'success': True,
                'recibo_id': recibo_id,
                'numero_recibo': numero_recibo,
                'mensaje': 'Recibo generado exitosamente'
            }
            
        except Exception as e:
            self.conn.rollback()
            return {'success': False, 'error': str(e)}