# 📊 Plataforma de IA Operativa - Gestión de Proyectos

Una herramienta analítica local diseñada para extraer, procesar y auditar cronogramas de Microsoft Project (`.mpp`) integrando metodologías de Valor Ganado (EVM) y el motor cognitivo de Anthropic (Claude).

![Vista del Dashboard](Directorio - resultados_pruebas) 

## 💡 El Problema y la Solución

El análisis profundo de proyectos operativos en software tradicional (como MS Project) suele ser un proceso manual y tedioso, dificultando la identificación rápida de cuellos de botella en tareas de campo (como levantamientos o documentaciones técnicas). 

Esta plataforma nace de la necesidad de **simplificar la analítica de proyectos**. Al extraer los datos en bruto y pasarlos por un motor de Gestión de Valor Ganado (EVM) acoplado a Inteligencia Artificial, la gerencia y los coordinadores obtienen de primera mano planes de acción claros sobre los puntos críticos de la ruta crítica, optimizando la toma de decisiones.

## 🛠️ Stack Tecnológico

*   **Frontend & Dashboarding:** Streamlit, Plotly (Gráficos interactivos).
*   **Backend & Extracción:** Python, `pywin32` (Interfaz COM para leer la base de datos de MS Project en segundo plano).
*   **Motor Cognitivo:** API de Anthropic (Modelo: Claude Sonnet 5).

## ⚙️ Flujo de Trabajo Principal

1.  **Ingesta:** Carga segura y local del archivo `.mpp`.
2.  **Extracción Silenciosa:** Un script en Python invoca la interfaz COM de Windows para extraer métricas precisas (Horas reales vs previstas, porcentajes físicos, recursos y notas).
3.  **Procesamiento EVM:** Cálculo automático del Índice de Eficiencia Global y renderizado en un Flash Report interactivo.
4.  **Puente Cognitivo:** El JSON extraído se envía como contexto al LLM, permitiendo al usuario auditar el cronograma mediante lenguaje natural con respuestas instantáneas.

## 🚀 Instalación y Puesta en Marcha

**Requisito previo:** Al usar `pywin32` para interactuar con archivos `.mpp`, el sistema **debe** ejecutarse en un entorno Windows que tenga instalado Microsoft Project.

### 1. Clonar el repositorio
```bash
git clone https://github.com/Betico1239/MCP_MVP_FullProjectApp_v.1.2.git
cd tu-repositorio
```

### 2. Configurar el Entorno Virtual
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configurar Credenciales (API Key)
```bash
# .streamlit/secrets.toml
ANTHROPIC_API_KEY = "sk-ant-tu-llave-aqui"
```

###  4. Ejecutar la Aplicación
```bash
streamlit run app.py
```

## 🗺️ Trabajo a Futuro (Roadmap)

**Control de Versiones (Snapshots)**: Implementación de una arquitectura de guardado jerárquico para almacenar múltiples instantáneas `.json` de un mismo proyecto a lo largo del tiempo.

**Comparativa Temporal**: Lógica analítica para cruzar el estado actual frente a líneas base históricas y renderizar curvas de desviación automáticas.

