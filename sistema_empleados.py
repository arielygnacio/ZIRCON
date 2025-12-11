import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import sqlite3
from datetime import datetime
import os
import sys
import csv

# Importar módulo de liquidaciones
try:
    from scripts.liquidaciones_core import LiquidacionCore
except ImportError:
    LiquidacionCore = None
    print("⚠️  Módulo de liquidaciones no disponible")

# ============================================================================
# FUNCIONES DE BASE DE DATOS
# ============================================================================

def conectar_db():
    """Conectar a la base de datos"""
    conn = sqlite3.connect('liquidaciones.db')
    conn.row_factory = sqlite3.Row
    return conn

def crear_tablas():
    """Crear las tablas si no existen"""
    conn = conectar_db()
    cursor = conn.cursor()
    
    # Leer schema.sql
    with open('sql/schema.sql', 'r') as f:
        schema = f.read()
    
    # Ejecutar todas las sentencias SQL
    cursor.executescript(schema)
    conn.commit()
    conn.close()
    
    messagebox.showinfo("Éxito", "Base de datos inicializada correctamente")

# ============================================================================
# FUNCIONES PARA EMPLEADOS
# ============================================================================

def cargar_empleados(tree, search_text=""):
    """Cargar empleados en el Treeview con búsqueda opcional"""
    conn = conectar_db()
    cursor = conn.cursor()
    
    if search_text:
        # Búsqueda con filtro
        cursor.execute('''
            SELECT p.id, p.legajo, p.apellido, p.nombres, p.documento, p.jerarquia, 
                   e.jerarquia as escala, p.fecha_ingreso, p.antiguedad,
                   CASE WHEN e.id IS NULL THEN '⚠️ SIN ESCALA' ELSE '✅ CON ESCALA' END as estado_escala
            FROM Personal p
            LEFT JOIN Escalas_Salariales e ON p.id_escala_salarial = e.id
            WHERE p.fecha_baja IS NULL AND (
                p.apellido LIKE ? OR 
                p.nombres LIKE ? OR 
                p.documento LIKE ? OR
                p.jerarquia LIKE ? OR
                p.legajo LIKE ?
            )
            ORDER BY p.apellido, p.nombres
        ''', (f'%{search_text}%', f'%{search_text}%', f'%{search_text}%', 
              f'%{search_text}%', f'%{search_text}%'))
    else:
        # Todos los empleados
        cursor.execute('''
            SELECT p.id, p.legajo, p.apellido, p.nombres, p.documento, p.jerarquia, 
                   e.jerarquia as escala, p.fecha_ingreso, p.antiguedad,
                   CASE WHEN e.id IS NULL THEN '⚠️ SIN ESCALA' ELSE '✅ CON ESCALA' END as estado_escala
            FROM Personal p
            LEFT JOIN Escalas_Salariales e ON p.id_escala_salarial = e.id
            WHERE p.fecha_baja IS NULL
            ORDER BY p.apellido, p.nombres
        ''')
    
    # Limpiar treeview
    for item in tree.get_children():
        tree.delete(item)
    
    # Insertar datos
    for row in cursor.fetchall():
        # Determinar tags para colorear
        tags = ()
        if 'SIN ESCALA' in row['estado_escala']:
            tags = ('sin_escala',)
        
        # Mostrar legajo si existe, sino mostrar "Sin legajo"
        legajo_display = row['legajo'] if row['legajo'] else "Sin legajo"
        
        tree.insert('', 'end', values=(
            legajo_display,  # Ahora es Legajo en lugar de ID
            row['apellido'],
            row['nombres'],
            row['documento'],
            row['jerarquia'],
            row['escala'],
            row['fecha_ingreso'],
            row['antiguedad']
        ), tags=tags)
    
    conn.close()
    
    # Configurar colores
    tree.tag_configure('sin_escala', background='#FFF3CD')  # Amarillo suave para advertencia

