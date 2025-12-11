#!/usr/bin/env python3
"""
Script para configurar el sistema de liquidaciones completo
"""

import os
import sys

def main():
    print("🚀 CONFIGURACIÓN DEL SISTEMA DE LIQUIDACIONES")
    print("=" * 60)
    
    # 1. Verificar dependencias
    print("\n1. Verificando dependencias...")
    try:
        import sqlite3
        import tkinter as tk
        from tkinter import ttk, messagebox
        from datetime import datetime
        from decimal import Decimal
        print("   ✅ Todas las dependencias están instaladas")
    except ImportError as e:
        print(f"   ❌ Error: {e}")
        print("   Instala las dependencias con: pip install -r requirements.txt")
        return
    
    # 2. Verificar base de datos
    print("\n2. Verificando base de datos...")
    if not os.path.exists('liquidaciones.db'):
        print("   ❌ Base de datos no encontrada")
        print("   Ejecuta primero: python scripts/inicializar_sistema.py")
        return
    print("   ✅ Base de datos encontrada")
    
    # 3. Actualizar esquema
    print("\n3. Actualizando esquema de liquidaciones...")
    try:
        from scripts.actualizar_esquema_liquidaciones import actualizar_esquema_liquidaciones
        if actualizar_esquema_liquidaciones():
            print("   ✅ Esquema actualizado correctamente")
        else:
            print("   ❌ Error al actualizar esquema")
            return
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    # 4. Probar módulo de liquidaciones
    print("\n4. Probando módulo de liquidaciones...")
    try:
        from scripts.liquidaciones_core import LiquidacionCore
        
        core = LiquidacionCore()
        cursor = core.conn.cursor()
        
        # Verificar tablas
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tablas = [row['name'] for row in cursor.fetchall()]
        
        tablas_esperadas = ['Liquidaciones', 'Detalle_Liquidacion', 
                           'Config_Liquidacion', 'Recibos']
        
        for tabla in tablas_esperadas:
            if tabla in tablas:
                print(f"   ✅ Tabla '{tabla}' existe")
            else:
                print(f"   ❌ Tabla '{tabla}' NO existe")
        
        # Verificar empleados
        cursor.execute("SELECT COUNT(*) FROM Personal")
        total_empleados = cursor.fetchone()[0]
        print(f"   ✅ Empleados en sistema: {total_empleados}")
        
        if total_empleados == 0:
            print("   ⚠️  No hay empleados en el sistema")
            print("   Agrega empleados primero desde la interfaz principal")
        
        core.cerrar()
        
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return
    
    print("\n" + "=" * 60)
    print("✅ CONFIGURACIÓN COMPLETADA EXITOSAMENTE")
    print("\n🎯 PASOS SIGUIENTES:")
    print("   1. Ejecuta: python sistema_empleados.py")
    print("   2. Haz clic en '💰 Calcular Liquidación'")
    print("   3. Comienza a generar liquidaciones")
    print("\n📋 FUNCIONALIDADES DISPONIBLES:")
    print("   • Calcular liquidaciones automáticamente")
    print("   • Guardar historial de liquidaciones")
    print("   • Generar recibos de sueldo")
    print("   • Configurar conceptos salariales")

if __name__ == "__main__":
    main()