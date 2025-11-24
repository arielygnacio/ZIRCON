import tkinter as tk
from tkinter import messagebox, simpledialog

class SistemaEmpleados:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Gestión de Empleados")
        self.root.geometry("400x200")
        
        # Diccionario para almacenar empleados (en una aplicación real usarías una base de datos)
        self.empleados = {}
        
        # Crear y configurar la interfaz
        self.crear_interfaz()
    
    def crear_interfaz(self):
        # Título
        titulo = tk.Label(self.root, text="Sistema de Empleados", 
                         font=("Arial", 16, "bold"))
        titulo.pack(pady=20)
        
        # Frame para los botones
        frame_botones = tk.Frame(self.root)
        frame_botones.pack(pady=20)
        
        # Botón para cargar empleado
        btn_cargar = tk.Button(frame_botones, 
                              text="Cargar Empleado", 
                              command=self.cargar_empleado,
                              bg="lightblue",
                              font=("Arial", 12),
                              width=15,
                              height=2)
        btn_cargar.grid(row=0, column=0, padx=20, pady=10)
        
        # Botón para consultar empleado
        btn_consultar = tk.Button(frame_botones, 
                                 text="Consultar Empleado", 
                                 command=self.consultar_empleado,
                                 bg="lightgreen",
                                 font=("Arial", 12),
                                 width=15,
                                 height=2)
        btn_consultar.grid(row=0, column=1, padx=20, pady=10)
        
        # Etiqueta para mostrar información
        self.lbl_info = tk.Label(self.root, text="", font=("Arial", 10))
        self.lbl_info.pack(pady=10)
    
    def cargar_empleado(self):
        # Ventana para ingresar datos del empleado
        self.ventana_carga = tk.Toplevel(self.root)
        self.ventana_carga.title("Cargar Nuevo Empleado")
        self.ventana_carga.geometry("300x250")
        
        # Campos del formulario
        tk.Label(self.ventana_carga, text="ID Empleado:").pack(pady=5)
        self.entry_id = tk.Entry(self.ventana_carga, width=30)
        self.entry_id.pack(pady=5)
        
        tk.Label(self.ventana_carga, text="Nombre:").pack(pady=5)
        self.entry_nombre = tk.Entry(self.ventana_carga, width=30)
        self.entry_nombre.pack(pady=5)
        
        tk.Label(self.ventana_carga, text="Cargo:").pack(pady=5)
        self.entry_cargo = tk.Entry(self.ventana_carga, width=30)
        self.entry_cargo.pack(pady=5)
        
        tk.Label(self.ventana_carga, text="Salario:").pack(pady=5)
        self.entry_salario = tk.Entry(self.ventana_carga, width=30)
        self.entry_salario.pack(pady=5)
        
        # Botón para guardar
        btn_guardar = tk.Button(self.ventana_carga, 
                               text="Guardar Empleado", 
                               command=self.guardar_empleado,
                               bg="lightblue")
        btn_guardar.pack(pady=10)
    
    def guardar_empleado(self):
        try:
            id_empleado = self.entry_id.get().strip()
            nombre = self.entry_nombre.get().strip()
            cargo = self.entry_cargo.get().strip()
            salario = self.entry_salario.get().strip()
            
            if not all([id_empleado, nombre, cargo, salario]):
                messagebox.showerror("Error", "Todos los campos son obligatorios")
                return
            
            # Guardar empleado
            self.empleados[id_empleado] = {
                'nombre': nombre,
                'cargo': cargo,
                'salario': salario
            }
            
            messagebox.showinfo("Éxito", f"Empleado {nombre} guardado correctamente")
            self.ventana_carga.destroy()
            self.lbl_info.config(text=f"Empleado cargado: {nombre} - ID: {id_empleado}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al guardar empleado: {str(e)}")
    
    def consultar_empleado(self):
        # Pedir ID del empleado a consultar
        id_empleado = simpledialog.askstring("Consultar Empleado", 
                                           "Ingrese el ID del empleado:")
        
        if id_empleado:
            if id_empleado in self.empleados:
                empleado = self.empleados[id_empleado]
                info = f"ID: {id_empleado}\nNombre: {empleado['nombre']}\nCargo: {empleado['cargo']}\nSalario: {empleado['salario']}"
                messagebox.showinfo("Información del Empleado", info)
                self.lbl_info.config(text=f"Consultado: {empleado['nombre']}")
            else:
                messagebox.showerror("Error", "Empleado no encontrado")
                self.lbl_info.config(text="Empleado no encontrado")

# Crear y ejecutar la aplicación
if __name__ == "__main__":
    root = tk.Tk()
    app = SistemaEmpleados(root)
    root.mainloop()