def ver_empleado_detalle(tree):
    """Ver detalles completos del empleado seleccionado - ESTILO ZIRCON"""
    seleccion = tree.selection()
    if not seleccion:
        messagebox.showwarning("Advertencia", "Seleccione un empleado para ver sus datos")
        return
    
    item = tree.item(seleccion[0])
    legajo = item['values'][0]
    
    # Buscar el ID usando el legajo
    conn = conectar_db()
    cursor = conn.cursor()
    
    if legajo == "Sin legajo":
        # Si no tiene legajo, obtener por nombre como respaldo
        cursor.execute("SELECT id, legajo, apellido, nombres FROM Personal WHERE apellido = ? AND nombres = ? LIMIT 1", 
                      (item['values'][1], item['values'][2]))
    else:
        cursor.execute("SELECT id, legajo, apellido, nombres FROM Personal WHERE legajo = ?", (legajo,))
    
    empleado_info = cursor.fetchone()
    
    if not empleado_info:
        messagebox.showerror("Error", "No se pudo encontrar el empleado")
        conn.close()
        return
    
    empleado_id = empleado_info['id']
    
    # Crear ventana de detalles con título corregido
    ventana = tk.Toplevel()
    
    # Crear título con nombre del empleado
    titulo_nombre = f"{empleado_info['apellido']}, {empleado_info['nombres']}"
    ventana.title(f"Detalles del Empleado - {titulo_nombre}")
    ventana.geometry("600x700")
    ventana.configure(bg='#f5f5f5')
    
    # Obtener datos completos del empleado
    cursor.execute('''
        SELECT 
            p.*,
            e.jerarquia as jerarquia_escala,
            e.asignacion_al_grado,
            e.indice_coeficiente
        FROM Personal p
        LEFT JOIN Escalas_Salariales e ON p.id_escala_salarial = e.id
        WHERE p.id = ?
    ''', (empleado_id,))
    
    empleado = cursor.fetchone()
    conn.close()
    
    if not empleado:
        messagebox.showerror("Error", "Empleado no encontrado")
        ventana.destroy()
        return
    
    # Título con Legajo en lugar de ID
    titulo_frame = tk.Frame(ventana, bg='#2c3e50', height=60)
    titulo_frame.pack(fill='x')
    titulo_frame.pack_propagate(False)
    
    # Mostrar Legajo en el título si existe, sino mostrar ID
    legajo_display = empleado['legajo'] if empleado['legajo'] else f"ID: {empleado['id']}"
    tk.Label(titulo_frame, text=f"👤 DETALLES DEL EMPLEADO - Legajo: {legajo_display}", 
             font=("Arial", 14, "bold"), bg='#2c3e50', fg='white').pack(pady=15)
    
    # Nombre del empleado
    nombre_frame = tk.Frame(ventana, bg='#f5f5f5')
    nombre_frame.pack(fill='x', pady=10)
    
    nombre_completo = f"{empleado['apellido']}, {empleado['nombres']}"
    tk.Label(nombre_frame, text=nombre_completo, 
             font=("Arial", 12, "bold"), bg='#f5f5f5', fg='#2c3e50').pack()
    
    # Frame principal con scroll
    main_container = tk.Frame(ventana, bg='#f5f5f5')
    main_container.pack(fill='both', expand=True, padx=20, pady=10)
    
    # ===== SECCIÓN 1: DATOS PERSONALES =====
    datos_personales_frame = tk.LabelFrame(main_container, text="📋 DATOS PERSONALES", 
                                           bg='white', font=("Arial", 10, "bold"), padx=15, pady=10)
    datos_personales_frame.pack(fill='x', pady=(0, 10))
    
    # MODIFICADO: Cambiar ID por Legajo como primer campo
    campos_personales = [
        ("Legajo:", empleado['legajo'] or "No especificado"),
        ("ID:", str(empleado['id'])),  # Mover ID después del Legajo
        ("Documento:", empleado['documento'] or "No especificado"),
        ("CUIL:", empleado['cuil'] or "No especificado"),
        ("Fecha Nacimiento:", empleado['fecha_nacimiento'] or "No especificado"),
        ("Género:", empleado['genero'] or "No especificado"),
        ("Fecha Ingreso:", empleado['fecha_ingreso'] or "No especificado"),
        ("Antigüedad:", f"{empleado['antiguedad'] or 0} años")
    ]
    
    for i, (label, valor) in enumerate(campos_personales):
        frame_fila = tk.Frame(datos_personales_frame, bg='white')
        frame_fila.pack(fill='x', pady=2)
        
        lbl_label = tk.Label(frame_fila, text=label, bg='white', 
                            font=("Arial", 9, "bold"), width=15, anchor='w')
        lbl_label.pack(side='left')
        
        lbl_valor = tk.Label(frame_fila, text=valor, bg='white', 
                            font=("Arial", 9), anchor='w')
        lbl_valor.pack(side='left', padx=5)
    
    # ===== SECCIÓN 2: DATOS LABORALES =====
    datos_laborales_frame = tk.LabelFrame(main_container, text="🏢 DATOS LABORALES", 
                                          bg='white', font=("Arial", 10, "bold"), padx=15, pady=10)
    datos_laborales_frame.pack(fill='x', pady=(0, 10))
    
    estado = "✅ ACTIVO" if not empleado['fecha_baja'] else f"❌ INACTIVO (Baja: {empleado['fecha_baja']})"
    color_estado = "green" if "ACTIVO" in estado else "red"
    
    campos_laborales = [
        ("Jerarquía:", empleado['jerarquia'] or "No especificado"),
        ("Escala:", empleado['jerarquia_escala'] or "No asignada"),
        ("Asignación Base:", f"${float(empleado['asignacion_al_grado'] or 0):,.2f}"),
        ("Destino:", empleado['destino'] or "No especificado"),
        ("Función:", empleado['funcion'] or "No especificado"),
        ("Horario:", empleado['horario'] or "No especificado"),
        ("Estado:", estado)
    ]
    
    for i, (label, valor) in enumerate(campos_laborales):
        frame_fila = tk.Frame(datos_laborales_frame, bg='white')
        frame_fila.pack(fill='x', pady=2)
        
        lbl_label = tk.Label(frame_fila, text=label, bg='white', 
                            font=("Arial", 9, "bold"), width=15, anchor='w')
        lbl_label.pack(side='left')
        
        fg_color = color_estado if "Estado:" in label else "black"
        lbl_valor = tk.Label(frame_fila, text=valor, bg='white', 
                            font=("Arial", 9), fg=fg_color, anchor='w')
        lbl_valor.pack(side='left', padx=5)
    
    # ===== SECCIÓN 3: HISTORIAL DE LIQUIDACIONES =====
    conn = conectar_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT periodo, total_bruto, total_neto, fecha_liquidacion, estado
        FROM Liquidaciones 
        WHERE id_personal = ?
        ORDER BY periodo DESC
        LIMIT 5
    ''', (empleado_id,))
    
    liquidaciones = cursor.fetchall()
    conn.close()
    
    if liquidaciones:
        liquidaciones_frame = tk.LabelFrame(main_container, text="💰 ÚLTIMAS LIQUIDACIONES", 
                                            bg='white', font=("Arial", 10, "bold"), padx=15, pady=10)
        liquidaciones_frame.pack(fill='x', pady=(0, 10))
        
        # Encabezados
        encabezados_frame = tk.Frame(liquidaciones_frame, bg='white')
        encabezados_frame.pack(fill='x', pady=(0, 5))
        
        tk.Label(encabezados_frame, text="Período", bg='white', 
                font=("Arial", 9, "bold"), width=10).pack(side='left')
        tk.Label(encabezados_frame, text="Bruto", bg='white', 
                font=("Arial", 9, "bold"), width=12).pack(side='left', padx=5)
        tk.Label(encabezados_frame, text="Neto", bg='white', 
                font=("Arial", 9, "bold"), width=12).pack(side='left', padx=5)
        tk.Label(encabezados_frame, text="Estado", bg='white', 
                font=("Arial", 9, "bold"), width=10).pack(side='left', padx=5)
        
        for liq in liquidaciones:
            liq_frame = tk.Frame(liquidaciones_frame, bg='white')
            liq_frame.pack(fill='x', pady=2)
            
            tk.Label(liq_frame, text=liq['periodo'], bg='white', 
                    font=("Arial", 9), width=10).pack(side='left')
            tk.Label(liq_frame, text=f"${liq['total_bruto']:,.2f}", bg='white', 
                    font=("Arial", 9), width=12, fg='darkblue').pack(side='left', padx=5)
            tk.Label(liq_frame, text=f"${liq['total_neto']:,.2f}", bg='white', 
                    font=("Arial", 9), width=12, fg='darkgreen').pack(side='left', padx=5)
            
            estado_color = {
                'BORRADOR': 'orange',
                'CONFIRMADA': 'blue',
                'PAGADA': 'green',
                'ANULADA': 'red'
            }.get(liq['estado'], 'black')
            
            tk.Label(liq_frame, text=liq['estado'], bg='white', 
                    font=("Arial", 9), width=10, fg=estado_color).pack(side='left', padx=5)
    
    # ===== BOTONES DE ACCIÓN =====
    botones_frame = tk.Frame(main_container, bg='#f5f5f5')
    botones_frame.pack(pady=20)
    
    def editar_desde_ver():
        ventana.destroy()
        editar_empleado(tree)
    
    def liquidar_desde_ver():
        ventana.destroy()
        abrir_modulo_liquidaciones()
    
    tk.Button(botones_frame, text="✏️ Editar", command=editar_desde_ver,
             bg='#f39c12', fg='white', font=("Arial", 10, "bold"),
             width=12, padx=10).pack(side='left', padx=5)
    
    tk.Button(botones_frame, text="💰 Liquidar", command=liquidar_desde_ver,
             bg='#9b59b6', fg='white', font=("Arial", 10, "bold"),
             width=12, padx=10).pack(side='left', padx=5)
    
    tk.Button(botones_frame, text="✖️ Cerrar", command=ventana.destroy,
             bg='#95a5a6', fg='white', font=("Arial", 10, "bold"),
             width=12, padx=10).pack(side='left', padx=5)

def abrir_formulario_empleado(tree, empleado_id=None):
    """Abrir ventana para agregar/editar empleado - FORMULARIO COMPLETO"""
    es_edicion = empleado_id is not None
    
    ventana_formulario = tk.Toplevel()
    ventana_formulario.title("Editar Empleado" if es_edicion else "Agregar Nuevo Empleado - ZIRCON")
    ventana_formulario.geometry("600x700")
    ventana_formulario.configure(bg='#f0f0f0')
    
    # Obtener datos del empleado si está editando
    datos_empleado = {}
    if es_edicion:
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM Personal WHERE id = ?", (empleado_id,))
        empleado = cursor.fetchone()
        conn.close()
        
        if empleado:
            datos_empleado = dict(empleado)
    
    # Título
    titulo_texto = "✏️ EDITAR EMPLEADO" if es_edicion else "📝 AGREGAR NUEVO EMPLEADO"
    tk.Label(
        ventana_formulario,
        text=titulo_texto,
        font=('Arial', 14, 'bold'),
        bg='#2c3e50',
        fg='white',
        pady=10
    ).pack(fill='x', padx=10, pady=5)
    
    # Frame para el formulario con scroll
    main_container = tk.Frame(ventana_formulario, bg='white')
    main_container.pack(fill='both', expand=True, padx=10, pady=10)
    
    # Canvas para scroll
    canvas = tk.Canvas(main_container, bg='white')
    scrollbar = tk.Scrollbar(main_container, orient='vertical', command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg='white')
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    
    # Campos del formulario COMPLETO - CORREGIDO
    # Lista de tuplas: (tipo, label_text, field, field_type, requerido)
    # tipo: "separador" o "campo"
    campos = [
        # Separadores
        ("separador", "📋 DATOS PERSONALES", None, None, None),
        
        # Datos personales
        ("campo", "Apellido*:", "apellido", "entry", True),
        ("campo", "Nombres*:", "nombres", "entry", True),
        ("campo", "Documento:", "documento", "entry", False),
        ("campo", "CUIL:", "cuil", "entry", False),
        ("campo", "Fecha Nacimiento (YYYY-MM-DD):", "fecha_nacimiento", "entry", False),
        ("campo", "Género:", "genero", "combobox", False),
        
        # Separador
        ("separador", "🏢 DATOS LABORALES", None, None, None),
        
        # Datos laborales
        ("campo", "Legajo:", "legajo", "entry", False),
        ("campo", "Jerarquía:", "jerarquia", "entry", False),
        ("campo", "Escala Salarial:", "escala", "combobox_escala", False),
        ("campo", "Fecha Ingreso (YYYY-MM-DD):", "fecha_ingreso", "entry", False),
        ("campo", "Antigüedad (años):", "antiguedad", "entry", False),
        ("campo", "Destino:", "destino", "entry", False),
        ("campo", "Función:", "funcion", "entry", False),
        ("campo", "Horario:", "horario", "entry", False),
    ]
    
    entries = {}
    row = 0
    
    for tipo, label_text, field, field_type, requerido in campos:
        if tipo == "separador":
            # Separador con título
            separator_frame = tk.Frame(scrollable_frame, bg='#2c3e50', height=30)
            separator_frame.grid(row=row, column=0, columnspan=2, sticky='ew', pady=(10, 5))
            separator_frame.grid_propagate(False)
            
            tk.Label(separator_frame, text=label_text, font=('Arial', 10, 'bold'),
                    bg='#2c3e50', fg='white').pack(pady=5)
            row += 1
            continue
        
        # Etiqueta
        lbl = tk.Label(scrollable_frame, text=label_text, bg='white', anchor='e')
        lbl.grid(row=row, column=0, padx=10, pady=5, sticky='e')
        
        if requerido:
            lbl.config(fg='red')
        
        # Campo de entrada
        if field_type == 'entry':
            entry = tk.Entry(scrollable_frame, width=40)
            entry.grid(row=row, column=1, pady=5, padx=(10, 0), sticky='w')
            
            # Cargar valor si existe
            if field in datos_empleado and datos_empleado[field]:
                entry.insert(0, str(datos_empleado[field]))
            
            entries[field] = entry
            
        elif field_type == 'combobox':
            combo = ttk.Combobox(scrollable_frame, values=['M', 'F', 'Otro'], width=37)
            combo.grid(row=row, column=1, pady=5, padx=(10, 0), sticky='w')
            
            if field in datos_empleado and datos_empleado[field]:
                combo.set(datos_empleado[field])
            else:
                combo.set('M')
            
            entries[field] = combo
            
        elif field_type == 'combobox_escala':
            combo = ttk.Combobox(scrollable_frame, width=37)
            combo.grid(row=row, column=1, pady=5, padx=(10, 0), sticky='w')
            
            # Cargar escalas disponibles
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT jerarquia FROM Escalas_Salariales ORDER BY jerarquia")
            escalas = [row['jerarquia'] for row in cursor.fetchall()]
            conn.close()
            
            combo['values'] = escalas
            
            # Si está editando, cargar la escala actual
            if es_edicion and datos_empleado.get('id_escala_salarial'):
                conn = conectar_db()
                cursor = conn.cursor()
                cursor.execute("SELECT jerarquia FROM Escalas_Salariales WHERE id = ?", 
                             (datos_empleado['id_escala_salarial'],))
                escala_actual = cursor.fetchone()
                conn.close()
                if escala_actual:
                    combo.set(escala_actual['jerarquia'])
            elif field in datos_empleado and datos_empleado[field]:
                combo.set(datos_empleado[field])
            
            entries[field] = combo
        
        row += 1
    
    # Botones
    botones_frame = tk.Frame(scrollable_frame, bg='white')
    botones_frame.grid(row=row+1, column=0, columnspan=2, pady=20)
    
    def guardar_empleado():
        """Guardar empleado (nuevo o editado)"""
        # Recopilar datos
        datos = {}
        for field, widget in entries.items():
            if isinstance(widget, tk.Entry):
                datos[field] = widget.get().strip()
            elif isinstance(widget, ttk.Combobox):
                datos[field] = widget.get().strip()
        
        # Validaciones básicas
        if not datos['apellido'] or not datos['nombres']:
            messagebox.showerror("Error", "Apellido y nombres son obligatorios")
            return
        
        # Calcular antigüedad si no se especificó
        if not datos['antiguedad'] and datos['fecha_ingreso']:
            try:
                ingreso = datetime.strptime(datos['fecha_ingreso'], '%Y-%m-%d')
                hoy = datetime.now()
                años = hoy.year - ingreso.year
                if hoy.month < ingreso.month or (hoy.month == ingreso.month and hoy.day < ingreso.day):
                    años -= 1
                datos['antiguedad'] = str(años)
            except:
                datos['antiguedad'] = '0'
        
        # Obtener ID de escala
        escala_id = None
        if datos.get('escala'):
            conn = conectar_db()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM Escalas_Salariales WHERE jerarquia = ?", 
                         (datos['escala'],))
            resultado = cursor.fetchone()
            conn.close()
            if resultado:
                escala_id = resultado['id']
        
        conn = conectar_db()
        cursor = conn.cursor()
        
        try:
            if es_edicion:
                # Actualizar empleado existente
                cursor.execute('''
                    UPDATE Personal SET 
                    apellido=?, nombres=?, documento=?, cuil=?, fecha_nacimiento=?, genero=?,
                    legajo=?, jerarquia=?, id_escala_salarial=?, fecha_ingreso=?, antiguedad=?,
                    destino=?, funcion=?, horario=?, fecha_baja=NULL
                    WHERE id=?
                ''', (
                    datos['apellido'], datos['nombres'], datos['documento'], datos['cuil'],
                    datos['fecha_nacimiento'], datos['genero'], datos['legajo'], datos['jerarquia'],
                    escala_id, datos['fecha_ingreso'], datos['antiguedad'], datos['destino'],
                    datos['funcion'], datos['horario'], empleado_id
                ))
                
                mensaje = "Empleado actualizado correctamente"
            else:
                # Insertar nuevo empleado
                cursor.execute('''
                    INSERT INTO Personal 
                    (apellido, nombres, documento, cuil, fecha_nacimiento, genero,
                     legajo, jerarquia, id_escala_salarial, fecha_ingreso, antiguedad,
                     destino, funcion, horario)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    datos['apellido'], datos['nombres'], datos['documento'], datos['cuil'],
                    datos['fecha_nacimiento'], datos['genero'], datos['legajo'], datos['jerarquia'],
                    escala_id, datos['fecha_ingreso'], datos['antiguedad'], datos['destino'],
                    datos['funcion'], datos['horario']
                ))
                
                mensaje = "Empleado agregado correctamente"
            
            conn.commit()
            cargar_empleados(tree, "")
            ventana_formulario.destroy()
            messagebox.showinfo("Éxito", mensaje)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar: {str(e)}")
        finally:
            conn.close()
    
    def cancelar():
        ventana_formulario.destroy()
    
    tk.Button(botones_frame, text="💾 Guardar", command=guardar_empleado,
             bg='#2ecc71', fg='white', font=('Arial', 10, 'bold'),
             padx=20, pady=10).pack(side='left', padx=10)
    
    tk.Button(botones_frame, text="❌ Cancelar", command=cancelar,
             bg='#e74c3c', fg='white', font=('Arial', 10, 'bold'),
             padx=20, pady=10).pack(side='left', padx=10)
    
    # Información
    info_frame = tk.Frame(scrollable_frame, bg='white')
    info_frame.grid(row=row+2, column=0, columnspan=2, pady=10)
    
    tk.Label(info_frame, text="* Campos obligatorios", 
             font=('Arial', 9), bg='white', fg='red').pack()
    
    tk.Label(info_frame, text="💡 La antigüedad se calcula automáticamente si no se especifica",
             font=('Arial', 9), bg='white', fg='#7f8c8d').pack()
    
    # Configurar scroll
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    
    # Configurar columnas
    scrollable_frame.grid_columnconfigure(1, weight=1)
    
    # Hacer focus en el primer campo
    if 'apellido' in entries:
        entries['apellido'].focus_set()

