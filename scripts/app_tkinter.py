# scripts/app_tkinter.py
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import pandas as pd
from datetime import datetime
import os

class AppLiquidaciones:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Liquidaciones - Policía")
        self.root.geometry("800x600")
        
        # Conexión a la base de datos
        self.db_path = os.path.join(os.path.dirname(__file__), '..', 'liquidaciones.db')
        self.conn = sqlite3.connect(self.db_path)
        
        self.crear_interfaz()
    
    def crear_interfaz(self):
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Título
        titulo = ttk.Label(main_frame, text="SISTEMA DE LIQUIDACIONES POLICIALES", 
                          font=("Arial", 16, "bold"))
        titulo.grid(row=0, column=0, columnspan=2, pady=(0, 20))
        
        # Búsqueda por legajo
        ttk.Label(main_frame, text="Buscar por Legajo:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.entry_legajo = ttk.Entry(main_frame, width=15)
        self.entry_legajo.grid(row=1, column=1, sticky=tk.W, pady=5)
        ttk.Button(main_frame, text="🔍 Buscar", 
                  command=self.buscar_por_legajo).grid(row=1, column=2, padx=(10,0))
        
        # Búsqueda por apellido
        ttk.Label(main_frame, text="Buscar por Apellido:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.entry_apellido = ttk.Entry(main_frame, width=20)
        self.entry_apellido.grid(row=2, column=1, sticky=tk.W, pady=5)
        ttk.Button(main_frame, text="🔍 Buscar", 
                  command=self.buscar_por_apellido).grid(row=2, column=2, padx=(10,0))
        
        # Lista de resultados de búsqueda
        ttk.Label(main_frame, text="Personal Encontrado:").grid(row=3, column=0, sticky=tk.W, pady=(20,5))
        
        self.tree = ttk.Treeview(main_frame, columns=('Legajo', 'Apellido', 'Nombre', 'Jerarquía'), 
                                show='headings', height=8)
        self.tree.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # Configurar columnas
        self.tree.heading('Legajo', text='Legajo')
        self.tree.heading('Apellido', text='Apellido')
        self.tree.heading('Nombre', text='Nombre')
        self.tree.heading('Jerarquía', text='Jerarquía')
        
        self.tree.column('Legajo', width=80)
        self.tree.column('Apellido', width=150)
        self.tree.column('Nombre', width=150)
        self.tree.column('Jerarquía', width=150)
        
        # Bind double click
        self.tree.bind('<Double-1>', self.seleccionar_personal)
        
        # Frame de resultados
        self.frame_resultado = ttk.LabelFrame(main_frame, text="Liquidación", padding="10")
        self.frame_resultado.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(20,0))
        
        # Botones
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=6, column=0, columnspan=3, pady=20)
        
        ttk.Button(btn_frame, text="🖨️ Generar Recibo PDF", 
                  command=self.generar_pdf).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📊 Ver Historial", 
                  command=self.ver_historial).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🧹 Limpiar", 
                  command=self.limpiar).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="❌ Salir", 
                  command=self.salir).pack(side=tk.LEFT, padx=5)
        
        # Cargar algunos datos iniciales
        self.cargar_personal_inicial()
    
    def cargar_personal_inicial(self):
        """Carga algunos registros de personal al iniciar"""
        query = """
        SELECT p.legajo, p.apellido, p.nombre, es.jerarquia
        FROM Personal p 
        LEFT JOIN Escalas_Salariales es ON p.id_escala_salarial = es.id 
        LIMIT 20
        """
        df = pd.read_sql_query(query, self.conn)
        self.mostrar_resultados(df)
    
    def buscar_por_legajo(self):
        """Busca personal por legajo"""
        legajo = self.entry_legajo.get().strip()
        if not legajo:
            messagebox.showwarning("Advertencia", "Ingrese un legajo para buscar")
            return
        
        query = """
        SELECT p.legajo, p.apellido, p.nombre, es.jerarquia
        FROM Personal p 
        LEFT JOIN Escalas_Salariales es ON p.id_escala_salarial = es.id 
        WHERE p.legajo LIKE ?
        """
        df = pd.read_sql_query(query, self.conn, params=[f'%{legajo}%'])
        self.mostrar_resultados(df)
    
    def buscar_por_apellido(self):
        """Busca personal por apellido"""
        apellido = self.entry_apellido.get().strip()
        if not apellido:
            messagebox.showwarning("Advertencia", "Ingrese un apellido para buscar")
            return
        
        query = """
        SELECT p.legajo, p.apellido, p.nombre, es.jerarquia
        FROM Personal p 
        LEFT JOIN Escalas_Salariales es ON p.id_escala_salarial = es.id 
        WHERE p.apellido LIKE ?
        """
        df = pd.read_sql_query(query, self.conn, params=[f'%{apellido}%'])
        self.mostrar_resultados(df)
    
    def mostrar_resultados(self, df):
        """Muestra resultados en el Treeview"""
        # Limpiar treeview
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Agregar nuevos resultados
        for _, row in df.iterrows():
            self.tree.insert('', 'end', values=(
                row['legajo'], row['apellido'], row['nombre'], row['jerarquia']
            ))
    
    def seleccionar_personal(self, event):
        """Cuando se selecciona personal de la lista"""
        selection = self.tree.selection()
        if not selection:
            return
        
        item = self.tree.item(selection[0])
        legajo = item['values'][0]
        
        # Calcular liquidación
        liquidacion = self.calcular_liquidacion(legajo)
        
        if 'error' in liquidacion:
            messagebox.showerror("Error", liquidacion['error'])
            return
        
        # Mostrar resultados
        self.mostrar_liquidacion(liquidacion)
    
    def calcular_liquidacion(self, legajo):
        """Calcula la liquidación (similar a tu función anterior)"""
        try:
            query = """
            SELECT p.*, es.jerarquia, es.asignacion_al_grado
            FROM Personal p 
            LEFT JOIN Escalas_Salariales es ON p.id_escala_salarial = es.id 
            WHERE p.legajo = ?
            """
            df = pd.read_sql_query(query, self.conn, params=[legajo])
            
            if df.empty:
                return {"error": f"Personal con legajo {legajo} no encontrado"}
            
            personal = df.iloc[0]
            
            if pd.isna(personal['id_escala_salarial']) or not personal['asignacion_al_grado']:
                return {"error": f"Personal sin escala salarial asignada"}
            
            # Calcular años y días de escalafón
            años, dias = self.calcular_escalafon(personal['fecha_ingreso'])
            
            # Calcular conceptos
            asignacion = personal['asignacion_al_grado']
            escalafon = (asignacion * años * 0.02) + (asignacion * (dias / 365.25) * 0.02)
            titulo = asignacion * (personal['porcentaje_titulo'] / 100) if personal['porcentaje_titulo'] else 0
            riesgo = asignacion * 0.10
            dcto_1950 = asignacion * 0.20
            
            total = asignacion + escalafon + titulo + riesgo + dcto_1950
            
            return {
                'legajo': legajo,
                'nombre': f"{personal['apellido']}, {personal['nombre']}",
                'jerarquia': str(personal['jerarquia']).split('\n')[0].strip(),
                'sueldo_basico': asignacion,
                'escalafon': escalafon,
                'titulo': titulo,
                'riesgo_nocturno': riesgo,
                'dcto_1950': dcto_1950,
                'total_haberes': total
            }
            
        except Exception as e:
            return {"error": f"Error en liquidación: {str(e)}"}
    
    def calcular_escalafon(self, fecha_ingreso):
        if not fecha_ingreso:
            return 0, 0
        hoy = datetime.now().date()
        if isinstance(fecha_ingreso, str):
            try:
                fecha_ingreso = datetime.strptime(fecha_ingreso, '%Y-%m-%d').date()
            except ValueError:
                return 0, 0
        dias_totales = (hoy - fecha_ingreso).days
        if dias_totales <= 0:
            return 0, 0
        años = dias_totales // 365
        dias_restantes = dias_totales % 365
        return años, dias_restantes
    
    def mostrar_liquidacion(self, liquidacion):
        """Muestra la liquidación en la interfaz"""
        # Limpiar frame anterior
        for widget in self.frame_resultado.winfo_children():
            widget.destroy()
        
        # Mostrar información básica
        ttk.Label(self.frame_resultado, text=f"Personal: {liquidacion['nombre']}", 
                 font=("Arial", 10, "bold")).grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Label(self.frame_resultado, text=f"Jerarquía: {liquidacion['jerarquia']}").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Label(self.frame_resultado, text=f"Legajo: {liquidacion['legajo']}").grid(row=2, column=0, sticky=tk.W, pady=2)
        
        # Mostrar conceptos
        ttk.Label(self.frame_resultado, text="CONCEPTOS:", font=("Arial", 9, "bold")).grid(row=3, column=0, sticky=tk.W, pady=(10,5))
        
        ttk.Label(self.frame_resultado, text=f"Sueldo Básico: ${liquidacion['sueldo_basico']:,.2f}").grid(row=4, column=0, sticky=tk.W)
        ttk.Label(self.frame_resultado, text=f"Escalafón: ${liquidacion['escalafon']:,.2f}").grid(row=5, column=0, sticky=tk.W)
        ttk.Label(self.frame_resultado, text=f"Título: ${liquidacion['titulo']:,.2f}").grid(row=6, column=0, sticky=tk.W)
        ttk.Label(self.frame_resultado, text=f"Riesgo Nocturno: ${liquidacion['riesgo_nocturno']:,.2f}").grid(row=7, column=0, sticky=tk.W)
        ttk.Label(self.frame_resultado, text=f"Dcto 1950: ${liquidacion['dcto_1950']:,.2f}").grid(row=8, column=0, sticky=tk.W)
        
        # Total
        ttk.Label(self.frame_resultado, text=f"TOTAL: ${liquidacion['total_haberes']:,.2f}", 
                 font=("Arial", 10, "bold")).grid(row=9, column=0, sticky=tk.W, pady=(10,0))
    
    def generar_pdf(self):
        messagebox.showinfo("PDF", "Función de PDF en desarrollo...")
    
    def ver_historial(self):
        messagebox.showinfo("Historial", "Función de historial en desarrollo...")
    
    def limpiar(self):
        self.entry_legajo.delete(0, tk.END)
        self.entry_apellido.delete(0, tk.END)
        self.cargar_personal_inicial()
        # Limpiar resultados
        for widget in self.frame_resultado.winfo_children():
            widget.destroy()
    
    def salir(self):
        self.conn.close()
        self.root.quit()

if __name__ == "__main__":
    root = tk.Tk()
    app = AppLiquidaciones(root)
    root.mainloop()