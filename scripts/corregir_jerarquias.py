import sqlite3

def corregir_jerarquias():
    """Corregir coincidencias de jerarquías entre Personal y Escalas"""
    conn = sqlite3.connect('liquidaciones.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    print("🔧 CORRIGIENDO COINCIDENCIAS DE JERARQUÍAS")
    print("=" * 50)
    
    # Mapeo de jerarquías (Personal -> Escalas)
    mapeo_jerarquias = {
        'Cabo 1º': 'Cabo Primero',
        'Of. Auxiliar': 'Oficial Auxiliar',
        'Of. Ayudante': 'Oficial Ayudante',
        'Of. Principal': 'Oficial Principal',
        'Of. Subayudante': 'Oficial Sub Ayudante',
        'Sargento 1º': 'Sargento Primero',
        'Sgto Ayte': 'Sargento Ayudante',
        'Subcomisario': 'Sub Comisario',
        'Subof.Mayor': 'Sub Oficial Mayor',
        'Subof.Ppal': 'Sub Oficial Principal'
    }
    
    total_corregidos = 0
    
    for jerarquia_personal, jerarquia_escala in mapeo_jerarquias.items():
        # Verificar si existe la jerarquía en escalas
        cursor.execute('SELECT id FROM Escalas_Salariales WHERE jerarquia = ?', (jerarquia_escala,))
        escala = cursor.fetchone()
        
        if escala:
            # Actualizar personal con la nueva jerarquía y escala
            cursor.execute('''
                UPDATE Personal 
                SET jerarquia = ?, id_escala_salarial = ?
                WHERE jerarquia = ?
            ''', (jerarquia_escala, escala['id'], jerarquia_personal))
            
            cambios = cursor.rowcount
            if cambios > 0:
                print(f"✅ {jerarquia_personal} -> {jerarquia_escala}: {cambios} empleados actualizados")
                total_corregidos += cambios
        else:
            print(f"⚠️  No se encontró escala para: {jerarquia_escala}")
    
    conn.commit()
    
    # Verificar resultados
    print("\n📊 RESULTADOS:")
    cursor.execute('''
        SELECT p.jerarquia, COUNT(*) as cantidad,
               CASE WHEN e.id IS NULL THEN 'SIN ESCALA' ELSE 'CON ESCALA' END as estado
        FROM Personal p
        LEFT JOIN Escalas_Salariales e ON p.jerarquia = e.jerarquia
        WHERE p.fecha_baja IS NULL
        GROUP BY p.jerarquia, estado
        ORDER BY estado, cantidad DESC
    ''')
    
    sin_escala = 0
    con_escala = 0
    
    for row in cursor.fetchall():
        icon = "✅" if row['estado'] == 'CON ESCALA' else "⚠️ "
        print(f"   {icon} {row['jerarquia']}: {row['cantidad']} ({row['estado']})")
        
        if row['estado'] == 'CON ESCALA':
            con_escala += row['cantidad']
        else:
            sin_escala += row['cantidad']
    
    print(f"\n🎯 TOTAL:")
    print(f"   • Con escala: {con_escala} empleados")
    print(f"   • Sin escala: {sin_escala} empleados")
    print(f"   • Total corregidos: {total_corregidos}")
    
    conn.close()

if __name__ == "__main__":
    corregir_jerarquias()