def editar_empleado(tree):
    """Editar empleado seleccionado"""
    seleccion = tree.selection()
    if not seleccion:
        messagebox.showwarning("Advertencia", "Seleccione un empleado para editar")
        return
    
    item = tree.item(seleccion[0])
    # Ahora necesitamos obtener el ID real del empleado usando el legajo
    legajo = item['values'][0]
    
    # Buscar el ID usando el legajo
    conn = conectar_db()
    cursor = conn.cursor()
    
    if legajo == "Sin legajo":
        # Si no tiene legajo, mostrar error
        messagebox.showwarning("Advertencia", "Este empleado no tiene legajo asignado. Por favor asigne un legajo primero.")
        conn.close()
        return
    
    cursor.execute("SELECT id FROM Personal WHERE legajo = ?", (legajo,))
    resultado = cursor.fetchone()
    conn.close()
    
    if resultado:
        empleado_id = resultado['id']
        # Usar el formulario completo para editar
        abrir_formulario_empleado(tree, empleado_id)
    else:
        messagebox.showerror("Error", "No se pudo encontrar el empleado con legajo: " + str(legajo))

def eliminar_empleado(tree):
    """Eliminar empleado seleccionado (baja lógica)"""
    seleccion = tree.selection()
    if not seleccion:
        messagebox.showwarning("Advertencia", "Seleccione un empleado para eliminar")
        return
    
    item = tree.item(seleccion[0])
    legajo = item['values'][0]
    nombre = f"{item['values'][1]}, {item['values'][2]}"
    
    # Buscar el ID usando el legajo
    conn = conectar_db()
    cursor = conn.cursor()
    
    if legajo == "Sin legajo":
        # Si no tiene legajo, obtener por nombre como respaldo
        cursor.execute("SELECT id FROM Personal WHERE apellido = ? AND nombres = ? LIMIT 1", 
                      (item['values'][1], item['values'][2]))
    else:
        cursor.execute("SELECT id FROM Personal WHERE legajo = ?", (legajo,))
    
    resultado = cursor.fetchone()
    
    if not resultado:
        messagebox.showerror("Error", "No se pudo encontrar el empleado")
        conn.close()
        return
    
    empleado_id = resultado['id']
    
    respuesta = messagebox.askyesno(
        "Confirmar eliminación",
        f"¿Está seguro de dar de baja al empleado:\n{nombre} (Legajo: {legajo})?\n\nSe marcará como inactivo."
    )
    
    if respuesta:
        try:
            cursor.execute("UPDATE Personal SET fecha_baja = ? WHERE id = ?", 
                         (datetime.now().strftime('%Y-%m-%d'), empleado_id))
            conn.commit()
            
            if cursor.rowcount > 0:
                messagebox.showinfo("Éxito", "Empleado dado de baja correctamente")
                cargar_empleados(tree)
            else:
                messagebox.showerror("Error", "No se pudo dar de baja el empleado")
                
        except Exception as e:
            messagebox.showerror("Error", f"Error al dar de baja: {e}")
        finally:
            conn.close()

