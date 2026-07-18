import streamlit as st
import os
from datetime import datetime
import plotly.graph_objects as go
import anthropic

#Funcion que permite extraer la información de un archivo MPP y guardarla en un JSON
from src.extractor import procesar_mpp_a_json

# Tarifas oficiales de Claude 4.5 Sonnet (USD por token) - Actualizado a 2026-07-15
# Estos costos empiezan a regir desde el 1 de septiembre
#COSTO_INPUT_TOKEN = 3.00 / 1_000_000
#COSTO_OUTPUT_TOKEN = 15.00 / 1_000_000

#Estos costos son por temas de nivelación costo/uso
COSTO_INPUT_TOKEN = 2.00 / 1_000_000
COSTO_OUTPUT_TOKEN = 10.00 / 1_000_000

fav_icon = "icon.png"

#Información (título, ícono, layout y estado inicial de la barra lateral)
st.set_page_config(
    page_title="Control de Proyectos | Soltec S.A.",
    page_icon=fav_icon,
    layout="wide",
    initial_sidebar_state="expanded"
)

# Se definen Rutas Absolutas para la carpeta temporal y la carpeta de snapshots
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_DIR = os.path.join(BASE_DIR, "temp_mpp")
SNAPSHOTS_DIR = os.path.join(BASE_DIR, "snapshots")

