import sqlite3
import pandas as pd

def verificar_datos_completos():
    """Verificar integridad de los datos"""
    conn = sqlite3.connect('liquidaciones.db')
    
    print("🔍 VERIFICACIÓN COMPLETA DE DATOS")
    print("=" * 60)
    
    # 1. Verificar Personal vs Escalas
    print("\n1. 🎯 COINCIDENCIA JERARQUÍAS PERSONAL - ESCALAS:")
    
    query = '''
    SELECT 
        p.jerarquia as jerarquia_personal,
        e.jerarquia as jerarquia_escala,
        COUNT(p.id) as cantidad,
        CASE 
            WHEN e.id IS NULL THEN '❌ SIN ESCALA'
            WHEN p.jerarquia != e.jerarquia THEN '⚠️ DIFERENTE'
            ELSE '✅ COINCIDE'
        END as estado
    FROM Personal p
    LEFT JOIN Escalas_Salariales e ON p.id_escala_salarial = e.id
    WHERE p.fecha_baja IS NULL
    GROUP BY p.jerarquia, e.jerarquia, estado
    ORDER BY estado, cantidad DESC
    '''
    
    df_personal = pd.read_sql_query(query, conn)
    print(df_personal.to_string(index=False))
    
    # 2. Verificar conceptos cargados
    print("\n2. 📊 CONCEPTOS SALARIALES CARGADOS:")
    
    query = '''
    SELECT 
        cs.nombre_corto,
        cs.tipo,
        COUNT(vj.id) as valores_cargados,
        (SELECT COUNT(*) FROM Escalas_Salariales) as total_escalas,
        ROUND(COUNT(vj.id) * 100.0 / (SELECT COUNT(*) FROM Escalas_Salariales), 1) as porcentaje
    FROM Conceptos_Salariales cs
    LEFT JOIN Valores_Jerarquia vj ON cs.id = vj.id_concepto
    GROUP BY cs.id
    ORDER BY cs.tipo, cs.nombre_corto
    '''
    
    df_conceptos = pd.read_sql_query(query, conn)
    print(df_conceptos.to_string(index=False))
    
    # 3. Verificar datos críticos
    print("\n3. ⚠️ DATOS CRÍTICOS A REVISAR:")
    
    # Empleados sin documento
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM Personal WHERE documento IS NULL OR documento = ""')
    sin_documento = cursor.fetchone()[0]
    if sin_documento > 0:
        print(f"   • Empleados sin documento: {sin_documento}")
    
    # Empleados sin fecha ingreso
    cursor.execute('SELECT COUNT(*) FROM Personal WHERE fecha_ingreso IS NULL')
    sin_fecha_ingreso = cursor.fetchone()[0]
    if sin_fecha_ingreso > 0:
        print(f"   • Empleados sin fecha de ingreso: {sin_fecha_ingreso}")
    
    # Conceptos sin valores
    cursor.execute('''
        SELECT COUNT(*) 
        FROM Conceptos_Salariales cs
        WHERE NOT EXISTS (
            SELECT 1 FROM Valores_Jerarquia vj WHERE vj.id_concepto = cs.id
        )
    ''')
    conceptos_sin_valores = cursor.fetchone()[0]
    if conceptos_sin_valores > 0:
        print(f"   • Conceptos sin valores cargados: {conceptos_sin_valores}")
    
    # 4. Resumen general
    print("\n4. 📈 RESUMEN GENERAL DEL SISTEMA:")
    
    resumen = {
        'Personal activo': 'SELECT COUNT(*) FROM Personal WHERE fecha_baja IS NULL',
        'Escalas cargadas': 'SELECT COUNT(*) FROM Escalas_Salariales',
        'Conceptos definidos': 'SELECT COUNT(*) FROM Conceptos_Salariales',
        'Valores cargados': 'SELECT COUNT(*) FROM Valores_Jerarquia',
        'Empleados con escala': '''SELECT COUNT(*) FROM Personal 
                                   WHERE fecha_baja IS NULL AND id_escala_salarial IS NOT NULL''',
        'Jerarquías únicas': 'SELECT COUNT(DISTINCT jerarquia) FROM Personal WHERE fecha_baja IS NULL'
    }
    
    for nombre, query_sql in resumen.items():
        cursor.execute(query_sql)
        valor = cursor.fetchone()[0]
        print(f"   • {nombre}: {valor}")
    
    conn.close()
    print("\n" + "=" * 60)
    print("✅ Verificación completada")

if __name__ == "__main__":
    verificar_datos_completos()