def exportar_a_csv(tree):
    """Exportar lista de empleados a CSV"""
    # Obtener todos los datos del treeview
    items = tree.get_children()
    if not items:
        messagebox.showwarning("Advertencia", "No hay datos para exportar")
        return
    
    # Pedir ubicación para guardar
    archivo = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("Archivos CSV", "*.csv"), ("Todos los archivos", "*.*")],
        title="Guardar como"
    )
    
    if not archivo:
        return
    
    try:
        with open(archivo, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Escribir encabezados - AHORA CON LEGAJO EN LUGAR DE ID
            encabezados = ['Legajo', 'Apellido', 'Nombres', 'Documento', 'Jerarquía', 
                          'Escala', 'Fecha Ingreso', 'Antigüedad']
            writer.writerow(encabezados)
            
            # Escribir datos
            for item in items:
                valores = tree.item(item)['values']
                writer.writerow(valores)
            
        messagebox.showinfo("Éxito", f"Datos exportados a:\n{archivo}")
        
    except Exception as e:
        messagebox.showerror("Error", f"Error al exportar: {e}")

# ============================================================================
# MÓDULO DE LIQUIDACIONES (COMPLETO - MISMO QUE ANTES)
# ============================================================================

def abrir_modulo_liquidaciones():
    """Abrir ventana principal de liquidaciones"""
    if LiquidacionCore is None:
        messagebox.showerror("Error", "Módulo de liquidaciones no disponible")
        return
    
    ventana_liquidaciones = tk.Toplevel()
    ventana_liquidaciones.title("💰 Sistema de Liquidaciones - ZIRCON")
    ventana_liquidaciones.geometry("1200x700")
    ventana_liquidaciones.configure(bg='#f0f0f0')
    
    # Configurar grid
    ventana_liquidaciones.grid_columnconfigure(0, weight=1)
    ventana_liquidaciones.grid_rowconfigure(1, weight=1)
    
    # Título
    lbl_titulo = tk.Label(ventana_liquidaciones, text="💰 SISTEMA DE LIQUIDACIONES - ZIRCON", 
                         font=('Arial', 16, 'bold'), bg='#2c3e50', fg='white',
                         pady=10)
    lbl_titulo.grid(row=0, column=0, sticky='ew', padx=10, pady=5)
    
    # Frame principal
    frame_principal = tk.Frame(ventana_liquidaciones, bg='#f0f0f0')
    frame_principal.grid(row=1, column=0, sticky='nsew', padx=10, pady=10)
    frame_principal.grid_columnconfigure(0, weight=1)
    frame_principal.grid_rowconfigure(0, weight=1)
    
    # Notebook (pestañas)
    notebook = ttk.Notebook(frame_principal)
    notebook.grid(row=0, column=0, sticky='nsew')
    
    # Pestaña 1: Nueva Liquidación
    frame_nueva = tk.Frame(notebook, bg='white')
    notebook.add(frame_nueva, text="➕ Nueva Liquidación")
    crear_pestana_nueva_liquidacion(frame_nueva)
    
    # Pestaña 2: Historial
    frame_historial = tk.Frame(notebook, bg='white')
    notebook.add(frame_historial, text="📋 Historial")
    crear_pestana_historial(frame_historial)
    
    # Pestaña 3: Recibos
    frame_recibos = tk.Frame(notebook, bg='white')
    notebook.add(frame_recibos, text="🧾 Recibos")
    crear_pestana_recibos(frame_recibos)
    
    # Pestaña 4: Configuración
    frame_config = tk.Frame(notebook, bg='white')
    notebook.add(frame_config, text="⚙️ Configuración")
    crear_pestana_config_liquidacion(frame_config)
    
    # Botón cerrar
    btn_cerrar = tk.Button(ventana_liquidaciones, text="Cerrar", 
                          command=ventana_liquidaciones.destroy,
                          bg='#e74c3c', fg='white', font=('Arial', 10, 'bold'),
                          padx=20, pady=5)
    btn_cerrar.grid(row=2, column=0, pady=10)

def crear_pestana_nueva_liquidacion(frame):
    """Crear pestaña para nueva liquidación"""
    # Variables
    var_periodo = tk.StringVar(value=datetime.now().strftime("%Y-%m"))
    var_empleado = tk.StringVar()
    var_conceptos = {}
    
    # Frame izquierdo (selección)
    frame_izquierdo = tk.Frame(frame, bg='white', bd=1, relief='solid')
    frame_izquierdo.grid(row=0, column=0, sticky='nsew', padx=5, pady=5)
    
    # Frame derecho (previsualización)
    frame_derecho = tk.Frame(frame, bg='white', bd=1, relief='solid')
    frame_derecho.grid(row=0, column=1, sticky='nsew', padx=5, pady=5)
    
    # Configurar pesos
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_columnconfigure(1, weight=2)
    frame.grid_rowconfigure(0, weight=1)
    
    # ===== LADO IZQUIERDO: SELECCIÓN =====
    lbl_seleccion = tk.Label(frame_izquierdo, text="Selección de Datos", 
                           font=('Arial', 12, 'bold'), bg='#2c3e50', fg='white')
    lbl_seleccion.pack(fill='x', pady=5)
    
    # Período
    frame_periodo = tk.Frame(frame_izquierdo, bg='white')
    frame_periodo.pack(fill='x', padx=10, pady=5)
    tk.Label(frame_periodo, text="Período (YYYY-MM):", bg='white').pack(side='left')
    tk.Entry(frame_periodo, textvariable=var_periodo, width=12).pack(side='left', padx=5)
    
    # Selección de empleado
    frame_emp = tk.Frame(frame_izquierdo, bg='white')
    frame_emp.pack(fill='x', padx=10, pady=5)
    tk.Label(frame_emp, text="Empleado:", bg='white').pack(side='left')
    
    combo_empleados = ttk.Combobox(frame_emp, textvariable=var_empleado, width=30)
    combo_empleados.pack(side='left', padx=5)
    
    # Cargar empleados
    def cargar_empleados_combo():
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id, apellido, nombres FROM Personal WHERE fecha_baja IS NULL ORDER BY apellido")
        empleados = cursor.fetchall()
        conn.close()
        
        lista_empleados = [f"{e['apellido']}, {e['nombres']} (ID: {e['id']})" for e in empleados]
        combo_empleados['values'] = lista_empleados
        if lista_empleados:
            combo_empleados.set(lista_empleados[0])
    
    cargar_empleados_combo()
    
    # Frame para conceptos seleccionables
    frame_conceptos = tk.LabelFrame(frame_izquierdo, text="Conceptos a Aplicar", 
                                   bg='white', font=('Arial', 10, 'bold'))
    frame_conceptos.pack(fill='both', expand=True, padx=10, pady=10)
    
    # Scrollbar para conceptos
    canvas_conceptos = tk.Canvas(frame_conceptos, bg='white')
    scrollbar_conceptos = tk.Scrollbar(frame_conceptos, orient='vertical', 
                                      command=canvas_conceptos.yview)
    scroll_frame_conceptos = tk.Frame(canvas_conceptos, bg='white')
    
    scroll_frame_conceptos.bind(
        "<Configure>",
        lambda e: canvas_conceptos.configure(scrollregion=canvas_conceptos.bbox("all"))
    )
    
    canvas_conceptos.create_window((0, 0), window=scroll_frame_conceptos, anchor="nw")
    canvas_conceptos.configure(yscrollcommand=scrollbar_conceptos.set)
    
    # Cargar conceptos configurables
    def cargar_conceptos_config():
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT codigo, concepto, aplica_automatico 
            FROM Config_Liquidacion 
            WHERE activo = 1 AND aplica_automatico = 0
            ORDER BY orden_calculo
        ''')
        conceptos = cursor.fetchall()
        conn.close()
        
        for widget in scroll_frame_conceptos.winfo_children():
            widget.destroy()
        
        for concepto in conceptos:
            var = tk.BooleanVar()
            var_conceptos[concepto['codigo']] = var
            
            chk = tk.Checkbutton(scroll_frame_conceptos, text=concepto['concepto'],
                               variable=var, bg='white', anchor='w')
            chk.pack(fill='x', padx=5, pady=2)
    
    cargar_conceptos_config()
    
    canvas_conceptos.pack(side='left', fill='both', expand=True)
    scrollbar_conceptos.pack(side='right', fill='y')
    
    # Botones de acción
    frame_botones = tk.Frame(frame_izquierdo, bg='white')
    frame_botones.pack(fill='x', padx=10, pady=10)
    
    def calcular_previa():
        """Calcular previsualización"""
        texto_empleado = var_empleado.get()
        if not texto_empleado or '(ID:' not in texto_empleado:
            messagebox.showerror("Error", "Seleccione un empleado válido")
            return
        
        empleado_id = int(texto_empleado.split('(ID:')[-1].replace(')', '').strip())
        periodo = var_periodo.get()
        
        conceptos_seleccionados = []
        for codigo, var_bool in var_conceptos.items():
            if var_bool.get():
                conceptos_seleccionados.append(codigo)
        
        try:
            core = LiquidacionCore()
            liquidacion = core.calcular_liquidacion(
                empleado_id=empleado_id,
                periodo=periodo,
                conceptos_aplicar=conceptos_seleccionados
            )
            core.cerrar()
            
            mostrar_previsualizacion(liquidacion)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al calcular: {str(e)}")
    
    def guardar_liquidacion():
        """Guardar liquidación en la base de datos"""
        texto_empleado = var_empleado.get()
        if not texto_empleado or '(ID:' not in texto_empleado:
            messagebox.showerror("Error", "Seleccione un empleado válido")
            return
        
        empleado_id = int(texto_empleado.split('(ID:')[-1].replace(')', '').strip())
        periodo = var_periodo.get()
        
        conceptos_seleccionados = []
        for codigo, var_bool in var_conceptos.items():
            if var_bool.get():
                conceptos_seleccionados.append(codigo)
        
        try:
            core = LiquidacionCore()
            liquidacion = core.calcular_liquidacion(
                empleado_id=empleado_id,
                periodo=periodo,
                conceptos_aplicar=conceptos_seleccionados
            )
            
            resultado = core.guardar_liquidacion(
                liquidacion_calculada=liquidacion,
                estado='BORRADOR',
                observaciones='Generado desde interfaz'
            )
            
            core.cerrar()
            
            if resultado['success']:
                messagebox.showinfo("Éxito", 
                    f"Liquidación guardada exitosamente\nID: {resultado['liquidacion_id']}\n"
                    f"Neto: ${resultado['totales']['neto']:,.2f}")
            else:
                messagebox.showerror("Error", resultado['error'])
                
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar: {str(e)}")
    
    tk.Button(frame_botones, text="🔍 Previsualizar", command=calcular_previa,
             bg='#3498db', fg='white').pack(side='left', padx=5)
    tk.Button(frame_botones, text="💾 Guardar Liquidación", command=guardar_liquidacion,
             bg='#2ecc71', fg='white').pack(side='left', padx=5)
    
    # ===== LADO DERECHO: PREVISUALIZACIÓN =====
    lbl_previa = tk.Label(frame_derecho, text="Previsualización", 
                         font=('Arial', 12, 'bold'), bg='#2c3e50', fg='white')
    lbl_previa.pack(fill='x', pady=5)
    
    frame_previa = tk.Frame(frame_derecho, bg='white')
    frame_previa.pack(fill='both', expand=True, padx=10, pady=10)
    
    columns = ('concepto', 'detalle', 'monto')
    tree_previa = ttk.Treeview(frame_previa, columns=columns, show='headings', height=15)
    
    tree_previa.heading('concepto', text='Concepto')
    tree_previa.heading('detalle', text='Detalle')
    tree_previa.heading('monto', text='Monto')
    
    tree_previa.column('concepto', width=150)
    tree_previa.column('detalle', width=200)
    tree_previa.column('monto', width=100, anchor='e')
    
    scrollbar_previa = tk.Scrollbar(frame_previa, orient='vertical', 
                                   command=tree_previa.yview)
    tree_previa.configure(yscrollcommand=scrollbar_previa.set)
    
    tree_previa.pack(side='left', fill='both', expand=True)
    scrollbar_previa.pack(side='right', fill='y')
    
    frame_totales = tk.Frame(frame_derecho, bg='white')
    frame_totales.pack(fill='x', padx=10, pady=5)
    
    lbl_total_bruto = tk.Label(frame_totales, text="Total Bruto: $0.00", 
                              font=('Arial', 10, 'bold'), bg='white')
    lbl_total_bruto.pack(anchor='e')
    
    lbl_total_descuentos = tk.Label(frame_totales, text="Total Descuentos: $0.00", 
                                   font=('Arial', 10), bg='white', fg='red')
    lbl_total_descuentos.pack(anchor='e')
    
    lbl_total_neto = tk.Label(frame_totales, text="Total Neto: $0.00", 
                             font=('Arial', 12, 'bold'), bg='white', fg='green')
    lbl_total_neto.pack(anchor='e')
    
    def mostrar_previsualizacion(liquidacion):
        """Mostrar liquidación en treeview"""
        for item in tree_previa.get_children():
            tree_previa.delete(item)
        
        tree_previa.insert('', 'end', values=('BASICO', 'Asignación al Grado', 
                                            f"${liquidacion['basico']:,.2f}"), 
                          tags=('total',))
        
        for haber in liquidacion['haberes']:
            tag = 'adicional' if 'ADIC' in haber['codigo'] else 'haber'
            detalle = f"{haber['descripcion']}"
            if haber['porcentaje'] > 0:
                detalle += f" ({haber['porcentaje']}%)"
            
            tree_previa.insert('', 'end', values=('HABER', detalle, 
                                                f"${haber['monto']:,.2f}"), 
                              tags=(tag,))
        
        for descuento in liquidacion['descuentos']:
            detalle = f"{descuento['descripcion']}"
            if descuento['porcentaje'] > 0:
                detalle += f" ({descuento['porcentaje']}%)"
            
            tree_previa.insert('', 'end', values=('DESCUENTO', detalle, 
                                                f"-${descuento['monto']:,.2f}"), 
                              tags=('descuento',))
        
        lbl_total_bruto.config(text=f"Total Bruto: ${liquidacion['totales']['bruto']:,.2f}")
        lbl_total_descuentos.config(text=f"Total Descuentos: ${liquidacion['totales']['descuentos']:,.2f}")
        lbl_total_neto.config(text=f"Total Neto: ${liquidacion['totales']['neto']:,.2f}")
        
        tree_previa.tag_configure('total', background='#e8f4f8')
        tree_previa.tag_configure('haber', background='#f0f8f0')
        tree_previa.tag_configure('adicional', background='#fff8e1')
        tree_previa.tag_configure('descuento', background='#ffeaea')

def crear_pestana_historial(frame):
    """Crear pestaña de historial de liquidaciones"""
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_rowconfigure(1, weight=1)
    
    # Frame de filtros
    frame_filtros = tk.Frame(frame, bg='white')
    frame_filtros.grid(row=0, column=0, sticky='ew', padx=10, pady=10)
    
    tk.Label(frame_filtros, text="Filtros:", bg='white').grid(row=0, column=0, padx=5)
    
    # Filtro por empleado
    var_filtro_empleado = tk.StringVar()
    tk.Label(frame_filtros, text="Empleado:", bg='white').grid(row=0, column=1, padx=5)
    combo_filtro_empleado = ttk.Combobox(frame_filtros, textvariable=var_filtro_empleado, width=30)
    combo_filtro_empleado.grid(row=0, column=2, padx=5)
    
    # Filtro por período
    var_filtro_periodo = tk.StringVar()
    tk.Label(frame_filtros, text="Período (YYYY-MM):", bg='white').grid(row=0, column=3, padx=5)
    entry_filtro_periodo = tk.Entry(frame_filtros, textvariable=var_filtro_periodo, width=12)
    entry_filtro_periodo.grid(row=0, column=4, padx=5)
    
    # Filtro por estado
    var_filtro_estado = tk.StringVar(value="TODOS")
    tk.Label(frame_filtros, text="Estado:", bg='white').grid(row=0, column=5, padx=5)
    combo_filtro_estado = ttk.Combobox(frame_filtros, textvariable=var_filtro_estado, 
                                      values=["TODOS", "BORRADOR", "CONFIRMADA", "PAGADA", "ANULADA"],
                                      width=12)
    combo_filtro_estado.grid(row=0, column=6, padx=5)
    
    # Botones de filtro
    def cargar_empleados_filtro():
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id, apellido, nombres FROM Personal ORDER BY apellido")
        empleados = cursor.fetchall()
        conn.close()
        
        lista = ["TODOS"] + [f"{e['apellido']}, {e['nombres']} (ID: {e['id']})" for e in empleados]
        combo_filtro_empleado['values'] = lista
        combo_filtro_empleado.set("TODOS")
    
    cargar_empleados_filtro()
    
    def filtrar_historial():
        empleado_texto = var_filtro_empleado.get()
        periodo = var_filtro_periodo.get() if var_filtro_periodo.get() else None
        estado = var_filtro_estado.get() if var_filtro_estado.get() != "TODOS" else None
        
        empleado_id = None
        if empleado_texto and empleado_texto != "TODOS" and '(ID:' in empleado_texto:
            empleado_id = int(empleado_texto.split('(ID:')[-1].replace(')', '').strip())
        
        core = LiquidacionCore()
        historial = core.obtener_historial(
            empleado_id=empleado_id,
            periodo=periodo,
            estado=estado,
            limit=50
        )
        core.cerrar()
        
        mostrar_historial(historial)
    
    btn_filtrar = tk.Button(frame_filtros, text="🔍 Filtrar", command=filtrar_historial,
                           bg='#3498db', fg='white')
    btn_filtrar.grid(row=0, column=7, padx=10)
    
    btn_limpiar = tk.Button(frame_filtros, text="🔄 Limpiar", 
                           command=lambda: [var_filtro_empleado.set("TODOS"),
                                           var_filtro_periodo.set(""),
                                           var_filtro_estado.set("TODOS"),
                                           filtrar_historial()],
                           bg='#95a5a6', fg='white')
    btn_limpiar.grid(row=0, column=8, padx=5)
    
    # Frame para tabla
    frame_tabla = tk.Frame(frame, bg='white')
    frame_tabla.grid(row=1, column=0, sticky='nsew', padx=10, pady=(0, 10))
    frame_tabla.grid_columnconfigure(0, weight=1)
    frame_tabla.grid_rowconfigure(0, weight=1)
    
    # Treeview para historial
    columns = ('id', 'empleado', 'periodo', 'fecha', 'bruto', 'descuentos', 'neto', 'estado')
    tree_historial = ttk.Treeview(frame_tabla, columns=columns, show='headings', height=15)
    
    tree_historial.heading('id', text='ID')
    tree_historial.heading('empleado', text='Empleado')
    tree_historial.heading('periodo', text='Período')
    tree_historial.heading('fecha', text='Fecha')
    tree_historial.heading('bruto', text='Bruto')
    tree_historial.heading('descuentos', text='Descuentos')
    tree_historial.heading('neto', text='Neto')
    tree_historial.heading('estado', text='Estado')
    
    tree_historial.column('id', width=50)
    tree_historial.column('empleado', width=150)
    tree_historial.column('periodo', width=80)
    tree_historial.column('fecha', width=90)
    tree_historial.column('bruto', width=90, anchor='e')
    tree_historial.column('descuentos', width=90, anchor='e')
    tree_historial.column('neto', width=90, anchor='e')
    tree_historial.column('estado', width=100)
    
    scrollbar = tk.Scrollbar(frame_tabla, orient='vertical', command=tree_historial.yview)
    tree_historial.configure(yscrollcommand=scrollbar.set)
    
    tree_historial.grid(row=0, column=0, sticky='nsew')
    scrollbar.grid(row=0, column=1, sticky='ns')
    
    # Frame para botones de acción
    frame_acciones = tk.Frame(frame, bg='white')
    frame_acciones.grid(row=2, column=0, sticky='e', padx=10, pady=10)
    
    def mostrar_historial(historial):
        """Mostrar historial en treeview"""
        for item in tree_historial.get_children():
            tree_historial.delete(item)
        
        for liq in historial:
            estado = liq['estado']
            color_tag = ''
            if estado == 'BORRADOR':
                color_tag = 'borrador'
            elif estado == 'CONFIRMADA':
                color_tag = 'confirmada'
            elif estado == 'PAGADA':
                color_tag = 'pagada'
            elif estado == 'ANULADA':
                color_tag = 'anulada'
            
            tree_historial.insert('', 'end', values=(
                liq['id'],
                f"{liq['apellido']}, {liq['nombres']}",
                liq['periodo'],
                liq['fecha_liquidacion'],
                f"${liq['total_bruto']:,.2f}",
                f"${liq['total_descuentos']:,.2f}",
                f"${liq['total_neto']:,.2f}",
                estado
            ), tags=(color_tag,))
        
        # Configurar colores
        tree_historial.tag_configure('borrador', background='#fff3cd')
        tree_historial.tag_configure('confirmada', background='#d1ecf1')
        tree_historial.tag_configure('pagada', background='#d4edda')
        tree_historial.tag_configure('anulada', background='#f8d7da')
    
    def ver_detalle():
        """Ver detalle de liquidación seleccionada"""
        seleccion = tree_historial.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione una liquidación")
            return
        
        item = tree_historial.item(seleccion[0])
        liquidacion_id = item['values'][0]
        
        mostrar_detalle_liquidacion(liquidacion_id)
    
    def cambiar_estado():
        """Cambiar estado de liquidación seleccionada"""
        seleccion = tree_historial.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione una liquidación")
            return
        
        item = tree_historial.item(seleccion[0])
        liquidacion_id = item['values'][0]
        estado_actual = item['values'][7]
        
        # Crear ventana para cambiar estado
        ventana_estado = tk.Toplevel()
        ventana_estado.title("Cambiar Estado")
        ventana_estado.geometry("300x200")
        
        tk.Label(ventana_estado, text=f"Liquidación ID: {liquidacion_id}", 
                font=('Arial', 10, 'bold')).pack(pady=10)
        tk.Label(ventana_estado, text=f"Estado actual: {estado_actual}").pack()
        
        var_nuevo_estado = tk.StringVar(value=estado_actual)
        tk.Label(ventana_estado, text="Nuevo estado:").pack(pady=5)
        
        combo_estados = ttk.Combobox(ventana_estado, textvariable=var_nuevo_estado,
                                    values=["BORRADOR", "CONFIRMADA", "PAGADA", "ANULADA"])
        combo_estados.pack(pady=5)
        
        def aplicar_cambio():
            nuevo_estado = var_nuevo_estado.get()
            core = LiquidacionCore()
            resultado = core.cambiar_estado_liquidacion(liquidacion_id, nuevo_estado)
            core.cerrar()
            
            if resultado['success']:
                messagebox.showinfo("Éxito", resultado['mensaje'])
                ventana_estado.destroy()
                filtrar_historial()
            else:
                messagebox.showerror("Error", resultado['error'])
        
        tk.Button(ventana_estado, text="Aplicar Cambio", command=aplicar_cambio,
                 bg='#2ecc71', fg='white').pack(pady=20)
    
    def eliminar_liquidacion():
        """Eliminar liquidación seleccionada"""
        seleccion = tree_historial.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione una liquidación")
            return
        
        item = tree_historial.item(seleccion[0])
        liquidacion_id = item['values'][0]
        estado_actual = item['values'][7]
        
        if estado_actual != 'BORRADOR':
            messagebox.showerror("Error", "Solo se pueden eliminar liquidaciones en estado BORRADOR")
            return
        
        respuesta = messagebox.askyesno("Confirmar", 
                                       f"¿Eliminar liquidación ID {liquidacion_id}?")
        if respuesta:
            core = LiquidacionCore()
            resultado = core.eliminar_liquidacion(liquidacion_id)
            core.cerrar()
            
            if resultado['success']:
                messagebox.showinfo("Éxito", resultado['mensaje'])
                filtrar_historial()
            else:
                messagebox.showerror("Error", resultado['error'])
    
    tk.Button(frame_acciones, text="👁️ Ver Detalle", command=ver_detalle,
             bg='#3498db', fg='white').pack(side='left', padx=5)
    tk.Button(frame_acciones, text="✏️ Cambiar Estado", command=cambiar_estado,
             bg='#f39c12', fg='white').pack(side='left', padx=5)
    tk.Button(frame_acciones, text="🗑️ Eliminar", command=eliminar_liquidacion,
             bg='#e74c3c', fg='white').pack(side='left', padx=5)
    
    # Cargar historial inicial
    filtrar_historial()

def crear_pestana_recibos(frame):
    """Crear pestaña de gestión de recibos"""
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_rowconfigure(1, weight=1)
    
    # Frame de controles
    frame_controles = tk.Frame(frame, bg='white')
    frame_controles.grid(row=0, column=0, sticky='ew', padx=10, pady=10)
    
    tk.Label(frame_controles, text="Recibos de Sueldo", font=('Arial', 12, 'bold'),
            bg='white').pack(side='left')
    
    btn_actualizar = tk.Button(frame_controles, text="🔄 Actualizar",
                              command=lambda: cargar_recibos(),
                              bg='#3498db', fg='white')
    btn_actualizar.pack(side='right', padx=5)
    
    # Frame para tabla
    frame_tabla = tk.Frame(frame, bg='white')
    frame_tabla.grid(row=1, column=0, sticky='nsew', padx=10, pady=(0, 10))
    frame_tabla.grid_columnconfigure(0, weight=1)
    frame_tabla.grid_rowconfigure(0, weight=1)
    
    # Treeview para recibos
    columns = ('id', 'numero', 'liquidacion_id', 'empleado', 'fecha', 'lugar', 'formato')
    tree_recibos = ttk.Treeview(frame_tabla, columns=columns, show='headings', height=15)
    
    tree_recibos.heading('id', text='ID Recibo')
    tree_recibos.heading('numero', text='Número')
    tree_recibos.heading('liquidacion_id', text='ID Liquidación')
    tree_recibos.heading('empleado', text='Empleado')
    tree_recibos.heading('fecha', text='Fecha Emisión')
    tree_recibos.heading('lugar', text='Lugar')
    tree_recibos.heading('formato', text='Formato')
    
    tree_recibos.column('id', width=80)
    tree_recibos.column('numero', width=100)
    tree_recibos.column('liquidacion_id', width=100)
    tree_recibos.column('empleado', width=150)
    tree_recibos.column('fecha', width=100)
    tree_recibos.column('lugar', width=120)
    tree_recibos.column('formato', width=80)
    
    scrollbar = tk.Scrollbar(frame_tabla, orient='vertical', command=tree_recibos.yview)
    tree_recibos.configure(yscrollcommand=scrollbar.set)
    
    tree_recibos.grid(row=0, column=0, sticky='nsew')
    scrollbar.grid(row=0, column=1, sticky='ns')
    
    # Frame para botones
    frame_botones = tk.Frame(frame, bg='white')
    frame_botones.grid(row=2, column=0, sticky='e', padx=10, pady=10)
    
    def cargar_recibos():
        """Cargar lista de recibos"""
        for item in tree_recibos.get_children():
            tree_recibos.delete(item)
        
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT r.*, p.apellido, p.nombres, l.periodo
            FROM Recibos r
            JOIN Liquidaciones l ON r.id_liquidacion = l.id
            JOIN Personal p ON l.id_personal = p.id
            ORDER BY r.fecha_emision DESC
        ''')
        
        recibos = cursor.fetchall()
        conn.close()
        
        for recibo in recibos:
            tree_recibos.insert('', 'end', values=(
                recibo['id'],
                recibo['numero_recibo'],
                recibo['id_liquidacion'],
                f"{recibo['apellido']}, {recibo['nombres']}",
                recibo['fecha_emision'],
                recibo['lugar_emision'],
                recibo['formato']
            ))
    
    def generar_recibo():
        """Generar recibo para liquidación seleccionada"""
        from tkinter import simpledialog
        
        liquidacion_id = simpledialog.askinteger("Generar Recibo", 
                                                "Ingrese ID de liquidación:")
        if not liquidacion_id:
            return
        
        try:
            core = LiquidacionCore()
            resultado = core.crear_recibo(liquidacion_id)
            core.cerrar()
            
            if resultado['success']:
                messagebox.showinfo("Éxito", 
                    f"Recibo generado exitosamente\nNúmero: {resultado['numero_recibo']}")
                cargar_recibos()
            else:
                messagebox.showerror("Error", resultado['error'])
        except Exception as e:
            messagebox.showerror("Error", f"Error al generar recibo: {str(e)}")
    
    def ver_recibo():
        """Ver/Imprimir recibo seleccionado"""
        seleccion = tree_recibos.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un recibo")
            return
        
        item = tree_recibos.item(seleccion[0])
        recibo_id = item['values'][0]
        numero_recibo = item['values'][1]
        
        messagebox.showinfo("Recibo", 
                          f"Recibo: {numero_recibo}\nID: {recibo_id}\n\n"
                          "Función de generación de PDF pendiente de implementar.")
    
    tk.Button(frame_botones, text="🧾 Generar Recibo", command=generar_recibo,
             bg='#2ecc71', fg='white').pack(side='left', padx=5)
    tk.Button(frame_botones, text="👁️ Ver Recibo", command=ver_recibo,
             bg='#3498db', fg='white').pack(side='left', padx=5)
    
    # Cargar recibos iniciales
    cargar_recibos()

