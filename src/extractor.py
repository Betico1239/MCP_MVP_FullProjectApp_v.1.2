#Generar un primer vistazo del estado de salud del proyecto con parámetros predefinidos.

import win32com.client
import os
import json
from datetime import datetime

def procesar_mpp_a_json(ruta_temp_mpp):
    """
    Recibe la ruta de un archivo temporal .mpp cargado desde Streamlit en la carperta temp_mpp,
    extrae todas las métricas de control (horas, fechas, EVM, recursos) 
    y guarda un Snapshot (JSON) en la carpeta de historial - Lógica pendiente a implementar - 15/07/2026.
    """
    # 1. Se deben definir rutas dinámicas - vienen del archivo app.py
    ruta_actual = os.path.dirname(os.path.abspath(__file__))
    ruta_raiz = os.path.dirname(ruta_actual)
    ruta_snapshots = os.path.join(ruta_raiz, 'snapshots')
    
    # Aseguramos que la carpeta de historial exista
    os.makedirs(ruta_snapshots, exist_ok=True)
    
    mpp_app = None
    try:
        # 2. Conexión COM en segundo plano - permite la comunicación con el Modelo de Objetos de MS Project, 
        # ofrecido por Microsoft a través de la librería win32com.client.
        mpp_app = win32com.client.Dispatch("MSProject.Application")
        mpp_app.Visible = False 
        mpp_app.DisplayAlerts = False 
        
        # Se busca ahorrar la mayor cantidad de recursos posibles, evitando que aparezcan ventanas emergentes 
        # de alerta.
        #Se ejecuta en segundo plano, sin mostrar la interfaz de MS Project.
        
        # Abrimos el archivo que el usuario arrastró a la web
        mpp_app.FileOpenEx(ruta_temp_mpp)
        proyecto = mpp_app.ActiveProject
        
        # 3. Por regla se define la siguiente Nomenclatura del Snapshot 
        # (Ej:Optimizacion_EMS_2026-07-13_15-30-00.json)
        fecha_str = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        nombre_limpio = "".join(c if c.isalnum() else "_" for c in proyecto.Title)
        nombre_archivo_json = f"{nombre_limpio}_{fecha_str}.json"
        ruta_json = os.path.join(ruta_snapshots, nombre_archivo_json)
        
        # 4. Estructura de Datos - JSON
        paquete_datos = {
            "metadata": {
                "nombre_proyecto": proyecto.Title,
                "fecha_snapshot": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "total_tareas": proyecto.Tasks.Count
            },
            "tareas": []
        }
        
        # 5. Iteración y Extracción Profunda
        for tarea in proyecto.Tasks:
            if tarea is not None:
                # Clasificación de jerarquía por tipos de tarea
                if tarea.Summary: tipo = "RESUMEN"
                elif tarea.Milestone: tipo = "HITO"
                else: tipo = "TAREA"
                
                # Manejo de horas (conversión de minutos a horas)
                try:
                    t_previsto = round(float(tarea.BaselineWork) / 60, 2)
                    t_real = round(float(tarea.ActualWork) / 60, 2)
                except Exception:
                    t_previsto, t_real = 0.0, 0.0

                # Manejo de porcentajes de avance
                try:
                    pct_fisico = float(tarea.PercentComplete)
                    pct_trabajo = float(tarea.PercentWorkComplete)
                except Exception:
                    pct_fisico, pct_trabajo = 0.0, 0.0

                # Construcción del objeto de tarea con la data completa - tarea por tarea
                datos_tarea = {
                    "id": tarea.ID,
                    "tipo": tipo,
                    "nombre": str(tarea.Name),
                    "recursos": str(tarea.ResourceNames) if tarea.ResourceNames else "Sin asignar",
                    "es_ruta_critica": tarea.Critical,
                    
                    # Horas de Esfuerzo
                    "horas_previstas": t_previsto,
                    "horas_reales": t_real,
                    
                    # Porcentajes
                    "avance_fisico_pct": pct_fisico,
                    "avance_esfuerzo_pct": pct_trabajo,
                    
                    # Cronograma (Fechas)
                    "inicio_previsto": str(tarea.BaselineStart),
                    "fin_previsto": str(tarea.BaselineFinish),
                    "inicio_real": str(tarea.ActualStart),
                    
                    # Notas de Campo (Ej: Hallazgos en levantamientos de campo)
                    "notas": str(tarea.Notes) if tarea.Notes else ""
                }
                
                paquete_datos["tareas"].append(datos_tarea)
        
        # 6. Guardar el archivo JSON
        with open(ruta_json, 'w', encoding='utf-8') as archivo:
            json.dump(paquete_datos, archivo, ensure_ascii=False, indent=4)
            
        # 7. Retornar éxito a la interfaz web (Streamlit) ----
        # TODO: (V2.0 - Roadmap) - Módulo de Snapshots y Control de Versiones
        # La arquitectura actual está preparada para guardar instantáneas del proyecto (.json).
        # Próximos pasos para desarrollo futuro:
        # 1. Crear jerarquía de directorios por proyecto: snapshots/{nombre_proyecto}/
        # 2. Implementar lógica comparativa para cruzar el snapshot actual vs líneas base históricas.
        # 3. Visualizar desviaciones en el dashboard.
        return {
            "status": "success", 
            "json_path": ruta_json, 
            "datos": paquete_datos
        }
                
    except Exception as e:
        # Retornar el error para que Streamlit lo muestre en pantalla
        return {
            "status": "error", 
            "mensaje": str(e)
        }
        
    finally:
        # Cierre OBLIGATORIO para no dejar colgada la memoria - cerrar la aplicación de MS Project
        if mpp_app is not None:
            mpp_app.FileCloseEx(0)
            mpp_app.Quit()