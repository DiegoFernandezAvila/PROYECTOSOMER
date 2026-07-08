# ==========================================
# ARCHIVO: 2_Finanzas.py (ACTUALIZADO - CORTE 1 UNIFICADO Y SIN RECORTE DE CÓDIGO)
# ==========================================
import pyodbc
import pandas as pd
from datetime import datetime, timedelta, timezone
import streamlit as st
import base64
import io
import re
from thefuzz import fuzz 
import os
from dotenv import load_dotenv
import unicodedata

# ==========================================
# 1. CONFIGURACIÓN Y CONEXIÓN (AZURE)
# ==========================================
st.set_page_config(page_title="Finanzas - OMER", page_icon="💰", layout="wide")

# 💡 FORZAR ZONA HORARIA DE MÉXICO (UTC-6)
TZ_MEX = timezone(timedelta(hours=-6))

def ahora_mexico():
    return datetime.now(TZ_MEX)


# 💡 NUEVO: FUNCIÓN DE DÍAS FESTIVOS (Sincronizada con Operación)
def es_dia_festivo_mexico(dt):
    """Evalúa los días festivos oficiales de México (Ley Federal del Trabajo)"""
    mes = dt.month
    dia = dt.day
    dia_semana = dt.weekday()

    # Festivos fijos
    if (mes == 1 and dia == 1) or        (mes == 5 and dia == 1) or        (mes == 9 and dia == 16) or        (mes == 12 and dia == 25):
        return True

    # Festivos móviles (Lunes)
    if mes == 2 and dia_semana == 0 and 1 <= dia <= 7: return True # 1er Lunes Febrero
    if mes == 3 and dia_semana == 0 and 15 <= dia <= 21: return True # 3er Lunes Marzo
    if mes == 11 and dia_semana == 0 and 15 <= dia <= 21: return True # 3er Lunes Noviembre

    # Transición del Poder Ejecutivo (1 de Octubre, cada 6 años a partir de 2024)
    if mes == 10 and dia == 1 and (dt.year - 2024) % 6 == 0: return True

    return False

# --- BLOQUE DE ESTILO CORPORATIVO PARA LA BARRA LATERAL ---
st.markdown("""
    <style>
        /* 1. Fondo de la barra lateral siempre blanco */
        [data-testid="stSidebar"] {
            background-color: #FFFFFF !important;
        }

        /* 2. Color de los textos de los menús (No seleccionados) en negro */
        [data-testid="stSidebarNav"] span {
            color: #000000 !important;
            font-weight: bold;
        }

        /* 3. Color del icono al lado de los textos en negro */
        [data-testid="stSidebarNav"] svg {
            fill: #000000 !important;
        }

        /* 4. Diseño del menú que ESTÁ SELECCIONADO (Fondo rojo OMER y letra blanca) */
        [data-testid="stSidebarNav"] a[aria-current="page"] {
            background-color: #E63946 !important; 
        }
        [data-testid="stSidebarNav"] a[aria-current="page"] span {
            color: #FFFFFF !important; 
        }
    </style>
""", unsafe_allow_html=True)
# ----------------------------------------------------------


# 💡 Leemos las contraseñas para la nube
load_dotenv("CONTRASEÑAS.env", override=True)

server = os.getenv("SQL_SERVER_1")
database = os.getenv("SQL_DATABASE_1")
username = os.getenv("SQL_USER_1")
password = os.getenv("SQL_PASSWORD_1")

# 💡 AQUI SE ENCRIPTÓ LA CONTRASEÑA (Solo lee del .env)
pass_finanzas = os.getenv("PASS_FINANZAS")

driver = "{ODBC Driver 17 for SQL Server}"  
# 💡 Cadena de conexión estricta de Azure
conn_str = f"DRIVER={driver};SERVER=tcp:{server},1433;DATABASE={database};UID={username};PWD={password};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"

# 💡 Ruta relativa para la nube (leyendo desde tu carpeta assets)
ruta_logo = "assets/LOGO_OMER_FINANZAS.png" 

