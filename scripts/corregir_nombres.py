import sqlite3

def corregir_nombres():
    conn = sqlite3.connect('liquidaciones.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    print("🔧 CORRIGIENDO NOMBRES Y JERARQUÍAS")
    print("=" * 50)
    
    # 1. Corregir "Per Trans Pol" a "Personal Transitorio Policial"
    cursor.execute('''
        UPDATE Personal 
        SET jerarquia = 'Personal Transitorio Policial'
        WHERE jerarquia LIKE '%Per Trans Pol%' OR jerarquia LIKE '%Transitorio%'
    ''')
    cambios = cursor.rowcount
    print(f"✅ 'Per Trans Pol' corregido: {cambios} empleados")
    
    # 2. Verificar si existe la escala para Personal Transitorio Policial
    cursor.execute('SELECT id FROM Escalas_Salariales WHERE jerarquia = ?', 
                   ('Personal Transitorio Policial',))
    escala = cursor.fetchone()
    
    if not escala:
        print("⚠️  No se encontró escala para 'Personal Transitorio Policial'")
        print("   Creando escala temporal...")
        
        # Crear una escala temporal
        cursor.execute('''
            INSERT INTO Escalas_Salariales (jerarquia, asignacion_al_grado, indice_coeficiente)
            VALUES (?, ?, ?)
        ''', ('Personal Transitorio Policial', 300000.00, 1.0))
        
        escala_id = cursor.lastrowid
        
        # Asignar a los empleados
        cursor.execute('''
            UPDATE Personal 
            SET id_escala_salarial = ?
            WHERE jerarquia = 'Personal Transitorio Policial'
        ''', (escala_id,))
    
    # 3. Corregir otros nombres que puedan tener errores
    correcciones = {
        'Oficial Solo Ayudante': 'Oficial Sub Ayudante',
        'Solo Oficial Mayor': 'Sub Oficial Mayor',
        'Solo Oficial Principal': 'Sub Oficial Principal',
        'Solo Comisario': 'Sub Comisario',
        'Sumerio Ayudante': 'Sargento Ayudante'
    }
    
    for viejo, nuevo in correcciones.items():
        cursor.execute('''
            UPDATE Personal 
            SET jerarquia = ?
            WHERE jerarquia = ?
        ''', (nuevo, viejo))
        
        cambios = cursor.rowcount
        if cambios > 0:
            print(f"✅ '{viejo}' -> '{nuevo}': {cambios} empleados")
    
    # 4. Asegurar que todas las jerarquías tengan escala
    cursor.execute('''
        UPDATE Personal 
        SET id_escala_salarial = (
            SELECT id FROM Escalas_Salariales 
            WHERE Escalas_Salariales.jerarquia = Personal.jerarquia
            LIMIT 1
        )
        WHERE id_escala_salarial IS NULL
    ''')
    
    cambios = cursor.rowcount
    print(f"✅ Escalas asignadas: {cambios} empleados actualizados")
    
    conn.commit()
    
    # Mostrar resultados finales
    print("\n📊 RESULTADO FINAL:")
    cursor.execute('''
        SELECT 
            COUNT(*) as total_activos,
            SUM(CASE WHEN id_escala_salarial IS NULL THEN 1 ELSE 0 END) as sin_escala,
            SUM(CASE WHEN id_escala_salarial IS NOT NULL THEN 1 ELSE 0 END) as con_escala
        FROM Personal 
        WHERE fecha_baja IS NULL
    ''')
    
    stats = cursor.fetchone()
    print(f"   • Activos: {stats['total_activos']}")
    print(f"   • Con escala: {stats['con_escala']}")
    print(f"   • Sin escala: {stats['sin_escala']}")
    
    # Mostrar jerarquías únicas
    print("\n🎯 JERARQUÍAS ÚNICAS:")
    cursor.execute('''
        SELECT jerarquia, COUNT(*) as cantidad
        FROM Personal 
        WHERE fecha_baja IS NULL
        GROUP BY jerarquia
        ORDER BY jerarquia
    ''')
    
    for row in cursor.fetchall():
        print(f"   • {row['jerarquia']}: {row['cantidad']}")
    
    conn.close()

if __name__ == "__main__":
    corregir_nombres()