def main():
    st.title("Plataforma de IA Operativa - Gestión de Proyectos")
    st.markdown("Suba el archivo de MS Project (.mpp) para generar un diagnóstico instantáneo y estructurado.")
    st.divider()

    # FLUJO 1: La interfaz de usuario permite subir un archivo .mpp desde la web
    uploaded_file = st.file_uploader("Arrastre su archivo de Microsoft Project (.mpp) aquí", type=["mpp"])

    if uploaded_file is not None:
        
        # FLUJO 2: Procesamiento del archivo .mpp y extracción de datos operativos
        with st.spinner("Procesando archivo de MS Project y extrayendo datos operativos..."):
            temp_path = os.path.join(TEMP_DIR, uploaded_file.name)
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            # Se hace uso de la función que procesa los archivos .mpp to json
            resultado = procesar_mpp_a_json(temp_path)
            
            if resultado["status"] == "success":
                st.success(f"Archivo procesado. Snapshot guardado en el historial de versiones.")
                
                # Guardamos los datos extraídos en la memoria temporal de la web (Session State)
                # para que el Flash Report y el Chat puedan usarlos de inmediato
                st.session_state.datos_actuales = resultado["datos"]
                
                # Eliminamos el .mpp temporal para mantener limpio el servidor local
                os.remove(temp_path)
            else:
                st.error(f"Error al extraer los datos: {resultado['mensaje']}")

        
        # FLUJO 3: Diseño del Flash Report (KPIs y Gráficos Interactivos) - JSON expuesto en la sesión
        st.markdown("### 📈 Flash Report: Salud del Proyecto")
        
        # 1. Verificamos si ya hay datos extraídos en la memoria de la sesión
        if "datos_actuales" in st.session_state:
            tareas = st.session_state.datos_actuales.get("tareas", [])
            
            # Filtramos solo las "TAREAS" operativas para evitar doble conteo con "RESÚMENES"
            tareas_operativas = [t for t in tareas if t["tipo"] == "TAREA"]
            
            # 2. Cálculos base (Sumatoria de horas)
            total_previsto = sum(t["horas_previstas"] for t in tareas_operativas)
            total_real = sum(t["horas_reales"] for t in tareas_operativas)
            
            # 3. Cálculo del Valor Ganado (EV = Línea Base * % Avance Físico)
            valor_ganado = sum(t["horas_previstas"] * (t["avance_fisico_pct"] / 100) for t in tareas_operativas)
            
            # 4. Cálculo de KPIs Ejecutivos
            # Avance Físico Global = (Valor Ganado / Total Previsto) * 100
            avance_global = (valor_ganado / total_previsto * 100) if total_previsto > 0 else 0
            
            # Índice de Eficiencia (CPI = Valor Ganado / Trabajo Real) - Indice en tiempo Cronograma SPI
            # > 1.0 es excelente (hacemos más con menos horas), < 1.0 es alerta (consumimos muchas horas para poco avance)
            indice_eficiencia = (valor_ganado / total_real) if total_real > 0 else 0.0

            #Al tener el desglose de costos del proyecto puede añadirse en el JSON - Curva S-Curve y análisis #de costos vs avance físico (EVM) - Roadmap V2.0
            
            # 5. Configuración visual condicional para la eficiencia 
            estado_salud = "Saludable" if indice_eficiencia >= 1.0 else "Alerta de Desviación"
            color_delta = "normal" if indice_eficiencia >= 1.0 else "inverse" # 'inverse' vuelve el rojo negativo
            
            # 6. Renderizado de las tarjetas con datos reales
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric(label="Horas Previstas (Línea Base)", 
                          value=f"{total_previsto:.1f} Hrs", 
                          delta=f"{total_real:.1f} Hrs consumidas", 
                          delta_color="off")
            with col2:
                st.metric(label="Avance Físico Global", 
                          value=f"{avance_global:.1f} %", 
                          delta="Progreso ponderado (EVM)", 
                          delta_color="off")
            with col3:
                st.metric(label="Índice de Eficiencia de Esfuerzo", 
                          value=f"{indice_eficiencia:.2f}", 
                          delta=estado_salud, 
                          delta_color=color_delta)
                
        else:
            # Estado inicial (Placeholders vacíos antes de subir el archivo)
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric(label="Horas Previstas (Línea Base)", value="0.0 Hrs", delta="Esperando archivo...")
            with col2:
                st.metric(label="Avance Físico Global", value="0.0 %", delta="Esperando archivo...")
            with col3:
                st.metric(label="Índice de Eficiencia", value="0.00", delta="Esperando archivo...")

        # --- INICIO DE LOS GRÁFICOS INTERACTIVOS --- tipo dashboard power BI
        st.markdown("#### 📊 Análisis de Ejecución y Estado Operativo")
        
        # Dividimos la pantalla en dos columnas (70% izquierda, 30% derecha)
        col_graf1, col_graf2 = st.columns([7, 3])
        
        with col_graf1:
            # 1. GRÁFICO DE BARRAS (Esfuerzo por Tarea)
            tareas_grafico = sorted(tareas_operativas, key=lambda x: x["horas_previstas"], reverse=False)
            nombres = [t["nombre"][:30] + "..." if len(t["nombre"]) > 30 else t["nombre"] for t in tareas_grafico]
            horas_previstas = [t["horas_previstas"] for t in tareas_grafico]
            horas_reales = [t["horas_reales"] for t in tareas_grafico]
            
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(
                y=nombres, x=horas_previstas, name='Trabajo Previsto', 
                orientation='h', marker=dict(color='#3B82F6') 
            ))
            fig_bar.add_trace(go.Bar(
                y=nombres, x=horas_reales, name='Trabajo Real', 
                orientation='h', marker=dict(color='#10B981') 
            ))
            
            fig_bar.update_layout(
                    barmode='group',
                    height=400,
                    # Aumentamos el margen inferior (b=60) para hacerle espacio a la leyenda
                    margin=dict(l=0, r=0, t=30, b=60), 
                    # Movemos la leyenda abajo (y=-0.15), anclada desde arriba y centrada
                    legend=dict(orientation="h", yanchor="top", y=-0.15, xanchor="center", x=0.5), 
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)'
                )
            st.plotly_chart(fig_bar, width="stretch")

        with col_graf2:
            # 2. GRÁFICO DE ANILLO (Estado de las Tareas)
            completadas = sum(1 for t in tareas_operativas if t["avance_fisico_pct"] == 100)
            en_progreso = sum(1 for t in tareas_operativas if 0 < t["avance_fisico_pct"] < 100)
            sin_iniciar = sum(1 for t in tareas_operativas if t["avance_fisico_pct"] == 0)
            
            fig_pie = go.Figure(data=[go.Pie(
                labels=['Completadas', 'En Progreso', 'Sin Iniciar'],
                values=[completadas, en_progreso, sin_iniciar],
                hole=.5, # Esto lo convierte en un anillo
                marker_colors=['#10B981', '#F59E0B', '#475569'] # Verde, Naranja, Gris oscuro
            )])
            
            fig_pie.update_layout(
                height=400,
                margin=dict(l=20, r=20, t=30, b=0),
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_pie, width="stretch")
        # --- FIN DE LOS GRÁFICOS INTERACTIVOS ---

        st.divider()

        
        # FLUJO 4: Interacción con la API de Anthropic y automatización del análisis de Proyectos (CHAT)
        st.markdown("### 💬 Asistente Analítico (Claude 5 Sonnet)")

        # Dibujar mensajes anteriores
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Si el usuario escribe algo...
        if prompt := st.chat_input("Consulte desviaciones, estado de tareas o cuellos de botella..."):
            
            # 1. Mostrar mensaje del usuario
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # 2. Preparar el Payload (El paquete de datos para Claude)
            # Solo enviamos el JSON si ya se cargó un archivo
            contexto_json = ""
            if "datos_actuales" in st.session_state:
                import json
                contexto_json = json.dumps(st.session_state.datos_actuales, ensure_ascii=False)
            
            system_prompt = f"""
            Eres un gerente de proyectos experto en EVM (Gestión del Valor Ganado).
            Analiza el siguiente cronograma en formato JSON y responde a las dudas del usuario.
            Sé directo, usa un tono corporativo y enfócate en tareas operativas, evitando listas genéricas.
            CRONOGRAMA ACTUAL:
            {contexto_json}
            """

            # 3. Llamada a la API de Anthropic
            with st.chat_message("assistant"):
                respuesta_placeholder = st.empty()
                with st.spinner("Analizando cronograma..."):
                    try:
                        # 1. Conexión segura
                        cliente = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
                        
                        respuesta_placeholder = st.empty()
                        
                        with st.spinner("Analizando cronograma con la API..."):
                            # 2. Petición estándar según la documentación
                            respuesta_api = cliente.messages.create(
                                model="claude-sonnet-5", 
                                max_tokens=8192,
                                system=system_prompt,
                                messages=[
                                    {"role": m["role"], "content": m["content"]}
                                    for m in st.session_state.messages
                                ]
                            )
                            
                            # 3. Extracción segura del JSON (Iteramos sobre la lista "content")

                            #Debugging: Mostrar la respuesta cruda de la API para inspección
                            #st.write("🛠️ **DEBUG API RAW RESPONSE:**")
                            #st.write(respuesta_api) # Esto imprimirá toda la estructura en la interfaz
                            
                            #texto_respuesta = "*(Esperando extraer el texto correctamente tras depurar...)*"

                            texto_respuesta = ""
                            for bloque in respuesta_api.content:
                                if bloque.type == "text":
                                    texto_respuesta += bloque.text
                            
                            # 4. Extracción de métricas de uso desde el objeto "usage"
                            in_tokens = respuesta_api.usage.input_tokens
                            out_tokens = respuesta_api.usage.output_tokens
                            costo_prompt = (in_tokens * COSTO_INPUT_TOKEN) + (out_tokens * COSTO_OUTPUT_TOKEN)
                            
                            # 5. Actualizar el panel lateral
                            st.session_state.tokens_acumulados += (in_tokens + out_tokens)
                            st.session_state.costo_acumulado += costo_prompt

                            # 6. Renderizar respuesta con las métricas anexadas
                            texto_final = f"{texto_respuesta}\n\n---\n*⏱️ Costo de esta consulta: ${costo_prompt:.4f} USD | Tokens: {in_tokens+out_tokens}*"
                            respuesta_placeholder.markdown(texto_final)
                            
                            # 7. Guardar en el historial de Streamlit
                            st.session_state.messages.append({"role": "assistant", "content": texto_final})

                    except Exception as e:
                        # Imprimimos el error crudo si llega a fallar algo en la estructura
                        st.error(f"Error en la estructura de la petición: {repr(e)}")

if __name__ == "__main__":
    main()