def crear_pestana_config_liquidacion(frame):
    """Crear pestaña de configuración de liquidaciones"""
    frame.grid_columnconfigure(0, weight=1)
    frame.grid_rowconfigure(1, weight=1)
    
    # Frame de controles
    frame_controles = tk.Frame(frame, bg='white')
    frame_controles.grid(row=0, column=0, sticky='ew', padx=10, pady=10)
    
    tk.Label(frame_controles, text="Configuración de Conceptos", 
            font=('Arial', 12, 'bold'), bg='white').pack(side='left')
    
    btn_actualizar = tk.Button(frame_controles, text="🔄 Actualizar",
                              command=lambda: cargar_configuracion(),
                              bg='#3498db', fg='white')
    btn_actualizar.pack(side='right', padx=5)
    
    # Frame para tabla
    frame_tabla = tk.Frame(frame, bg='white')
    frame_tabla.grid(row=1, column=0, sticky='nsew', padx=10, pady=(0, 10))
    frame_tabla.grid_columnconfigure(0, weight=1)
    frame_tabla.grid_rowconfigure(0, weight=1)
    
    # Treeview para configuración
    columns = ('id', 'codigo', 'concepto', 'tipo', 'porcentaje', 'automatico', 'orden', 'activo')
    tree_config = ttk.Treeview(frame_tabla, columns=columns, show='headings', height=15)
    
    tree_config.heading('id', text='ID')
    tree_config.heading('codigo', text='Código')
    tree_config.heading('concepto', text='Concepto')
    tree_config.heading('tipo', text='Tipo')
    tree_config.heading('porcentaje', text='% Base')
    tree_config.heading('automatico', text='Auto')
    tree_config.heading('orden', text='Orden')
    tree_config.heading('activo', text='Activo')
    
    tree_config.column('id', width=50)
    tree_config.column('codigo', width=100)
    tree_config.column('concepto', width=200)
    tree_config.column('tipo', width=80)
    tree_config.column('porcentaje', width=80, anchor='e')
    tree_config.column('automatico', width=50, anchor='center')
    tree_config.column('orden', width=60, anchor='e')
    tree_config.column('activo', width=50, anchor='center')
    
    scrollbar = tk.Scrollbar(frame_tabla, orient='vertical', command=tree_config.yview)
    tree_config.configure(yscrollcommand=scrollbar.set)
    
    tree_config.grid(row=0, column=0, sticky='nsew')
    scrollbar.grid(row=0, column=1, sticky='ns')
    
    def cargar_configuracion():
        """Cargar configuración de conceptos"""
        for item in tree_config.get_children():
            tree_config.delete(item)
        
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM Config_Liquidacion 
            ORDER BY orden_calculo
        ''')
        
        conceptos = cursor.fetchall()
        conn.close()
        
        for concepto in conceptos:
            tree_config.insert('', 'end', values=(
                concepto['id'],
                concepto['codigo'],
                concepto['concepto'],
                concepto['tipo'],
                f"{concepto['porcentaje_base'] or 0}%",
                '✓' if concepto['aplica_automatico'] else '✗',
                concepto['orden_calculo'],
                '✓' if concepto['activo'] else '✗'
            ))
    
    # Frame para botones
    frame_botones = tk.Frame(frame, bg='white')
    frame_botones.grid(row=2, column=0, sticky='e', padx=10, pady=10)
    
    def editar_concepto():
        """Editar concepto seleccionado"""
        seleccion = tree_config.selection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un concepto")
            return
        
        item = tree_config.item(seleccion[0])
        concepto_id = item['values'][0]
        
        messagebox.showinfo("Editar", 
                          f"Editar concepto ID: {concepto_id}\n\n"
                          "Función de edición pendiente de implementar.")
    
    tk.Button(frame_botones, text="✏️ Editar Concepto", command=editar_concepto,
             bg='#f39c12', fg='white').pack(side='left', padx=5)
    
    # Cargar configuración inicial
    cargar_configuracion()

def mostrar_detalle_liquidacion(liquidacion_id):
    """Mostrar ventana con detalle completo de liquidación"""
    core = LiquidacionCore()
    liquidacion = core.obtener_liquidacion(liquidacion_id)
    core.cerrar()
    
    if not liquidacion:
        messagebox.showerror("Error", "Liquidación no encontrada")
        return
    
    ventana_detalle = tk.Toplevel()
    ventana_detalle.title(f"Detalle Liquidación ID: {liquidacion_id}")
    ventana_detalle.geometry("800x600")
    
    # Título
    tk.Label(ventana_detalle, 
            text=f"LIQUIDACIÓN - {liquidacion['apellido']}, {liquidacion['nombres']}",
            font=('Arial', 14, 'bold')).pack(pady=10)
    
    # Información general
    frame_info = tk.Frame(ventana_detalle)
    frame_info.pack(fill='x', padx=20, pady=10)
    
    info_text = f"""
    Período: {liquidacion['periodo']}
    Fecha Liquidación: {liquidacion['fecha_liquidacion']}
    Estado: {liquidacion['estado']}
    """
    tk.Label(frame_info, text=info_text, justify='left', font=('Arial', 10)).pack()
    
    # Frame para detalle con scroll
    frame_detalle = tk.Frame(ventana_detalle)
    frame_detalle.pack(fill='both', expand=True, padx=20, pady=10)
    
    # Treeview para detalles
    columns = ('tipo', 'descripcion', 'monto')
    tree_detalle = ttk.Treeview(frame_detalle, columns=columns, show='headings', height=15)
    
    tree_detalle.heading('tipo', text='Tipo')
    tree_detalle.heading('descripcion', text='Descripción')
    tree_detalle.heading('monto', text='Monto')
    
    tree_detalle.column('tipo', width=100)
    tree_detalle.column('descripcion', width=400)
    tree_detalle.column('monto', width=100, anchor='e')
    
    scrollbar = tk.Scrollbar(frame_detalle, orient='vertical', command=tree_detalle.yview)
    tree_detalle.configure(yscrollcommand=scrollbar.set)
    
    tree_detalle.pack(side='left', fill='both', expand=True)
    scrollbar.pack(side='right', fill='y')
    
    # Mostrar detalles
    total_haberes = 0
    total_descuentos = 0
    
    for detalle in liquidacion.get('detalles', []):
        tipo = detalle['tipo']
        descripcion = detalle['descripcion']
        monto = detalle['monto']
        
        tag = tipo.lower()
        signo = '-' if tipo == 'DESCUENTO' else ''
        
        tree_detalle.insert('', 'end', values=(
            tipo,
            descripcion,
            f"{signo}${monto:,.2f}"
        ), tags=(tag,))
        
        if tipo == 'DESCUENTO':
            total_descuentos += monto
        else:
            total_haberes += monto
    
    # Configurar colores
    tree_detalle.tag_configure('haber', background='#f0f8f0')
    tree_detalle.tag_configure('descuento', background='#ffeaea')
    tree_detalle.tag_configure('bonificacion', background='#fff8e1')
    
    # Totales
    frame_totales = tk.Frame(ventana_detalle)
    frame_totales.pack(fill='x', padx=20, pady=10)
    
    tk.Label(frame_totales, text=f"Total Haberes: ${total_haberes:,.2f}",
            font=('Arial', 10, 'bold')).pack(anchor='e')
    tk.Label(frame_totales, text=f"Total Descuentos: ${total_descuentos:,.2f}",
            font=('Arial', 10), fg='red').pack(anchor='e')
    tk.Label(frame_totales, text=f"Total Neto: ${liquidacion['total_neto']:,.2f}",
            font=('Arial', 12, 'bold'), fg='green').pack(anchor='e')
    
    # Botón cerrar
    tk.Button(ventana_detalle, text="Cerrar", command=ventana_detalle.destroy,
             bg='#3498db', fg='white', padx=20).pack(pady=10)

# ============================================================================
# INTERFAZ PRINCIPAL - HÍBRIDA (LO MEJOR DE AMBAS)
# ============================================================================

def crear_interfaz_principal():
    """Crear la interfaz gráfica principal - VERSIÓN HÍBRIDA"""
    ventana = tk.Tk()
    ventana.title("Sistema de Gestión de Empleados - ZIRCON")
    ventana.geometry("1200x700")
    ventana.configure(bg='#f0f0f0')
    
    # Título principal - SOLO ZIRCON
    lbl_titulo = tk.Label(
        ventana,
        text="🏢 SISTEMA DE GESTIÓN DE EMPLEADOS - ZIRCON",
        font=('Arial', 18, 'bold'),
        bg='#2c3e50',
        fg='white',
        pady=15
    )
    lbl_titulo.pack(fill='x', padx=10, pady=5)
    
    # Frame principal
    frame_principal = tk.Frame(ventana, bg='#ecf0f1')
    frame_principal.pack(fill='both', expand=True, padx=10, pady=10)
    
    # Frame para búsqueda (ESTILO ZIRCON)
    frame_busqueda = tk.Frame(frame_principal, bg='#ecf0f1')
    frame_busqueda.pack(fill='x', pady=(0, 10))
    
    tk.Label(frame_busqueda, text="Buscar:", bg='#ecf0f1', 
             font=('Arial', 10)).pack(side='left', padx=(0, 5))
    
    search_var = tk.StringVar()
    search_entry = tk.Entry(frame_busqueda, textvariable=search_var, width=40)
    search_entry.pack(side='left', padx=5)
    
    def buscar_empleados():
        cargar_empleados(tree, search_var.get())
    
    def limpiar_busqueda():
        search_var.set("")
        cargar_empleados(tree, "")
    
    search_entry.bind('<KeyRelease>', lambda e: buscar_empleados())
    
    tk.Button(frame_busqueda, text="🔍 Buscar", command=buscar_empleados,
             bg='#3498db', fg='white', font=('Arial', 9)).pack(side='left', padx=5)
    tk.Button(frame_busqueda, text="🔄 Limpiar", command=limpiar_busqueda,
             bg='#95a5a6', fg='white', font=('Arial', 9)).pack(side='left', padx=5)
    
    # Frame para botones superiores - CON BOTÓN "VER"
    frame_botones = tk.Frame(frame_principal, bg='#ecf0f1')
    frame_botones.pack(fill='x', pady=(0, 10))
    
    # Botones principales (7 botones como tu versión ZIRCON)
    botones_config = [
        ("⚙️ Inicializar BD", crear_tablas, '#3498db'),
        ("➕ Nuevo Empleado", lambda: abrir_formulario_empleado(tree, None), '#2ecc71'),
        ("👁️ Ver Empleado", lambda: ver_empleado_detalle(tree), '#3498db'),  # NUEVO BOTÓN
        ("✏️ Editar Empleado", lambda: editar_empleado(tree), '#f39c12'),
        ("🗑️ Eliminar Empleado", lambda: eliminar_empleado(tree), '#e74c3c'),
        ("💰 Calcular Liquidación", abrir_modulo_liquidaciones, '#9b59b6'),
        ("📊 Exportar a CSV", lambda: exportar_a_csv(tree), '#1abc9c')
    ]
    
    for i, (texto, comando, color) in enumerate(botones_config):
        btn = tk.Button(
            frame_botones,
            text=texto,
            command=comando,
            bg=color,
            fg='white',
            font=('Arial', 10, 'bold'),
            padx=10,
            pady=8
        )
        btn.grid(row=0, column=i, padx=2, pady=5, sticky='ew')
        frame_botones.grid_columnconfigure(i, weight=1)
    
    # Frame para la tabla
    frame_tabla = tk.Frame(frame_principal, bg='white')
    frame_tabla.pack(fill='both', expand=True)
    
    # Configurar grid para el frame de la tabla
    frame_tabla.grid_columnconfigure(0, weight=1)
    frame_tabla.grid_rowconfigure(0, weight=1)
    
    # Crear Treeview con scrollbars
    columns = ('legajo', 'apellido', 'nombres', 'documento', 'jerarquia', 'escala', 'fecha_ingreso', 'antiguedad')
    tree = ttk.Treeview(frame_tabla, columns=columns, show='headings', height=20)
    
    # Configurar encabezados - AHORA CON LEGAJO EN LUGAR DE ID
    tree.heading('legajo', text='Legajo')
    tree.heading('apellido', text='Apellido')
    tree.heading('nombres', text='Nombres')
    tree.heading('documento', text='Documento')
    tree.heading('jerarquia', text='Jerarquía')
    tree.heading('escala', text='Escala')
    tree.heading('fecha_ingreso', text='Fecha Ingreso')
    tree.heading('antiguedad', text='Antigüedad (años)')
    
    # Configurar columnas
    tree.column('legajo', width=80, anchor='center')  # Ancho ajustado para legajo
    tree.column('apellido', width=150)
    tree.column('nombres', width=150)
    tree.column('documento', width=100, anchor='center')
    tree.column('jerarquia', width=120)
    tree.column('escala', width=120)
    tree.column('fecha_ingreso', width=100, anchor='center')
    tree.column('antiguedad', width=100, anchor='center')
    
    # Scrollbars
    scrollbar_y = tk.Scrollbar(frame_tabla, orient='vertical', command=tree.yview)
    scrollbar_x = tk.Scrollbar(frame_tabla, orient='horizontal', command=tree.xview)
    tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
    
    # Posicionar elementos
    tree.grid(row=0, column=0, sticky='nsew')
    scrollbar_y.grid(row=0, column=1, sticky='ns')
    scrollbar_x.grid(row=1, column=0, sticky='ew')
    
    # Frame para estadísticas (ESTILO ZIRCON)
    frame_stats = tk.Frame(frame_principal, bg='#ecf0f1')
    frame_stats.pack(fill='x', pady=(10, 0))
    
    lbl_stats = tk.Label(
        frame_stats,
        text="👥 Total empleados: 0",
        font=('Arial', 10),
        bg='#ecf0f1'
    )
    lbl_stats.pack(side='left', padx=10, pady=5)
    
    def actualizar_estadisticas():
        conn = conectar_db()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM Personal WHERE fecha_baja IS NULL")
        total = cursor.fetchone()[0]
        conn.close()
        lbl_stats.config(text=f"👥 Total empleados activos: {total}")
    
    # Botón para actualizar lista
    btn_actualizar = tk.Button(
        frame_stats,
        text="🔄 Actualizar Lista",
        command=lambda: [cargar_empleados(tree, ""), actualizar_estadisticas()],
        bg='#95a5a6',
        fg='white',
        font=('Arial', 9),
        padx=10,
        pady=4
    )
    btn_actualizar.pack(side='right', padx=10, pady=5)
    
    # Footer - SOLO ZIRCON
    lbl_footer = tk.Label(
        ventana,
        text="Sistema de Gestión de Empleados - © 2024 ZIRCON",
        font=('Arial', 9),
        bg='#2c3e50',
        fg='white',
        pady=10
    )
    lbl_footer.pack(fill='x', side='bottom', padx=10, pady=5)
    
    # Cargar datos iniciales
    cargar_empleados(tree, "")
    actualizar_estadisticas()
    
    return ventana, tree

# ============================================================================
# EJECUCIÓN PRINCIPAL
# ============================================================================

def main():
    """Función principal"""
    print("🚀 Iniciando Sistema ZIRCON...")
    
    # Verificar si existe la base de datos
    if not os.path.exists('liquidaciones.db'):
        respuesta = messagebox.askyesno(
            "Base de datos no encontrada",
            "La base de datos no existe. ¿Desea crearla ahora?"
        )
        if respuesta:
            crear_tablas()
        else:
            print("Saliendo del sistema...")
            return
    
    # Crear interfaz
    ventana, tree = crear_interfaz_principal()
    
    # Manejar cierre de ventana
    ventana.protocol("WM_DELETE_WINDOW", lambda: [
        print("👋 Saliendo del sistema ZIRCON..."),
        ventana.destroy(),
        sys.exit()
    ])
    
    # Iniciar loop principal
    ventana.mainloop()

if __name__ == "__main__":
    main()