def obtener_base64_imagen(ruta):
    try:
        with open(ruta, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except Exception:
        return ""

logo_b64 = obtener_base64_imagen(ruta_logo)

# ==========================================
# 2. DISEÑO CSS
# ==========================================
estilo_html = f"""
<style>
header[data-testid="stHeader"] {{
    display: none !important;
    visibility: hidden !important;
}}

.stApp {{
    background-image: linear-gradient(rgba(10,15,30,0.85), rgba(10,15,30,0.85)), url("data:image/jpeg;base64,{logo_b64}");
    background-size: cover; background-position: center; background-attachment: fixed;
}}

.block-container {{ 
    background: rgba(20,25,45,0.75) !important; 
    padding: 2rem; 
    padding-top: 1.5rem !important;
    border-radius: 12px; 
}}

h1 {{ font-size: 2.5rem !important; }}
h2 {{ font-size: 2rem !important; }}
h3 {{ font-size: 1.5rem !important; }}
label {{ font-size: 1rem !important; font-weight: bold !important; }}
p, li {{ font-size: 1rem !important; }}

/* ---> AQUÍ AGREGAMOS LAS MÉTRICAS EN BLANCO <--- */
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {{ 
    color: #FFFFFF !important; 
}}

h1, h2, h3, h4, h5, h6, p, label, li, span {{ 
    color: white !important; 
    background-color: transparent !important; 
    padding: 0 !important;
    border-radius: 0 !important;
    text-shadow: none !important;
}}

button[data-baseweb="tab"] {{
    background-color: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    margin-right: 0 !important;
    padding: 10px 15px !important;
}}
button[data-baseweb="tab"][aria-selected="true"] {{
    border-bottom: 2px solid #e11d48 !important; 
}}
button[data-baseweb="tab"] p {{
    font-size: 1.1rem !important;
    font-weight: bold !important;
}}

input, textarea, select {{ 
    background-color: rgba(255,255,255,0.95) !important; 
    color: black !important; 
    border-radius: 8px !important; 
    font-size: 1rem !important;
}}

div[data-testid="stFormSubmitButton"] > button,
div[data-testid="stButton"] > button:not([kind="primary"]) {{
    background-color: #e11d48 !important; 
    color: white !important;
    border: none !important;
    font-weight: bold !important;
    transition: background-color 0.2s ease;
}}
div[data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stButton"] > button:not([kind="primary"]):hover {{ 
    background-color: #be123c !important; 
}}
div[data-testid="stFormSubmitButton"] > button:active,
div[data-testid="stFormSubmitButton"] > button:focus:active,
div[data-testid="stButton"] > button:not([kind="primary"]):active,
div[data-testid="stButton"] > button:not([kind="primary"]):focus:active {{
    background-color: #16a34a !important; 
    color: white !important;
}}
</style>
<div style="position: fixed; bottom: 10px; right: 20px; color: #666; font-size: 12px; z-index: 1000;">Desarrollado por: Ing. Diego Fernández</div>
"""
st.markdown(estilo_html, unsafe_allow_html=True)

# ==========================================
# 3. CONTROL DE SESIÓN
# ==========================================
if 'finanzas_logged_in' not in st.session_state:
    st.session_state.finanzas_logged_in = False

# ==========================================
# 4. LÓGICA DE COLORES Y ALERTA (FUZZY)
# ==========================================

# 💡 FUNCIÓN AUXILIAR: Normalizar texto para fuzzy matching
def limpiar_texto_fuzzy(texto):
    """
    Normaliza texto para comparación fuzzy:
    - Convierte a mayúsculas
    - Elimina acentos
    - Elimina puntuación común
    - Normaliza espacios
    """
    if not texto or pd.isna(texto):
        return ""

    texto = str(texto).strip().upper()

    # Eliminar acentos (NFD decomposition + filter non-spacing marks)
    texto = ''.join(c for c in unicodedata.normalize('NFD', texto) 
                   if unicodedata.category(c) != 'Mn')

    # Eliminar puntuación y caracteres especiales comunes en nombres
    for char in [".", ",", "-", "_", "(", ")", "/", "\\"]:
        texto = texto.replace(char, " ")

    # Eliminar sufijos comunes que no aportan a la identidad
    sufijos_a_ignorar = [" JR", " SR", " II", " III", " IV", " V", " ING", " LIC", " MTRO", " DR"]
    for sufijo in sufijos_a_ignorar:
        texto = texto.replace(sufijo, "")

    # Normalizar espacios múltiples
    texto = " ".join(texto.split())

    return texto


def validar_ajenos(row):
    # Validar Supervisor
    sup_captura_raw = str(row.get('SUPERVISOR', '')).strip().upper()
    sup_oficial_plaza_raw = str(row.get('FS_SUPERVISOR', '')).strip().upper()

    # Validar Técnico
    plaza_captura_raw = str(row.get('PLAZA_DEL_SERVICIO', '')).strip().upper()
    plaza_base_tec_raw = str(row.get('PLAZA_BASE_TECNICO', '')).strip().upper()

    # 💡 NORMALIZAR textos para fuzzy matching (sin alterar los originales para el mensaje)
    sup_captura = limpiar_texto_fuzzy(sup_captura_raw)
    sup_oficial_plaza = limpiar_texto_fuzzy(sup_oficial_plaza_raw)
    plaza_captura = limpiar_texto_fuzzy(plaza_captura_raw)
    plaza_base_tec = limpiar_texto_fuzzy(plaza_base_tec_raw)

    alertas = []

    # --- VALIDACIÓN DE SUPERVISOR ---
    if sup_oficial_plaza_raw in ['NONE', 'NAN', '', 'SIN ASIGNAR']: 
        alertas.append('⚠️ SUP. SIN ASIGNAR EN FS')
    else:
        # 💡 USAR MÚLTIPLES ALGORITMOS DE FUZZY para mayor robustez
        score_token = fuzz.token_set_ratio(sup_captura, sup_oficial_plaza)
        score_partial = fuzz.partial_ratio(sup_captura, sup_oficial_plaza)
        score_ratio = fuzz.ratio(sup_captura, sup_oficial_plaza)

        # 💡 SCORE COMBINADO: Si cualquiera de los scores principales pasa, es válido
        # token_set_ratio es el más permisivo para reordenamiento de palabras
        # partial_ratio detecta si uno está contenido en otro
        es_similar = (score_token >= 75) or (score_partial >= 80) or (score_ratio >= 70)

        if not es_similar:
            alertas.append(f'SUP. AJENO (ES DE: {sup_oficial_plaza_raw})')

    # --- VALIDACIÓN DE TÉCNICO ---
    if plaza_base_tec_raw not in ['NONE', 'NAN', '', 'SIN ASIGNAR']:
        score_token_tec = fuzz.token_set_ratio(plaza_captura, plaza_base_tec)
        score_partial_tec = fuzz.partial_ratio(plaza_captura, plaza_base_tec)

        es_similar_tec = (score_token_tec >= 75) or (score_partial_tec >= 80)

        if not es_similar_tec:
            alertas.append(f'TÉCNICO AJENO (SU PLAZA: {plaza_base_tec_raw})')

    if alertas:
        return "⚠️ " + " | ".join(alertas)
    return '✅ CORRESPONDE'

def colorear_filas(row):
    veces = row.get('NUMERO_DE_VECES_VIATICADO', 1)
    if pd.isna(veces): veces = 1

    autoriza = str(row.get('AUTORIZA', '')).upper().strip()

    # 1. Ampliamos las palabras que NO deben contar como aprobación de un Gerente
    palabras_ignoradas = ["NONE", "NAN", "NULL", "N/A", "NO APLICA", "AUTOMATICO", "SISTEMA", "0", ""]
    if autoriza in palabras_ignoradas: 
        autoriza = ""

    # 2. Si la app guardó el nombre del propio supervisor, lo invalidamos.
    supervisor_captura = str(row.get('SUPERVISOR', '')).upper().strip()
    if autoriza != "" and autoriza == supervisor_captura:
        autoriza = ""

    validacion_sup = str(row.get('VALIDACION_SUPERVISOR', '')).upper()
    estatus_servicio = str(row.get('ESTATUS_DEL_SERVICIO', '')).upper().strip()

    es_rechazado = autoriza.startswith('RECHAZADO')
    es_repetido = int(veces) > 1
    es_ajeno = 'AJENO' in validacion_sup
    es_aprobado_lider = (autoriza != "") and not es_rechazado
    es_atendido_cancelado = estatus_servicio in ['ATENDIDO', 'CANCELADO']

    # 💡 JERARQUÍA EN CASCADA (El orden define quién gana)
    if es_repetido and es_rechazado:
        color = 'background-color: #FFA500; color: black;' # Naranja
    elif es_rechazado:
        color = 'background-color: #FF0000; color: white;' # Rojo
    elif es_ajeno and es_aprobado_lider:
        color = 'background-color: #ADD8E6; color: black;' # Azul Claro 
    elif es_ajeno:
        color = 'background-color: #FFB6C1; color: black;' # Rosa pálido
    elif es_atendido_cancelado:
        color = 'background-color: #D8BFD8; color: black;' # Lavanda (Atendido/Cancelado)
    elif es_repetido:
        color = 'background-color: #FFFF00; color: black;' # Amarillo
    elif es_aprobado_lider or not es_repetido:
        color = 'background-color: #89F336; color: black;' # Verde
    else:
        color = 'background-color: #FFFF00; color: black;' 

    return [color] * len(row)

def obtener_alertas_pendientes():
    try:
        conn = pyodbc.connect(conn_str)
        # 💡 ORDENAMIENTO: Agregado MIN(ID) para ordenar cortes por el primer registro
        query = """
            SELECT FECHA, CORTE, COUNT(*) AS PENDIENTES, MIN(ID) as PRIMER_ID
            FROM SOLICITUD_SERVICIOS_SUPERVISORES
            WHERE FOLIO_UNICO NOT IN (SELECT FOLIO_UNICO FROM VIATICOS_FINAL)
            GROUP BY FECHA, CORTE
            ORDER BY FECHA ASC, MIN(ID) ASC
        """
        df_alertas = pd.read_sql(query, conn)
        return df_alertas
    except Exception:
        return pd.DataFrame()
    finally:
        if 'conn' in locals(): conn.close()

# ==========================================
# 5. PANTALLA DE LOGIN
# ==========================================
if not st.session_state.finanzas_logged_in:
    st.write("<br><br><br>", unsafe_allow_html=True) 
    col_izq, col_centro, col_der = st.columns([1, 1.5, 1])

    with col_centro:
        st.markdown("<h1 style='text-align: center; color: #38bdf8 !important;'>🔐 OMER FINANZAS VIATICOS 💵 </h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; font-size: 18px;'>Acceso Restringido a Tesorería</p>", unsafe_allow_html=True)
        st.divider()

        # 💡 CAMBIO: Usuario precargado y bloqueado
        usuario_input = st.text_input("👤 Usuario:", value="FINANZAS", disabled=True)
        pass_input = st.text_input("🔑 Contraseña:", type="password", placeholder="••••••••")

        st.write("<br>", unsafe_allow_html=True)
        if st.button("🚀 INGRESAR AL SISTEMA", type="primary", use_container_width=True):
            if pass_input == pass_finanzas:
                st.session_state.finanzas_logged_in = True
                st.rerun()
            else:
                st.error("❌ Contraseña incorrecta. Acceso denegado.")

# ==========================================
# 6. PANTALLA PRINCIPAL
# ==========================================
else:
    col_titulo, col_logout = st.columns([4, 1])
    with col_titulo:
        st.title("💰 Módulo de Auditoría y Pagos (FINANZAS)")
    with col_logout:
        st.write("<br>", unsafe_allow_html=True)
        if st.button("🚪 Cerrar Sesión", use_container_width=True):
            st.session_state.finanzas_logged_in = False
            if 'excel_generado' in st.session_state: del st.session_state.excel_generado
            if 'df_finanzas' in st.session_state: del st.session_state.df_finanzas
            st.rerun()

    st.divider()

    # 💡 LÓGICA V15: Evalúa fin de semana y también días festivos para Finanzas
    hoy = ahora_mexico()
    hoy_es_fin_de_semana = hoy.weekday() >= 5 or es_dia_festivo_mexico(hoy)

    nombres_tabs = []
    if hoy_es_fin_de_semana:
        nombres_tabs.append("🌴 Fin de Semana / Día Inhábil")
    else:
        nombres_tabs.append("✅ Auditoría Diaria (Normal)")

    nombres_tabs.extend(["📅 Reporte Histórico", "🔍 Búsqueda de ODT", "📊 Reporte-conciliación", "📱 Aprobación Recargas"])

    tabs = st.tabs(nombres_tabs)
    tab_auditoria = tabs[0]
    tab_historico = tabs[1]
    tab_busqueda = tabs[2]
    tab_conciliacion = tabs[3]
    tab_recargas_fin = tabs[4]

    # ==============================================================
    # 💡 MOTOR CENTRAL DE AUDITORÍA (VIÁTICOS) - ACTUALIZADO
    # ==============================================================
    def render_auditoria(es_modo_fds):
        prefijo = "fds_" if es_modo_fds else "norm_"

        df_alertas = obtener_alertas_pendientes()
        col_alerta, col_refresh = st.columns([5, 1])

        with col_alerta:
            if not df_alertas.empty:
                mensajes = []
                for _, r in df_alertas.iterrows():
                    fecha_formateada = pd.to_datetime(r['FECHA']).strftime('%d/%m/%Y')
                    mensajes.append(f"**{r['PENDIENTES']}** en el Corte {r['CORTE']} ({fecha_formateada})")

                st.warning("🚨 **ATENCIÓN - Tienes solicitudes pendientes por auditar:** " + " | ".join(mensajes))
            else:
                st.success("✨ ¡Excelente! Estás al día. No hay solicitudes pendientes por auditar en ningún corte.")

        with col_refresh:
            if st.button("🔄 Actualizar Tablero", use_container_width=True, key=f"{prefijo}btn_actualizar_tablero"):
                st.rerun()

        st.write("<br>", unsafe_allow_html=True)

        st.markdown("""
        <div style='display: flex; flex-wrap: wrap; gap: 20px; margin-bottom: 15px; padding: 10px; background-color: rgba(0,0,0,0.3); border-radius: 8px;'>
            <div style='display: flex; align-items: center;'>
                <div style='background-color: #89F336; width: 18px; height: 18px; border-radius: 4px; margin-right: 8px; border: 1px solid white;'></div>
                <span style='font-size: 15px !important; font-weight: bold !important; color: white !important;'>Verde: 1ra vez o Aprobado por Gerente/Director</span>
            </div>
            <div style='display: flex; align-items: center;'>
                <div style='background-color: #FFFF00; width: 18px; height: 18px; border-radius: 4px; margin-right: 8px; border: 1px solid white;'></div>
                <span style='font-size: 15px !important; font-weight: bold !important; color: white !important;'>Amarillo: Solicitud Repetida</span>
            </div>
            <div style='display: flex; align-items: center;'>
                <div style='background-color: #FF0000; width: 18px; height: 18px; border-radius: 4px; margin-right: 8px; border: 1px solid white;'></div>
                <span style='font-size: 15px !important; font-weight: bold !important; color: white !important;'>Rojo: Rechazado por Gerente/Director</span>
            </div>
            <div style='display: flex; align-items: center;'>
                <div style='background-color: #FFA500; width: 18px; height: 18px; border-radius: 4px; margin-right: 8px; border: 1px solid white;'></div>
                <span style='font-size: 15px !important; font-weight: bold !important; color: white !important;'>Naranja: Repetido y Rechazado</span>
            </div>
            <div style='display: flex; align-items: center;'>
                <div style='background-color: #FFB6C1; width: 18px; height: 18px; border-radius: 4px; margin-right: 8px; border: 1px solid white;'></div>
                <span style='font-size: 15px !important; font-weight: bold !important; color: white !important;'>Rosa: Supervisor o Técnico Ajeno</span>
            </div>
            <div style='display: flex; align-items: center;'>
                <div style='background-color: #ADD8E6; width: 18px; height: 18px; border-radius: 4px; margin-right: 8px; border: 1px solid white;'></div>
                <span style='font-size: 15px !important; font-weight: bold !important; color: white !important;'>Azul Claro: Sup/Téc. Ajeno (Aprobado por Gerente)</span>
            </div>
            <div style='display: flex; align-items: center;'>
                <div style='background-color: #D8BFD8; width: 18px; height: 18px; border-radius: 4px; margin-right: 8px; border: 1px solid white;'></div>
                <span style='font-size: 15px !important; font-weight: bold !important; color: white !important;'>Lavanda: Servicio Atendido o Cancelado</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if f'{prefijo}excel_generado' in st.session_state:
            st.success("✅ ¡Auditoría procesada correctamente!")
            st.download_button(
                label="📥 DESCARGAR REPORTE DE CORTE (EXCEL)",
                data=st.session_state[f'{prefijo}excel_generado']['data'],
                file_name=st.session_state[f'{prefijo}excel_generado']['filename'],
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True,
                key=f"{prefijo}btn_descarga"
            )
            if st.button("🔄 Evaluar otro corte", key=f"{prefijo}btn_reset"):
                del st.session_state[f'{prefijo}excel_generado']
                if f'{prefijo}df_finanzas' in st.session_state: del st.session_state[f'{prefijo}df_finanzas']
                st.rerun()

        else:
            with st.form(f"{prefijo}filtro_finanzas"):
                col1, col2, col3 = st.columns([1, 1, 1])
                fecha_filtro = col1.date_input("Fecha de Solicitud:", value=ahora_mexico().date(), key=f"{prefijo}fecha")

                limite_corte = 100 if es_modo_fds else 40
                if es_modo_fds:
                    st.info("🌴 MODO FIN DE SEMANA / INHÁBIL: Los cortes son consecutivos e ilimitados.")

                corte_filtro = col2.number_input("Número de Corte:", min_value=1, max_value=limite_corte, step=1, key=f"{prefijo}corte")
                st.write("<br>", unsafe_allow_html=True)
                btn_buscar = col3.form_submit_button("🔍 Buscar Solicitudes")

            if btn_buscar or f'{prefijo}df_finanzas' in st.session_state:
                if btn_buscar:
                    try:
                        conn = pyodbc.connect(conn_str)

                        # 💡 LÓGICA V16: SI ES CORTE 1, UNIFICA AYER Y HOY AUTOMÁTICAMENTE
                        if corte_filtro == 1:
                            ayer_filtro = (fecha_filtro - timedelta(days=1)).strftime('%Y-%m-%d')
                            hoy_filtro = fecha_filtro.strftime('%Y-%m-%d')
                            where_clause = "((S.FECHA = ? AND S.CORTE = 1) OR (S.FECHA = ? AND S.CORTE = 1))"
                            params_query = (hoy_filtro, ayer_filtro)
                        else:
                            where_clause = "S.FECHA = ? AND S.CORTE = ?"
                            params_query = (fecha_filtro.strftime('%Y-%m-%d'), corte_filtro)

                        # 💡 NOTA: Se eliminó C.BANCO_SECUNDARIO y C.CLABE_SECUNDARIA
                        # 💡 NOTA: Se hizo JOIN con CATALOGO_PERSONAL_OPERATIVO
                        query = f"""
                            SELECT 
                                S.*, 
                                FS.SUPERVISOR_SERVICIOS_OMER AS FS_SUPERVISOR,
                                FS.GERENTE_REGIONAL_OMER AS FS_GERENTE,
                                C.BANCO_PRINCIPAL, C.CLABE_PRINCIPAL,
                                C.CUENTA_MENDEL,
                                O.PLAZA AS PLAZA_BASE_TECNICO
                            FROM SOLICITUD_SERVICIOS_SUPERVISORES S
                            LEFT JOIN FIELD_SERVICE FS ON LTRIM(RTRIM(UPPER(S.PLAZA_DEL_SERVICIO))) = LTRIM(RTRIM(UPPER(FS.PLAZA)))
                            LEFT JOIN CATALOGO_CUENTAS_CLABE C ON S.TECNICO = C.NOMBRE_TRABAJADOR
                            LEFT JOIN CATALOGO_PERSONAL_OPERATIVO O ON S.TECNICO = O.NOMBRE_TRABAJADOR
                            WHERE {where_clause} 
                            AND S.FOLIO_UNICO NOT IN (SELECT FOLIO_UNICO FROM VIATICOS_FINAL)
                            ORDER BY S.FECHA ASC, S.ID ASC
                        """
                        df_sql = pd.read_sql(query, conn, params=params_query)

                        if df_sql.empty:
                            st.session_state[f'{prefijo}df_finanzas'] = pd.DataFrame()
                            st.success("✅ No hay solicitudes pendientes para este corte en la fecha indicada.")
                        else:
                            df_sql['ESTATUS_DEL_VIATICO'] = 'PENDIENTE'
                            df_sql['COMENTARIO_FINANZAS'] = ''
                            df_sql['PLATAFORMA'] = ''
                            df_sql['DESCUENTO'] = 0.0

                            df_sql['VALIDACION_SUPERVISOR'] = df_sql.apply(validar_ajenos, axis=1)

                            for idx, row in df_sql.iterrows():
                                autoriza_str = str(row['AUTORIZA']).upper().strip()
                                if autoriza_str.startswith('RECHAZADO'):
                                    df_sql.at[idx, 'ESTATUS_DEL_VIATICO'] = 'NO APROBADO'

                                    nombre_lider = autoriza_str.replace("RECHAZADO", "").replace("(", "").replace(")", "").strip()
                                    if nombre_lider:
                                        df_sql.at[idx, 'COMENTARIO_FINANZAS'] = f'RECHAZADO POR {nombre_lider}'
                                    else:
                                        df_sql.at[idx, 'COMENTARIO_FINANZAS'] = 'RECHAZADO POR GERENTE O DIRECTOR'

                            cols_editor = ['ESTATUS_DEL_VIATICO', 'VALIDACION_SUPERVISOR', 'COMENTARIO_FINANZAS', 'PLATAFORMA', 'DESCUENTO']
                            cols_resto = [c for c in df_sql.columns if c not in cols_editor]
                            st.session_state[f'{prefijo}df_finanzas'] = df_sql[cols_editor + cols_resto]

                    except Exception as e:
                        st.error(f"Error de base de datos: {e}")
                    finally:
                        if 'conn' in locals(): conn.close()

                if f'{prefijo}df_finanzas' in st.session_state and not st.session_state[f'{prefijo}df_finanzas'].empty:
                    df = st.session_state[f'{prefijo}df_finanzas']

                    cols_bancarias = ['BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL']
                    cols_disponibles = [c for c in df.columns if c not in cols_bancarias]

                    # Selector de columnas con checkboxes (todos marcados por defecto)
                    cols_base = ['ESTATUS_DEL_VIATICO', 'VALIDACION_SUPERVISOR', 'COMENTARIO_FINANZAS', 'PLATAFORMA', 'DESCUENTO']
                    cols_opcionales = [c for c in cols_disponibles if c not in cols_base]

                    with st.expander("🎛️ Mostrar/Ocultar Columnas (todas visibles por defecto)", expanded=False):
                        st.write("Desmarca las columnas que NO quieres ver:")
                        num_cols = min(len(cols_opcionales), 6)
                        cols_check = st.columns(num_cols)
                        cols_visibles = cols_base.copy()

                        for idx, col_name in enumerate(cols_opcionales):
                            with cols_check[idx % num_cols]:
                                # Por defecto todas marcadas
                                if st.checkbox(col_name, value=True, key=f"{prefijo}chk_{col_name}"):
                                    cols_visibles.append(col_name)

                    st.subheader(f"📋 Evaluación - Corte {corte_filtro}")

                    columnas_bloqueadas = [c for c in cols_visibles if c not in ['ESTATUS_DEL_VIATICO', 'COMENTARIO_FINANZAS', 'PLATAFORMA', 'DESCUENTO']]

                    df_estilizado = df[cols_visibles].style.apply(colorear_filas, axis=1)

                    configuracion_columnas = {
                        "ESTATUS_DEL_VIATICO": st.column_config.SelectboxColumn("Revisión", options=["PENDIENTE", "APROBADO", "NO APROBADO"], required=True),
                        "VALIDACION_SUPERVISOR": st.column_config.TextColumn("Alerta Sup/Téc Ajeno"),
                        "PLATAFORMA": st.column_config.SelectboxColumn("Plataforma", options=["", "STP", "MEXPAGO", "MENDEL","STP/MENDEL","MEXPAGO/MENDEL"]),
                        "DESCUENTO": st.column_config.NumberColumn("Descuento $", min_value=0.0, step=10.0, format="$%.2f"),
                    }

                    campos_monetarios = ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL', 'TOTAL', 'DESCUENTO']
                    for campo in campos_monetarios:
                        if campo in cols_visibles:
                            configuracion_columnas[campo] = st.column_config.NumberColumn(campo, format="$%.2f")

                    df_editado = st.data_editor(
                        df_estilizado, 
                        column_config=configuracion_columnas,
                        disabled=columnas_bloqueadas,
                        use_container_width=True,
                        hide_index=True,
                        key=f"{prefijo}editor_finanzas"
                    )

                    if st.button("💾 FINALIZAR AUDITORÍA Y GENERAR REPORTE", type="primary", use_container_width=True, key=f"{prefijo}btn_finalizar"):
                        df_pendientes = df_editado[df_editado['ESTATUS_DEL_VIATICO'] == 'PENDIENTE']
                        df_a_procesar = df_editado[df_editado['ESTATUS_DEL_VIATICO'].isin(['APROBADO', 'NO APROBADO'])]

                        if df_a_procesar.empty:
                            st.error("🛑 Debes evaluar al menos un registro (APROBAR o RECHAZAR) para generar el reporte.")
                            return

                        if not df_pendientes.empty:
                            st.warning(f"⚠️ Hay {len(df_pendientes)} registro(s) aún en PENDIENTE. Se mantendrán en la base de datos para la siguiente auditoría.")

                        try:
                            conn = pyodbc.connect(conn_str)
                            cursor = conn.cursor()

                            df_completo = df.copy()
                            df_completo.update(df_a_procesar)

                            # Excluir 'ID' y campos virtuales para no romper SQL Server
                            # DESCUENTO SÍ se incluye en el INSERT
                            cols_final_sql = [c for c in df_completo.columns if not (c.startswith('FS_') or c == 'PLAZA_BASE_TECNICO' or c in cols_bancarias or c == 'VALIDACION_SUPERVISOR' or c.upper() == 'ID')]

                            df_db = df_completo.loc[df_a_procesar.index, cols_final_sql].replace({pd.NA: None, float('nan'): None})

                            columnas_sql = ", ".join(df_db.columns)
                            placeholders = ", ".join(["?"] * len(df_db.columns))
                            insert_sql = f"INSERT INTO VIATICOS_FINAL ({columnas_sql}) VALUES ({placeholders})"

                            for _, row in df_db.iterrows():
                                cursor.execute(insert_sql, tuple(row))
                            conn.commit()

                            df_excel_detalle = df_completo.loc[df_a_procesar.index].drop(columns=cols_bancarias, errors='ignore')
                            df_aprobados = df_completo[df_completo['ESTATUS_DEL_VIATICO'] == 'APROBADO'].copy()

                            cols_abono = ['TECNICO', 'BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL', 'PLATAFORMA']
                            cols_montos = ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL', 'TOTAL', 'DESCUENTO']

                            if not df_aprobados.empty:
                                for c in cols_montos:
                                    if c in df_aprobados.columns:
                                        df_aprobados[c] = pd.to_numeric(df_aprobados[c], errors='coerce').fillna(0)

                                montos_existentes = [c for c in cols_montos if c in df_aprobados.columns]
                                resumen_abonos = df_aprobados.groupby(cols_abono, dropna=False)[montos_existentes].sum().reset_index()
                                resumen_abonos['TOTAL_NETO'] = resumen_abonos['TOTAL'] - resumen_abonos.get('DESCUENTO', 0)
                                resumen_abonos.rename(columns={'TECNICO': 'NOMBRE DEL TRABAJADOR', 'TOTAL': 'MONTO TOTAL BRUTO', 'DESCUENTO': 'TOTAL DESCUENTOS'}, inplace=True)
                                resumen_abonos = resumen_abonos.fillna('SIN REGISTRO')
                            else:
                                cols_vacias = ['NOMBRE DEL TRABAJADOR'] + cols_bancarias + ['PLATAFORMA'] + ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL', 'MONTO TOTAL BRUTO', 'TOTAL DESCUENTOS', 'TOTAL_NETO']
                                resumen_abonos = pd.DataFrame(columns=cols_vacias)

                            salida = io.BytesIO()
                            with pd.ExcelWriter(salida, engine='openpyxl') as writer:
                                df_excel_detalle.to_excel(writer, index=False, sheet_name='Detalle_Auditado')
                                resumen_abonos.to_excel(writer, index=False, sheet_name='Resumen_Abonos_Bancarios')

                            st.session_state[f'{prefijo}excel_generado'] = {
                                'data': salida.getvalue(),
                                'filename': f"Corte_{corte_filtro}_Auditado.xlsx"
                            }
                            st.rerun()

                        except Exception as e:
                            st.error(f"❌ Error al guardar en SQL: {e}")
                        finally:
                            if 'conn' in locals(): conn.close()

    # ==================================
    # DESPLIEGUE EN LA PESTAÑA PRINCIPAL
    # ==================================
    with tab_auditoria:
        render_auditoria(es_modo_fds=hoy_es_fin_de_semana)

    # --- PESTAÑA HISTÓRICO ---
    with tab_historico:
        st.subheader("📅 Descarga de Histórico (Desde Base de Datos)")
        st.write("Selecciona un rango de fechas para extraer todas las solicitudes procesadas por Finanzas.")

        col_i, col_f = st.columns(2)
        fecha_inicio_hist = col_i.date_input("Fecha Inicio:", value=ahora_mexico().date() - timedelta(days=7))
        fecha_fin_hist = col_f.date_input("Fecha Fin:", value=ahora_mexico().date())

        # 💡 LÓGICA V16: SI ES UN SOLO DÍA, PERMITE FILTRAR POR CORTES (ACTUALIZADO A CHECKBOXES)
        cortes_sel = []
        if fecha_inicio_hist == fecha_fin_hist:
            try:
                conn_tmp = pyodbc.connect(conn_str)
                cortes_disp = pd.read_sql("SELECT DISTINCT CORTE FROM VIATICOS_FINAL WHERE FECHA = ? ORDER BY CORTE", conn_tmp, params=(fecha_inicio_hist.strftime('%Y-%m-%d'),))

                if not cortes_disp.empty:
                    st.markdown("<p style='font-size: 1rem; font-weight: bold;'>☑️ Filtrar por Corte(s) <span style='font-weight: normal; font-size: 0.9rem;'>(Dejar todo desmarcado para descargar el día completo):</span></p>", unsafe_allow_html=True)

                    lista_cortes = cortes_disp['CORTE'].tolist()
                    num_cols = min(len(lista_cortes), 6) 

                    if num_cols > 0:
                        cols_cortes = st.columns(num_cols)
                        for idx, corte in enumerate(lista_cortes):
                            with cols_cortes[idx % num_cols]:
                                if st.checkbox(f"Corte {corte}", key=f"chk_hist_corte_{corte}"):
                                    cortes_sel.append(corte)
            except Exception: 
                pass
            finally:
                if 'conn_tmp' in locals(): conn_tmp.close()

        st.write("<br>", unsafe_allow_html=True)
        btn_historico = st.button("📊 Generar Histórico", type="primary", use_container_width=True)

        if btn_historico:
            try:
                conn = pyodbc.connect(conn_str)
                query_hist = """
                    SELECT 
                        V.*, 
                        C.BANCO_PRINCIPAL, C.CLABE_PRINCIPAL,
                        C.CUENTA_MENDEL
                    FROM VIATICOS_FINAL V
                    LEFT JOIN CATALOGO_CUENTAS_CLABE C ON V.TECNICO = C.NOMBRE_TRABAJADOR
                """
                params_hist = []

                # 💡 INYECCIÓN DINÁMICA DE LA LÓGICA CORTE 1 PARA EL HISTÓRICO
                if cortes_sel:
                    placeholders = ",".join(["?"] * len(cortes_sel))
                    if 1 in cortes_sel:
                        ayer_h = (fecha_inicio_hist - timedelta(days=1)).strftime('%Y-%m-%d')
                        query_hist += f" WHERE ((V.FECHA = ? AND V.CORTE IN ({placeholders})) OR (V.FECHA = ? AND V.CORTE = 1))"
                        params_hist = [fecha_inicio_hist.strftime('%Y-%m-%d')] + cortes_sel + [ayer_h]
                    else:
                        query_hist += f" WHERE V.FECHA = ? AND V.CORTE IN ({placeholders})"
                        params_hist = [fecha_inicio_hist.strftime('%Y-%m-%d')] + cortes_sel
                else:
                    query_hist += " WHERE V.FECHA >= ? AND V.FECHA <= ?"
                    params_hist = [fecha_inicio_hist.strftime('%Y-%m-%d'), fecha_fin_hist.strftime('%Y-%m-%d')]

                query_hist += " ORDER BY V.FECHA ASC, V.CORTE ASC, V.ID ASC"

                df_hist = pd.read_sql(query_hist, conn, params=params_hist)

                if df_hist.empty:
                    st.warning("⚠️ No se encontraron registros finalizados con los filtros seleccionados.")
                else:
                    cols_bancarias = ['BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL']
                    df_excel_hist_detalle = df_hist.drop(columns=cols_bancarias, errors='ignore')

                    df_hist_aprobados = df_hist[df_hist['ESTATUS_DEL_VIATICO'] == 'APROBADO'].copy()

                    cols_abono = ['TECNICO', 'BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL', 'PLATAFORMA']
                    cols_montos = ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL', 'TOTAL']

                    if not df_hist_aprobados.empty:
                        montos_existentes_h = [c for c in cols_montos if c in df_hist_aprobados.columns]
                        for c in montos_existentes_h:
                            df_hist_aprobados[c] = pd.to_numeric(df_hist_aprobados[c], errors='coerce').fillna(0)

                        resumen_hist = df_hist_aprobados.groupby(cols_abono, dropna=False)[montos_existentes_h].sum().reset_index()
                        resumen_hist.rename(columns={'TECNICO': 'NOMBRE DEL TRABAJADOR', 'TOTAL': 'MONTO TOTAL A ABONAR'}, inplace=True)
                        resumen_hist = resumen_hist.fillna('SIN REGISTRO')
                    else:
                        cols_vacias = ['NOMBRE DEL TRABAJADOR'] + cols_bancarias + ['PLATAFORMA'] + cols_montos[:-1] + ['MONTO TOTAL A ABONAR']
                        resumen_hist = pd.DataFrame(columns=cols_vacias)

                    salida_h = io.BytesIO()
                    with pd.ExcelWriter(salida_h, engine='openpyxl') as writer:
                        df_excel_hist_detalle.to_excel(writer, index=False, sheet_name='Detalle_Historico')
                        resumen_hist.to_excel(writer, index=False, sheet_name='Resumen_Abonos_Historico')

                    st.session_state.excel_historico = {
                        'data': salida_h.getvalue(),
                        'filename': f"Historico_Viaticos_{fecha_inicio_hist.strftime('%Y%m%d')}_al_{fecha_fin_hist.strftime('%Y%m%d')}.xlsx"
                    }

            except Exception as e:
                st.error(f"❌ Error al consultar histórico: {e}")
            finally:
                if 'conn' in locals(): conn.close()

        if 'excel_historico' in st.session_state:
            st.success("✅ Histórico generado con éxito.")
            st.download_button(
                label="📥 DESCARGAR HISTÓRICO (EXCEL)",
                data=st.session_state.excel_historico['data'],
                file_name=st.session_state.excel_historico['filename'],
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True
            )

    # --- PESTAÑA BÚSQUEDA ---
    with tab_busqueda:
        st.subheader("🔍 Rastreo de Folio en Histórico")
        st.write("Escribe el Folio Único (ODT) para ver todas las veces que ha sido viaticado por Finanzas.")

        with st.form("form_busqueda_odt"):
            col_b1, col_b2 = st.columns([3, 1])
            folio_a_buscar = col_b1.text_input("Folio Único a buscar (ej. 104452 o 1022808-393723):")
            btn_buscar_odt = col_b2.form_submit_button("🔍 Buscar ODT")

        if btn_buscar_odt and folio_a_buscar:
            folio_limpio = folio_a_buscar.strip()
            base_folio = re.sub(r'-\d{1,2}$', '', folio_limpio)

            try:
                conn = pyodbc.connect(conn_str)
                query_odt = """
                    SELECT 
                        FOLIO_UNICO, 
                        FECHA,
                        ESTATUS_DEL_VIATICO,
                        TECNICO, 
                        SUPERVISOR,
                        CATEGORIA,
                        TRANSPORTE,
                        COMERCIO,
                        PLAZA_DEL_SERVICIO,
                        TOTAL,
                        COMENTARIOS,
                        COMENTARIO_FINANZAS
                    FROM VIATICOS_FINAL
                    WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?
                    ORDER BY FECHA DESC, ID ASC
                """
                df_busqueda = pd.read_sql(query_odt, conn, params=(base_folio, f"{base_folio}-%%"))

                if df_busqueda.empty:
                    st.warning(f"⚠️ El folio '{base_folio}' no ha sido procesado por Finanzas o no existe en el histórico final.")
                else:
                    st.success(f"✅ Se encontraron {len(df_busqueda)} registro(s) para la ODT base '{base_folio}'.")

                    config_busqueda = {
                        "FECHA": st.column_config.DateColumn("FECHA PAGO", format="DD/MM/YYYY")
                    }
                    campos_monetarios_busqueda = ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL', 'TOTAL']
                    for campo in campos_monetarios_busqueda:
                        if campo in df_busqueda.columns:
                            config_busqueda[campo] = st.column_config.NumberColumn(campo, format="$%.2f")

                    st.dataframe(
                        df_busqueda, 
                        use_container_width=True, 
                        hide_index=True,
                        column_config=config_busqueda
                    )

            except Exception as e:
                st.error(f"❌ Error al consultar la ODT: {e}")
            finally:
                if 'conn' in locals(): conn.close()

    # ==============================================================
    # 💡 NUEVA PESTAÑA: REPORTE DE CONCILIACIÓN
    # ==============================================================
    with tab_conciliacion:
        st.subheader("📊 Reporte de Conciliación por Período")
        st.write("Descarga los registros aprobados en un rango de fechas. Ordenado por ID y mostrando la fecha que le pertenece a cada registro.")

        with st.form("form_conciliacion"):
            col_c1, col_c2, col_c3 = st.columns([1, 1, 1])
            fecha_inicio_conc = col_c1.date_input("Fecha Inicio:", value=ahora_mexico().date())
            fecha_fin_conc = col_c2.date_input("Fecha Fin:", value=ahora_mexico().date())
            st.write("<br>", unsafe_allow_html=True)
            btn_conciliacion = col_c3.form_submit_button("📊 Generar Conciliación")

        if btn_conciliacion:
            try:
                conn = pyodbc.connect(conn_str)

                query_conc = """
                    SELECT 
                        V.*, 
                        C.BANCO_PRINCIPAL, C.CLABE_PRINCIPAL,
                        C.CUENTA_MENDEL
                    FROM VIATICOS_FINAL V
                    LEFT JOIN CATALOGO_CUENTAS_CLABE C ON V.TECNICO = C.NOMBRE_TRABAJADOR
                    WHERE V.FECHA >= ? AND V.FECHA <= ?
                    ORDER BY V.ID ASC
                """
                df_conc = pd.read_sql(query_conc, conn, params=(fecha_inicio_conc.strftime('%Y-%m-%d'), fecha_fin_conc.strftime('%Y-%m-%d')))

                if df_conc.empty:
                    st.warning("⚠️ No se encontraron registros finalizados para el período seleccionado.")
                else:
                    cols_bancarias = ['BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL']
                    df_excel_conc_detalle = df_conc.drop(columns=cols_bancarias, errors='ignore')

                    df_conc_aprobados = df_conc[df_conc['ESTATUS_DEL_VIATICO'] == 'APROBADO'].copy()

                    cols_abono_conc = ['FECHA', 'CORTE', 'TECNICO', 'BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL', 'PLATAFORMA']
                    cols_montos = ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL', 'TOTAL']

                    if not df_conc_aprobados.empty:
                        montos_existentes_c = [c for c in cols_montos if c in df_conc_aprobados.columns]
                        for c in montos_existentes_c:
                            df_conc_aprobados[c] = pd.to_numeric(df_conc_aprobados[c], errors='coerce').fillna(0)

                        resumen_conc = df_conc_aprobados.groupby(cols_abono_conc, dropna=False)[montos_existentes_c].sum().reset_index()
                        resumen_conc.rename(columns={'TECNICO': 'NOMBRE DEL TRABAJADOR', 'TOTAL': 'MONTO TOTAL A ABONAR'}, inplace=True)
                        resumen_conc = resumen_conc.fillna('SIN REGISTRO')
                    else:
                        cols_vacias = ['FECHA', 'CORTE', 'NOMBRE DEL TRABAJADOR'] + cols_bancarias + ['PLATAFORMA'] + cols_montos[:-1] + ['MONTO TOTAL A ABONAR']
                        resumen_conc = pd.DataFrame(columns=cols_vacias)

                    salida_c = io.BytesIO()
                    with pd.ExcelWriter(salida_c, engine='openpyxl') as writer:
                        df_excel_conc_detalle.to_excel(writer, index=False, sheet_name='Detalle_Diario')
                        resumen_conc.to_excel(writer, index=False, sheet_name='Conciliacion_Por_Corte')

                    st.session_state.excel_conciliacion = {
                        'data': salida_c.getvalue(),
                        'filename': f"Conciliacion_Periodo_{fecha_inicio_conc.strftime('%Y%m%d')}_al_{fecha_fin_conc.strftime('%Y%m%d')}.xlsx"
                    }

            except Exception as e:
                st.error(f"❌ Error al consultar conciliación: {e}")
            finally:
                if 'conn' in locals(): conn.close()

        if 'excel_conciliacion' in st.session_state:
            st.success("✅ Conciliación generada con éxito.")
            st.download_button(
                label="📥 DESCARGAR CONCILIACIÓN (EXCEL)",
                data=st.session_state.excel_conciliacion['data'],
                file_name=st.session_state.excel_conciliacion['filename'],
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True
            )

    # ==============================================================
    # 💡 MÓDULO: APROBACIÓN DE RECARGAS TELEFÓNICAS (ALERTA GLOBAL)
    # ==============================================================
    with tab_recargas_fin:
        st.subheader("📱 Aprobación de Recargas Telefónicas")

        # --- DESPLIEGUE DEL BOTÓN DE DESCARGA POST-AUDITORÍA ---
        if 'excel_recargas_auditadas' in st.session_state:
            st.success("✅ ¡Auditoría procesada correctamente!")
            st.download_button(
                label="📥 DESCARGAR REPORTE DE AUDITORÍA (EXCEL)",
                data=st.session_state['excel_recargas_auditadas']['data'],
                file_name=st.session_state['excel_recargas_auditadas']['filename'],
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary",
                use_container_width=True
            )
            if st.button("🔄 Cerrar y continuar", key="btn_close_excel_rec"):
                del st.session_state['excel_recargas_auditadas']
                st.rerun()

        if 'msg_exito_fin_rec' in st.session_state:
            st.success(st.session_state['msg_exito_fin_rec'])
            del st.session_state['msg_exito_fin_rec']

        # 1. MANTENIMIENTO AUTOMÁTICO Y ALERTA GLOBAL (sin filtro de fecha)
        try:
            conn = pyodbc.connect(conn_str)
            cursor = conn.cursor()

            # Actualizar días restantes y estatus de vigencia
            cursor.execute("""
                UPDATE RECARGAS 
                SET DIAS = CASE 
                    WHEN DATEDIFF(day, GETDATE(), VIGENCIA) <= 0 THEN 0 
                    ELSE DATEDIFF(day, GETDATE(), VIGENCIA) 
                END,
                ESTATUS_VIGENCIA = CASE 
                    WHEN DATEDIFF(day, GETDATE(), VIGENCIA) <= 0 THEN 'FINALIZADO' 
                    ELSE ESTATUS_VIGENCIA 
                END
                WHERE ESTATUS_VIGENCIA = 'ACTIVO'
            """)
            conn.commit()

            # 💡 ALERTA GLOBAL: Contar TODOS los pendientes agrupados por fecha
            cursor.execute("""
                SELECT FECHA, COUNT(*) as CANTIDAD 
                FROM RECARGAS 
                WHERE ESTATUS_RECARGA = 'PENDIENTE' 
                GROUP BY FECHA 
                ORDER BY FECHA ASC
            """)
            pendientes_por_fecha = cursor.fetchall()

            if pendientes_por_fecha:
                total_pendientes = sum(row[1] for row in pendientes_por_fecha)

                # Construir mensaje detallado
                mensajes_fecha = []
                for fecha_row, cantidad in pendientes_por_fecha:
                    fecha_str = pd.to_datetime(fecha_row).strftime('%d/%m/%Y')
                    mensajes_fecha.append(f"**{cantidad}** del día **{fecha_str}**")

                st.warning(f"""
                🚨 **ATENCIÓN - TIENES SOLICITUDES PENDIENTES POR AUDITAR**

                **Total acumulado: {total_pendientes} solicitud(es)**

                Desglose por fecha:
                {" | ".join(mensajes_fecha)}

                ⚠️ Revisa la bandeja de entrada y selecciona la fecha correspondiente para auditar.
                """)
            else:
                st.success("✨ ¡Excelente! No tienes solicitudes de recarga pendientes por auditar.")

        except Exception as e:
            st.error(f"Error en mantenimiento de recargas: {e}")
        finally:
            if 'conn' in locals() and conn:
                conn.close()

        st.divider()

        # Selector de fecha SOLO para la bandeja de entrada
        col_fecha_select, col_refresh = st.columns([2, 1])
        with col_fecha_select:
            fecha_filtro_recargas = st.date_input(
                "📅 Filtrar Bandeja de Entrada por fecha:", 
                value=ahora_mexico().date(),
                key="fecha_filtro_recargas"
            )
        with col_refresh:
            st.write("<br>", unsafe_allow_html=True)
            if st.button("🔄 Actualizar Bandeja", use_container_width=True):
                st.rerun()

        st.divider()

        # SUB-PESTAÑAS INTERNAS
        sub_tab_bandeja, sub_tab_historico_rec = st.tabs(["📥 Bandeja de Entrada", "📜 Histórico"])

        # --- SUB-PESTAÑA: BANDEJA DE ENTRADA ---
        with sub_tab_bandeja:
            st.subheader(f"Bandeja de Entrada - Recargas del {fecha_filtro_recargas.strftime('%d/%m/%Y')}")

            # Variable para guardar los datos fuera del try
            df_bandeja = pd.DataFrame()
            data_loaded = False

            try:
                conn_bandeja = pyodbc.connect(conn_str)
                query_bandeja = """
                    SELECT R.ID_RECARGA, R.FECHA, R.SOLICITANTE, R.NUMERO_TELEFONICO, R.REGION, R.PLAZA, 
                           R.TECNICO, R.COMPAÑIA, R.CUENTA_CON_PLAN, R.COMENTARIO, R.NUMERO_DE_VECES_SOLICITADA,
                           R.DIAS, R.VIGENCIA,
                           ISNULL((SELECT TOP 1 DIAS FROM RECARGAS A WHERE A.NUMERO_TELEFONICO = R.NUMERO_TELEFONICO AND A.ESTATUS_VIGENCIA = 'ACTIVO' ORDER BY A.ID_RECARGA DESC), 0) AS VIGENCIA_REAL
                    FROM RECARGAS R
                    WHERE R.ESTATUS_RECARGA = 'PENDIENTE'
                    AND R.FECHA = ?
                    ORDER BY R.ID_RECARGA ASC
                """
                df_bandeja = pd.read_sql(query_bandeja, conn_bandeja, 
                                        params=(fecha_filtro_recargas.strftime('%Y-%m-%d'),))
                data_loaded = True

                if df_bandeja.empty:
                    st.info(f"No hay recargas pendientes para el día {fecha_filtro_recargas.strftime('%d/%m/%Y')}. Selecciona otra fecha si tienes pendientes en días anteriores.")
                else:
                    # Agregar columnas de acción, monto, plataforma y comentario
                    df_bandeja.insert(0, 'ACCION', 'PENDIENTE')
                    df_bandeja['MONTO_AUTORIZADO'] = 0.0
                    df_bandeja['PLATAFORMA'] = ''
                    df_bandeja['COMENTARIO_FINANZAS'] = ''

                    # Agregar columna de alerta
                    df_bandeja['ALERTA'] = df_bandeja['NUMERO_DE_VECES_SOLICITADA'].apply(
                        lambda x: f"⚠️ SOLICITADA {x} VECES ESTE MES" if x > 1 else ""
                    )

            except Exception as e:
                st.error(f"Error cargando bandeja: {e}")
            finally:
                if 'conn_bandeja' in locals() and conn_bandeja:
                    conn_bandeja.close()

            # Solo mostrar el formulario si hay datos
            if data_loaded and not df_bandeja.empty:
                with st.form("form_procesar_recargas"):
                    st.write("Selecciona la acción, plataforma, monto autorizado y comentario para cada recarga:")

                    # Configuración de columnas
                    config_col = {
                        "ID_RECARGA": st.column_config.NumberColumn("ID", disabled=True),
                        "ACCION": st.column_config.SelectboxColumn(
                            "Acción", 
                            options=["PENDIENTE", "APROBAR", "RECHAZAR"], 
                            required=True
                        ),
                        "MONTO_AUTORIZADO": st.column_config.NumberColumn(
                            "Monto Autorizado $", 
                            min_value=0.0, 
                            step=10.0,
                            format="$%.2f"
                        ),
                        "PLATAFORMA": st.column_config.SelectboxColumn(
                            "Plataforma",
                            options=["", "O PAGOS", "ZION", "STP", "MEXPAGO"]
                        ),
                        "COMENTARIO_FINANZAS": st.column_config.TextColumn("Comentario Finanzas"),
                        "NUMERO_TELEFONICO": st.column_config.TextColumn("Número"),
                        "FECHA": st.column_config.DateColumn("Fecha Solicitud", format="DD/MM/YYYY"),
                        "VIGENCIA": st.column_config.DateColumn("Vigencia", format="DD/MM/YYYY"),
                        "DIAS": st.column_config.NumberColumn("Días Solicitud"),
                        "VIGENCIA_REAL": st.column_config.NumberColumn("Días Reales (Activa)"),
                        "ALERTA": st.column_config.TextColumn("⚠️ Alerta")
                    }

                    # Función para colorear filas con múltiples solicitudes
                    def color_recargas_repetidas(row):
                        if row['NUMERO_DE_VECES_SOLICITADA'] > 1:
                            return ['background-color: #FFFF00; color: black;'] * len(row)
                        return [''] * len(row)

                    df_editor = df_bandeja.style.apply(color_recargas_repetidas, axis=1)

                    df_editado = st.data_editor(
                        df_editor,
                        column_config=config_col,
                        disabled=['FECHA', 'SOLICITANTE', 'NUMERO_TELEFONICO', 'REGION', 'PLAZA', 
                                 'TECNICO', 'COMPAÑIA', 'CUENTA_CON_PLAN', 'COMENTARIO', 
                                 'NUMERO_DE_VECES_SOLICITADA', 'ALERTA', 'DIAS', 'VIGENCIA', 'VIGENCIA_REAL'],
                        use_container_width=True,
                        hide_index=True,
                        key="editor_recargas"
                    )

                    st.write("<br>", unsafe_allow_html=True)
                    btn_procesar_rec = st.form_submit_button(
                        "⚙️ PROCESAR RECARGAS SELECCIONADAS", 
                        type="primary", 
                        use_container_width=True
                    )

                if btn_procesar_rec:
                    # Filtrar solo las que tienen acción distinta a PENDIENTE
                    df_a_procesar = df_editado[df_editado['ACCION'].isin(['APROBAR', 'RECHAZAR'])].copy()

                    if df_a_procesar.empty:
                        st.warning("⚠️ No seleccionaste ninguna acción (APROBAR o RECHAZAR).")
                    else:
                        # VALIDACIÓN: Verificar que APROBADOS tengan monto > 0
                        errores_monto = []
                        for idx, row in df_a_procesar.iterrows():
                            if row['ACCION'] == 'APROBAR':
                                monto_val = float(row['MONTO_AUTORIZADO']) if pd.notna(row['MONTO_AUTORIZADO']) else 0.0
                                if monto_val <= 0:
                                    errores_monto.append(f"ID {int(row['ID_RECARGA'])}: El monto debe ser mayor a $0.00")

                        if errores_monto:
                            st.error("🛑 **Error de validación - No se procesó ningún registro:**")
                            for err in errores_monto:
                                st.error(err)
                            st.info("💡 Si deseas rechazar la solicitud, usa la opción 'RECHAZAR' en lugar de 'APROBAR' con monto $0.")
                        else:
                            # NUEVA conexión para procesamiento
                            conn_proc = None
                            try:
                                conn_proc = pyodbc.connect(conn_str)
                                cursor = conn_proc.cursor()

                                procesados = 0
                                for _, row in df_a_procesar.iterrows():
                                    id_rec = int(row['ID_RECARGA'])
                                    accion = str(row['ACCION'])
                                    estatus_vig = str(row.get('ESTATUS_VIGENCIA', 'INACTIVO'))
                                    monto = float(row['MONTO_AUTORIZADO']) if pd.notna(row['MONTO_AUTORIZADO']) else 0.0
                                    plataforma = str(row.get('PLATAFORMA', '')).strip()
                                    comentario_fin = str(row.get('COMENTARIO_FINANZAS', '')).strip()

                                    if accion == 'APROBAR':
                                        cursor.execute("""
                                            UPDATE RECARGAS 
                                            SET ESTATUS_RECARGA = 'APROBADO',
                                                MONTO_RECARGA = ?,
                                                PLATAFORMA = ?,
                                                COMENTARIO_FINANZAS = ?,
                                                VIGENCIA = CASE WHEN ESTATUS_VIGENCIA = 'TRASLAPADA' THEN NULL ELSE DATEADD(day, 30, GETDATE()) END,
                                                DIAS = CASE WHEN ESTATUS_VIGENCIA = 'TRASLAPADA' THEN 0 ELSE 30 END,
                                                ESTATUS_VIGENCIA = CASE WHEN ESTATUS_VIGENCIA = 'TRASLAPADA' THEN 'N/A' ELSE 'ACTIVO' END
                                            WHERE ID_RECARGA = ?
                                        """, (monto, plataforma, comentario_fin, id_rec))
                                    elif accion == 'RECHAZAR':
                                        cursor.execute("""
                                            UPDATE RECARGAS 
                                            SET ESTATUS_RECARGA = 'RECHAZADO',
                                                ESTATUS_VIGENCIA = 'INACTIVO',
                                                DIAS = 0,
                                                MONTO_RECARGA = 0,
                                                PLATAFORMA = ?,
                                                COMENTARIO_FINANZAS = ?
                                            WHERE ID_RECARGA = ?
                                        """, (plataforma, comentario_fin, id_rec))

                                    procesados += 1

                                ids_procesados = df_a_procesar['ID_RECARGA'].astype(int).tolist()
                                placeholders = ",".join(["?"] * len(ids_procesados))

                                query_audit = f"""
                                    SELECT R.FECHA, R.PERIODO, R.SOLICITANTE, R.NUMERO_TELEFONICO, R.REGION, R.PLAZA, 
                                           R.TECNICO, R.MONTO_RECARGA, R.COMPAÑIA, R.CUENTA_CON_PLAN, R.DIAS, R.VIGENCIA,
                                           R.ESTATUS_VIGENCIA, R.ESTATUS_RECARGA, R.COMENTARIO, R.NUMERO_DE_VECES_SOLICITADA,
                                           R.PLATAFORMA, R.COMENTARIO_FINANZAS,
                                           C.BANCO_PRINCIPAL, C.CLABE_PRINCIPAL, C.CUENTA_MENDEL
                                    FROM RECARGAS R
                                    LEFT JOIN CATALOGO_CUENTAS_CLABE C ON R.TECNICO = C.NOMBRE_TRABAJADOR
                                    WHERE R.ID_RECARGA IN ({placeholders})
                                """
                                df_audit_export = pd.read_sql(query_audit, conn_proc, params=ids_procesados)

                                cols_bancarias = ['BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL']

                                # Hoja 1: Detalle general
                                df_audit_detalle = df_audit_export.drop(columns=cols_bancarias, errors='ignore')

                                # Hoja 2: Aprobados (Sin agrupar, validando CUENTA_CON_PLAN)
                                df_audit_aprobados = df_audit_export[df_audit_export['ESTATUS_RECARGA'] == 'APROBADO'].copy()
                                cols_abono_rec = ['TECNICO', 'MONTO_RECARGA', 'PLATAFORMA', 'BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL']

                                if not df_audit_aprobados.empty:
                                    df_audit_aprobados['MONTO_RECARGA'] = pd.to_numeric(df_audit_aprobados['MONTO_RECARGA'], errors='coerce').fillna(0)

                                    # 💡 LÓGICA: Si no cuenta con plan, limpiamos los datos bancarios
                                    mask_sin_plan = df_audit_aprobados['CUENTA_CON_PLAN'].astype(str).str.strip().str.upper() != 'SI'
                                    df_audit_aprobados.loc[mask_sin_plan, cols_bancarias] = 'NO TIENE PLAN'

                                    resumen_abonos_rec = df_audit_aprobados[cols_abono_rec].copy()
                                    resumen_abonos_rec.rename(columns={'TECNICO': 'NOMBRE DEL TRABAJADOR', 'MONTO_RECARGA': 'MONTO TOTAL A ABONAR'}, inplace=True)
                                    resumen_abonos_rec = resumen_abonos_rec.fillna('SIN REGISTRO')
                                else:
                                    cols_vacias_rec = ['NOMBRE DEL TRABAJADOR', 'MONTO TOTAL A ABONAR', 'PLATAFORMA'] + cols_bancarias
                                    resumen_abonos_rec = pd.DataFrame(columns=cols_vacias_rec)

                                salida_audit = io.BytesIO()
                                with pd.ExcelWriter(salida_audit, engine='openpyxl') as writer:
                                    df_audit_detalle.to_excel(writer, index=False, sheet_name='Detalle_Auditado')
                                    resumen_abonos_rec.to_excel(writer, index=False, sheet_name='Aprobados_Bancos')

                                st.session_state['excel_recargas_auditadas'] = {
                                    'data': salida_audit.getvalue(),
                                    'filename': f"Auditoria_Recargas_{ahora_mexico().strftime('%Y%m%d_%H%M')}.xlsx"
                                }

                                conn_proc.commit()
                                st.session_state['msg_exito_fin_rec'] = f"✅ Se procesaron {procesados} recargas correctamente."
                                st.rerun()

                            except Exception as e:
                                st.error(f"❌ Error al procesar recargas: {e}")
                            finally:
                                if conn_proc:
                                    conn_proc.close()

        # --- SUB-PESTAÑA: HISTÓRICO ---
        with sub_tab_historico_rec:
            st.subheader("Histórico de Recargas Procesadas")

            with st.form("form_filtro_recargas_hist"):
                col_ir, col_fr, col_btnr = st.columns([1, 1, 1])
                fecha_inicio_r = col_ir.date_input("Fecha Inicio:", value=ahora_mexico().date() - timedelta(days=30), key="rec_hist_ini")
                fecha_fin_r = col_fr.date_input("Fecha Fin:", value=ahora_mexico().date(), key="rec_hist_fin")
                btn_consultar_r = col_btnr.form_submit_button("🔍 Consultar Histórico")

            if btn_consultar_r:
                conn_hist = None
                try:
                    conn_hist = pyodbc.connect(conn_str)

                    query_hist_r = """
                        SELECT R.FECHA, R.PERIODO, R.SOLICITANTE, R.NUMERO_TELEFONICO, R.REGION, R.PLAZA, 
                               R.TECNICO, R.MONTO_RECARGA, R.COMPAÑIA, R.CUENTA_CON_PLAN, R.DIAS, R.VIGENCIA,
                               R.ESTATUS_VIGENCIA, R.ESTATUS_RECARGA, R.COMENTARIO, R.NUMERO_DE_VECES_SOLICITADA,
                               R.PLATAFORMA, R.COMENTARIO_FINANZAS,
                               C.BANCO_PRINCIPAL, C.CLABE_PRINCIPAL, C.CUENTA_MENDEL
                        FROM RECARGAS R
                        LEFT JOIN CATALOGO_CUENTAS_CLABE C ON R.TECNICO = C.NOMBRE_TRABAJADOR
                        WHERE R.ESTATUS_RECARGA IN ('APROBADO', 'RECHAZADO')
                        AND R.FECHA >= ? AND R.FECHA <= ?
                        ORDER BY R.FECHA DESC, R.ID_RECARGA DESC
                    """
                    df_hist_r = pd.read_sql(query_hist_r, conn_hist, 
                                           params=(fecha_inicio_r.strftime('%Y-%m-%d'), 
                                                  fecha_fin_r.strftime('%Y-%m-%d')))

                    if df_hist_r.empty:
                        st.info("No se encontraron recargas procesadas en el rango de fechas seleccionado.")
                    else:
                        st.success(f"✅ Se encontraron {len(df_hist_r)} registro(s).")

                        cols_bancarias = ['BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL']

                        # Hoja 1: Detalle general
                        df_hist_detalle = df_hist_r.drop(columns=cols_bancarias, errors='ignore')

                        # Hoja 2: Aprobados (Sin agrupar, validando CUENTA_CON_PLAN)
                        df_hist_aprobados = df_hist_r[df_hist_r['ESTATUS_RECARGA'] == 'APROBADO'].copy()
                        cols_abono_rec = ['TECNICO', 'MONTO_RECARGA', 'PLATAFORMA', 'BANCO_PRINCIPAL', 'CLABE_PRINCIPAL', 'CUENTA_MENDEL']

                        if not df_hist_aprobados.empty:
                            df_hist_aprobados['MONTO_RECARGA'] = pd.to_numeric(df_hist_aprobados['MONTO_RECARGA'], errors='coerce').fillna(0)

                            # 💡 LÓGICA: Si no cuenta con plan, limpiamos los datos bancarios
                            mask_sin_plan = df_hist_aprobados['CUENTA_CON_PLAN'].astype(str).str.strip().str.upper() != 'SI'
                            df_hist_aprobados.loc[mask_sin_plan, cols_bancarias] = 'NO TIENE PLAN'

                            resumen_hist_rec = df_hist_aprobados[cols_abono_rec].copy()
                            resumen_hist_rec.rename(columns={'TECNICO': 'NOMBRE DEL TRABAJADOR', 'MONTO_RECARGA': 'MONTO TOTAL A ABONAR'}, inplace=True)
                            resumen_hist_rec = resumen_hist_rec.fillna('SIN REGISTRO')
                        else:
                            cols_vacias_rec = ['NOMBRE DEL TRABAJADOR', 'MONTO TOTAL A ABONAR', 'PLATAFORMA'] + cols_bancarias
                            resumen_hist_rec = pd.DataFrame(columns=cols_vacias_rec)

                        config_hist = {
                            "MONTO_RECARGA": st.column_config.NumberColumn("Monto $", format="$%.2f"),
                            "FECHA": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
                            "VIGENCIA": st.column_config.DateColumn("Vigencia", format="DD/MM/YYYY")
                        }

                        st.dataframe(df_hist_detalle, use_container_width=True, hide_index=True, column_config=config_hist)

                        salida_rec = io.BytesIO()
                        with pd.ExcelWriter(salida_rec, engine='openpyxl') as writer:
                            df_hist_detalle.to_excel(writer, index=False, sheet_name='Historico_General')
                            resumen_hist_rec.to_excel(writer, index=False, sheet_name='Aprobados_Bancos')

                        st.download_button(
                            label="📥 DESCARGAR HISTÓRICO RECARGAS (EXCEL)",
                            data=salida_rec.getvalue(),
                            file_name=f"Historico_Recargas_{fecha_inicio_r.strftime('%Y%m%d')}_al_{fecha_fin_r.strftime('%Y%m%d')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            type="primary",
                            use_container_width=True
                        )

                except Exception as e:
                    st.error(f"❌ Error al consultar histórico: {e}")
                finally:
                    if conn_hist:
                        conn_hist.close()