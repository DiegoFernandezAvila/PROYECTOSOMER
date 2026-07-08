
# ==========================================
# ARCHIVO: 5_Metricas.py (DASHBOARD EJECUTIVO COMPLETO Y CORREGIDO)
# PESTAÑA 1: VIATICOS | PESTAÑA 2: PAGO COMISIONES | PESTAÑA 3: PRODUCTIVIDADES
# ==========================================
import pyodbc
import pandas as pd
from datetime import datetime, timedelta, timezone
import streamlit as st
import base64
import os
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv
import calendar

# ==========================================
# 1. CONFIGURACIÓN Y CONEXIÓN (AZURE)
# ==========================================
st.set_page_config(page_title="Métricas - OMER", page_icon="📈", layout="wide")

TZ_MEX = timezone(timedelta(hours=-6))

def ahora_mexico():
    return datetime.now(TZ_MEX).replace(tzinfo=None)

# Variables de entorno para Azure SQL y contraseñas
load_dotenv("CONTRASEÑAS.env", override=True)

server = os.getenv("SQL_SERVER_1")
database = os.getenv("SQL_DATABASE_1")
username = os.getenv("SQL_USER_1")
password = os.getenv("SQL_PASSWORD_1")

driver = "{ODBC Driver 17 for SQL Server}"  
conn_str = f"DRIVER={driver};SERVER=tcp:{server},1433;DATABASE={database};UID={username};PWD={password};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"

ruta_logo = "assets/logo_omer_desarrollo_finanzas.jpg" 

def obtener_base64_imagen(ruta):
    try:
        with open(ruta, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except Exception:
        return ""

logo_b64 = obtener_base64_imagen(ruta_logo)

# --- BLOQUE DE ESTILO CORPORATIVO ---
estilo_html = f"""
<style>
[data-testid="stSidebar"] {{ background-color: #FFFFFF !important; }}
[data-testid="stSidebarNav"] span {{ color: #000000 !important; font-weight: bold; }}
[data-testid="stSidebarNav"] svg {{ fill: #000000 !important; }}
[data-testid="stSidebarNav"] a[aria-current="page"] {{ background-color: #E63946 !important; }}
[data-testid="stSidebarNav"] a[aria-current="page"] span {{ color: #FFFFFF !important; }}

header[data-testid="stHeader"] {{ display: none !important; visibility: hidden !important; }}
.stApp {{
    background-image: linear-gradient(rgba(10,15,30,0.85), rgba(10,15,30,0.85)), url("data:image/jpeg;base64,{logo_b64}");
    background-size: cover; background-position: center; background-attachment: fixed;
}}
.block-container {{ background: rgba(20,25,45,0.75) !important; padding: 2rem; padding-top: 1.5rem !important; border-radius: 12px; }}

h1, h2, h3, h4, h5, h6, p, label, li {{ color: white !important; text-shadow: none !important; }}

/* Forzar letras negras en los menús desplegables */
div[data-baseweb="popover"] *, div[data-baseweb="select"] * {{ color: black !important; }}
input, textarea, select {{ background-color: rgba(255,255,255,0.95) !important; color: black !important; border-radius: 8px !important; }}

/* Botones */
div[data-testid="stFormSubmitButton"] > button, div[data-testid="stButton"] > button {{
    background-color: #e11d48 !important; color: white !important; font-weight: bold !important; transition: 0.2s ease; border-radius: 8px !important; border: none !important;
}}
div[data-testid="stFormSubmitButton"] > button:hover, div[data-testid="stButton"] > button:hover {{ background-color: #be123c !important; }}

/* Tarjetas de KPIs */
.metric-card {{ background-color: rgba(255,255,255,0.1); padding: 20px; border-radius: 10px; border-left: 5px solid #e11d48; height: 100%; }}
.metric-value {{ font-size: 1.8rem; font-weight: bold; color: #89F336; }}
.metric-label {{ font-size: 0.9rem; color: #e5e7eb; }}
.metric-delta {{ font-size: 0.85rem; color: #fcd34d; margin-top: 4px; }}

/* Estilos para tabs */
button[data-baseweb="tab"] {{ background-color: transparent !important; color: white !important; font-weight: bold !important; font-size: 16px !important; }}
button[data-baseweb="tab"][aria-selected="true"] {{ background-color: #e11d48 !important; color: white !important; border-radius: 8px 8px 0 0 !important; }}
[data-testid="stTabs"] {{ background-color: rgba(20,25,45,0.5) !important; border-radius: 12px !important; }}

/* Tabla semaforo productividad */
.semaforo-table th {{ background-color: #203764; color: white; padding: 8px; text-align: center; border: 1px solid #4b5563; }}
.semaforo-table td {{ padding: 6px; text-align: center; border: 1px solid #4b5563; font-weight: bold; }}

/* Forzar texto blanco en tablas de Streamlit (Comisiones y Productividades) */
[data-testid="stDataFrame"] * {{ color: white !important; }}
[data-testid="stDataFrame"] td {{ color: white !important; background-color: transparent !important; }}
[data-testid="stDataFrame"] th {{ color: white !important; background-color: rgba(30,41,59,0.9) !important; }}
[data-testid="stDataFrame"] tbody tr {{ background-color: rgba(255,255,255,0.05) !important; }}
[data-testid="stDataFrame"] tbody tr:hover {{ background-color: rgba(255,255,255,0.1) !important; }}
.stTable td {{ color: white !important; }}
.stTable th {{ color: white !important; }}

/* Tabla semaforo productividad mejorada */
.semaforo-table {{ border-collapse: collapse; width: 100%; font-size: 13px; color: white !important; }}
.semaforo-table th {{ background-color: #203764; color: white !important; padding: 8px; text-align: center; border: 1px solid #4b5563; white-space: nowrap; min-width: 55px; }}
.semaforo-table td {{ padding: 6px; text-align: center; border: 1px solid #4b5563; font-weight: bold; color: white !important; white-space: nowrap; min-width: 55px; }}
.semaforo-table td:first-child, .semaforo-table th:first-child {{ min-width: 220px !important; text-align: left !important; }}
.semaforo-table td:nth-child(2), .semaforo-table th:nth-child(2),
.semaforo-table td:nth-child(3), .semaforo-table th:nth-child(3),
.semaforo-table td:nth-child(4), .semaforo-table th:nth-child(4) {{ min-width: 90px !important; }}
/* ===== st.metric NATIVO ===== */
[data-testid="stMetricValue"] {{ color: #89F336 !important; font-weight: bold !important; font-size: 1.6rem !important; }}
[data-testid="stMetricLabel"] {{ color: #e5e7eb !important; font-size: 0.9rem !important; }}
[data-testid="stMetricDelta"] {{ color: #fcd34d !important; font-size: 0.85rem !important; }}

/* ===== DATAFRAME / TABLE - FONDO OSCURO ===== */
[data-testid="stDataFrame"] {{ background-color: rgba(15, 23, 42, 0.85) !important; border-radius: 8px !important; padding: 4px !important; border: 2px solid #334155 !important; }}
[data-testid="stDataFrame"] * {{ color: white !important; }}
[data-testid="stDataFrame"] td {{ color: white !important; background-color: rgba(30,41,59,0.4) !important; border: 1px solid rgba(75,85,99,0.3) !important; font-weight: 600 !important; }}
[data-testid="stDataFrame"] th {{ color: white !important; background-color: rgba(30,41,59,0.95) !important; border: 1px solid rgba(75,85,99,0.5) !important; font-weight: 900 !important; }}
[data-testid="stDataFrame"] tbody tr {{ background-color: rgba(30,41,59,0.4) !important; }}
[data-testid="stDataFrame"] tbody tr:hover {{ background-color: rgba(51,65,85,0.7) !important; }}

.stTable td {{ color: white !important; background-color: rgba(30,41,59,0.4) !important; border: 1px solid rgba(75,85,99,0.3) !important; font-weight: 600 !important; }}
.stTable th {{ color: white !important; background-color: rgba(30,41,59,0.95) !important; border: 1px solid rgba(75,85,99,0.5) !important; font-weight: 900 !important; }}
.stTable tbody tr {{ background-color: rgba(30,41,59,0.4) !important; }}
.stTable tbody tr:hover {{ background-color: rgba(51,65,85,0.7) !important; }}

/* ===== EXPANDER ===== */
[data-testid="stExpander"] {{ background-color: rgba(20,25,45,0.6) !important; border-radius: 8px !important; }}
[data-testid="stExpander"] > div:first-child {{ color: white !important; font-weight: bold !important; }}

/* ===== SELECTBOX / MULTISELECT LABELS ===== */
[data-testid="stSelectbox"] label, [data-testid="stMultiSelect"] label {{ color: white !important; }}

/* ===== CHECKBOX ===== */
[data-testid="stCheckbox"] label {{ color: white !important; }}

/* ===== DOWNLOAD BUTTON ===== */
[data-testid="stDownloadButton"] button {{ background-color: #0ea5e9 !important; color: white !important; }}
</style>
<div style="position: fixed; bottom: 10px; right: 20px; color: #666; font-size: 12px; z-index: 1000;">Desarrollado por: Ing. Diego Fernández</div>
"""
st.markdown(estilo_html, unsafe_allow_html=True)

# ==========================================
# 2. CARGA DE CATÁLOGOS DE USUARIOS (LOGIN)
# ==========================================
@st.cache_data(ttl=600)
def cargar_usuarios_directivos():
    usuarios_admin = {}
    try:
        conn = pyodbc.connect(conn_str)
        df_adm = pd.read_sql("SELECT NOMBRE, PUESTO, CONTRASEÑA_VIATICOS FROM CATALOGO_PERSONAL_ADMINISTRATIVO WHERE ESTATUS = 'ACTIVO'", conn)
        for _, row in df_adm.iterrows():
            puesto = str(row['PUESTO']).upper()
            nombre = str(row['NOMBRE']).strip()
            nombre_upper = nombre.upper()

            rol_asignado = None
            if 'GERENTE' in puesto or ("JUAN" in nombre_upper and "OSORIO" in nombre_upper) or ("ARMANDO" in nombre_upper and "HUERTA" in nombre_upper):
                rol_asignado = 'GERENTE'
            elif 'SUPERVISOR' in puesto:
                rol_asignado = 'SUPERVISOR'

            if rol_asignado:
                usuarios_admin[nombre] = {
                    'rol': rol_asignado,
                    'password': str(row['CONTRASEÑA_VIATICOS']).strip() if str(row['CONTRASEÑA_VIATICOS']) != 'None' else '1234'
                }

        # Integración de Directores vía .env
        usuarios_admin["DANIEL HERNANDEZ"] = {'rol': 'DIRECTOR', 'password': os.getenv("PASS_DIR_DANIEL")}
        usuarios_admin["ALEJANDRA REYMUNDO"] = {'rol': 'DIRECTOR', 'password': os.getenv("PASS_DIR_ALE")}
        usuarios_admin["GERARDO SANCHEZ"] = {'rol': 'DIRECTOR', 'password': os.getenv("PASS_DIR_GERA")}

    except Exception as e:
        st.error(f"Error cargando usuarios: {e}")
    finally:
        if 'conn' in locals(): conn.close()

    return usuarios_admin

usuarios_dict = cargar_usuarios_directivos()

# ==========================================
# 3. CONTROL DE SESIÓN Y LOGIN
# ==========================================
if 'metricas_logged_in' not in st.session_state: 
    st.session_state.metricas_logged_in = False

if not st.session_state.metricas_logged_in:
    st.write("<br><br>", unsafe_allow_html=True)
    col_izq, col_centro, col_der = st.columns([1, 1.5, 1])

    with col_centro:
        st.markdown("<h1 style='text-align: center; color: #38bdf8 !important;'>📊 OMER MÉTRICAS EJECUTIVAS</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; font-size: 18px;'>Acceso Exclusivo a Directores y Gerentes</p>", unsafe_allow_html=True)
        st.divider()

        rol_sel = st.selectbox("Puesto:", ["", "SUPERVISOR", "GERENTE", "DIRECTOR"])
        if rol_sel:
            lista = sorted([nom for nom, dat in usuarios_dict.items() if dat['rol'] == rol_sel])
            u_sel = st.selectbox("Nombre:", [""] + lista)
            pwd = st.text_input("Contraseña:", type="password", placeholder="••••••••")

            st.write("<br>", unsafe_allow_html=True)
            if st.button("INGRESAR AL TABLERO", type="primary", use_container_width=True):
                if u_sel and pwd == usuarios_dict[u_sel]['password']:
                    st.session_state.metricas_logged_in = True
                    st.session_state.metricas_usuario = u_sel
                    st.session_state.metricas_rol = usuarios_dict[u_sel]['rol']
                    st.rerun()
                else: 
                    st.error("❌ Credenciales incorrectas. Acceso denegado.")
    st.stop()

# ==========================================
# HEADER PRINCIPAL (POST-LOGIN)
# ==========================================
col_titulo, col_logout = st.columns([4, 1])
with col_titulo:
    st.title("📊 Tablero Ejecutivo: Métricas y KPIs")
    st.caption(f"👤 **Usuario Activo:** {st.session_state.metricas_usuario} | 🛡️ **Rol:** {st.session_state.metricas_rol}")
with col_logout:
    st.write("<br>", unsafe_allow_html=True)
    if st.button("🚪 Cerrar Sesión", use_container_width=True):
        st.session_state.metricas_logged_in = False
        st.rerun()

st.divider()

# ==========================================
# TABS PRINCIPALES
# ==========================================
tab_viaticos, tab_comisiones, tab_productividad = st.tabs(["💰 VIÁTICOS", "💵 PAGO COMISIONES", "📊 PRODUCTIVIDADES"])

# =============================================================================
# =============================================================================
# PESTAÑA 1: VIÁTICOS (CÓDIGO ORIGINAL + COMPARATIVO MES VS MES)
# =============================================================================
# =============================================================================
with tab_viaticos:

    # ==========================================
    # 4. EXTRACCIÓN DE DATOS VIATICOS
    # ==========================================
    @st.cache_data(ttl=300)
    def cargar_datos_metricas(fecha_inicio, fecha_fin):
        try:
            conn = pyodbc.connect(conn_str)
            query_viaticos = """
                SELECT 
                    FECHA, FOLIO_UNICO, PLAZA_DEL_SERVICIO, GERENTE, SUPERVISOR, TECNICO,
                    ESTATUS_DEL_VIATICO, TOTAL, CAMION, TAXI, GASOLINA, CASETAS, 
                    COMIDA, HOSPEDAJE, RENTA_AUTOMOVIL
                FROM VIATICOS_FINAL
                WHERE FECHA >= ? AND FECHA <= ?
            """
            df = pd.read_sql(query_viaticos, conn, params=(fecha_inicio.strftime('%Y-%m-%d'), fecha_fin.strftime('%Y-%m-%d')))

            query_plazas = "SELECT DISTINCT PLAZA FROM CATALOGO_PERSONAL_OPERATIVO WHERE ESTATUS = 'ACTIVO'"
            df_plazas = pd.read_sql(query_plazas, conn)
            lista_plazas = df_plazas['PLAZA'].dropna().str.strip().str.upper().unique().tolist()

            return df, lista_plazas
        except Exception as e:
            st.error(f"Error de base de datos: {e}")
            return pd.DataFrame(), []
        finally:
            if 'conn' in locals(): conn.close()

    @st.cache_data(ttl=300)
    def cargar_datos_metricas_mes(anio, mes):
        """Carga todos los viáticos de un mes calendario completo para comparativo."""
        try:
            conn = pyodbc.connect(conn_str)
            inicio = datetime(anio, mes, 1)
            fin = datetime(anio, mes, calendar.monthrange(anio, mes)[1])
            query = """
                SELECT TOTAL, ESTATUS_DEL_VIATICO
                FROM VIATICOS_FINAL
                WHERE FECHA >= ? AND FECHA <= ?
            """
            df = pd.read_sql(query, conn, params=(inicio.strftime('%Y-%m-%d'), fin.strftime('%Y-%m-%d')))
            conn.close()
            return df
        except:
            return pd.DataFrame()

    # ==========================================
    # 5. PANTALLA PRINCIPAL: TABLERO VIATICOS
    # ==========================================
    col_f1, col_f2 = st.columns(2)
    fecha_inicio = col_f1.date_input("Fecha Inicio:", value=ahora_mexico().date() - timedelta(days=7), key="v_fec_ini")
    fecha_fin = col_f2.date_input("Fecha Fin:", value=ahora_mexico().date(), key="v_fec_fin")

    df_raw, catalogo_plazas = cargar_datos_metricas(fecha_inicio, fecha_fin)

    # --- DATOS PARA COMPARATIVO MES VS MES ---
    anio_comp = fecha_inicio.year
    mes_comp = fecha_inicio.month
    mes_ant_anio = anio_comp if mes_comp > 1 else anio_comp - 1
    mes_ant_num = mes_comp - 1 if mes_comp > 1 else 12
    df_viat_mes_ant = cargar_datos_metricas_mes(mes_ant_anio, mes_ant_num)

    if df_raw.empty:
        st.warning("No hay datos financieros procesados en este rango de fechas.")
    else:
        # Limpiar nulos para los filtros
        df_raw['GERENTE'] = df_raw['GERENTE'].fillna('SIN ASIGNAR').astype(str).str.upper()
        df_raw['SUPERVISOR'] = df_raw['SUPERVISOR'].fillna('SIN ASIGNAR').astype(str).str.upper()
        df_raw['PLAZA_DEL_SERVICIO'] = df_raw['PLAZA_DEL_SERVICIO'].fillna('SIN ASIGNAR').astype(str).str.upper()
        df_raw['TECNICO'] = df_raw['TECNICO'].fillna('SIN ASIGNAR').astype(str).str.upper()

        # ==========================================
        # FILTROS EN CASCADA (DINÁMICOS)
        # ==========================================
        with st.expander("⚙️ Filtros Avanzados", expanded=False):
            c1, c2, c3, c4 = st.columns(4)

            # 1. Filtro Gerente
            gerentes_unicos = sorted(df_raw['GERENTE'].unique().tolist())
            filtro_gerente = c1.multiselect("Filtrar por Gerente:", options=gerentes_unicos, key="v_filt_ger")

            df_temp_ger = df_raw[df_raw['GERENTE'].isin(filtro_gerente)] if filtro_gerente else df_raw

            # 2. Filtro Supervisor
            supervisores_unicos = sorted(df_temp_ger['SUPERVISOR'].unique().tolist())
            filtro_supervisor = c2.multiselect("Filtrar por Supervisor:", options=supervisores_unicos, key="v_filt_sup")

            df_temp_sup = df_temp_ger[df_temp_ger['SUPERVISOR'].isin(filtro_supervisor)] if filtro_supervisor else df_temp_ger

            # 3. Filtro Plaza
            plazas_unicas = sorted(df_temp_sup['PLAZA_DEL_SERVICIO'].unique().tolist())
            filtro_plaza = c3.multiselect("Filtrar por Plaza:", options=plazas_unicas, key="v_filt_plz")

            df_temp_plz = df_temp_sup[df_temp_sup['PLAZA_DEL_SERVICIO'].isin(filtro_plaza)] if filtro_plaza else df_temp_sup

            # 4. Filtro Técnico
            tecnicos_unicos = sorted(df_temp_plz['TECNICO'].unique().tolist())
            filtro_tecnico = c4.multiselect("Filtrar por Técnico:", options=tecnicos_unicos, key="v_filt_tec")

        # Aplicar todos los filtros seleccionados al DataFrame final
        df_filtrado = df_raw.copy()
        if filtro_gerente:
            df_filtrado = df_filtrado[df_filtrado['GERENTE'].isin(filtro_gerente)]
        if filtro_supervisor:
            df_filtrado = df_filtrado[df_filtrado['SUPERVISOR'].isin(filtro_supervisor)]
        if filtro_plaza:
            df_filtrado = df_filtrado[df_filtrado['PLAZA_DEL_SERVICIO'].isin(filtro_plaza)]
        if filtro_tecnico:
            df_filtrado = df_filtrado[df_filtrado['TECNICO'].isin(filtro_tecnico)]

        # DataFrames derivados por Estatus
        df_aprobados = df_filtrado[df_filtrado['ESTATUS_DEL_VIATICO'] == 'APROBADO']
        df_rechazados = df_filtrado[df_filtrado['ESTATUS_DEL_VIATICO'].isin(['NO APROBADO', 'RECHAZADO'])]

        # --- KPIs ACTUALES ---
        total_aprobado = df_aprobados['TOTAL'].sum() if not df_aprobados.empty else 0.0
        total_servicios_aprobados = len(df_aprobados) 
        total_rechazado = df_rechazados['TOTAL'].sum() if not df_rechazados.empty else 0.0
        total_servicios_rechazados = len(df_rechazados)
        total_solicitudes = len(df_filtrado)
        tasa_aprobacion = (total_servicios_aprobados / total_solicitudes * 100) if total_solicitudes > 0 else 0
        ticket_promedio = (total_aprobado / total_servicios_aprobados) if total_servicios_aprobados > 0 else 0.0

        # --- KPIs MES ANTERIOR (inicializar siempre) ---
        total_aprob_ant = 0.0
        serv_aprob_ant = 0
        ticket_ant = 0.0
        var_monto = 0.0
        var_serv = 0.0
        var_ticket = 0.0

        if not df_viat_mes_ant.empty:
            df_aprob_ant = df_viat_mes_ant[df_viat_mes_ant['ESTATUS_DEL_VIATICO'] == 'APROBADO']
            total_aprob_ant = df_aprob_ant['TOTAL'].sum() if not df_aprob_ant.empty else 0
            serv_aprob_ant = len(df_aprob_ant)
            ticket_ant = (total_aprob_ant / serv_aprob_ant) if serv_aprob_ant > 0 else 0

            var_monto = ((total_aprobado - total_aprob_ant) / total_aprob_ant * 100) if total_aprob_ant > 0 else 0
            var_serv = ((total_servicios_aprobados - serv_aprob_ant) / serv_aprob_ant * 100) if serv_aprob_ant > 0 else 0
            var_ticket = ((ticket_promedio - ticket_ant) / ticket_ant * 100) if ticket_ant > 0 else 0

        # ==========================================
        # 6. KPIs PRINCIPALES (2 FILAS) + COMPARATIVO
        # ==========================================
        st.markdown("### 💰 Resumen Financiero y Operativo")

        col_k1, col_k2, col_k3 = st.columns(3)
        col_k1.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Monto Aprobado / Dispersado</div>
            <div class="metric-value">${total_aprobado:,.2f}</div>
            <div class="metric-delta">Mes ant: ${total_aprob_ant:,.2f} ({var_monto:+.1f}%)</div>
        </div>
        """, unsafe_allow_html=True)
        col_k2.markdown(f"""
        <div class="metric-card" style="border-left-color: #10b981;">
            <div class="metric-label">Servicios Aprobados</div>
            <div class="metric-value" style="color: #34d399;">{total_servicios_aprobados:,}</div>
            <div class="metric-delta">Mes ant: {serv_aprob_ant:,} ({var_serv:+.1f}%)</div>
        </div>
        """, unsafe_allow_html=True)
        col_k3.markdown(f"""
        <div class="metric-card" style="border-left-color: #3b82f6;">
            <div class="metric-label">Ticket Promedio (Monto/ODT)</div>
            <div class="metric-value" style="color: #93c5fd;">${ticket_promedio:,.2f}</div>
            <div class="metric-delta">Mes ant: ${ticket_ant:,.2f} ({var_ticket:+.1f}%)</div>
        </div>
        """, unsafe_allow_html=True)

        st.write("<br>", unsafe_allow_html=True)

        col_k4, col_k5, col_k6 = st.columns(3)
        col_k4.markdown(f"""
        <div class="metric-card" style="border-left-color: #f59e0b;">
            <div class="metric-label">Monto Rechazado / Ahorrado</div>
            <div class="metric-value" style="color: #fcd34d;">${total_rechazado:,.2f}</div>
        </div>
        """, unsafe_allow_html=True)
        col_k5.markdown(f"""
        <div class="metric-card" style="border-left-color: #ef4444;">
            <div class="metric-label">Servicios Rechazados</div>
            <div class="metric-value" style="color: #fca5a5;">{total_servicios_rechazados:,}</div>
        </div>
        """, unsafe_allow_html=True)
        col_k6.markdown(f"""
        <div class="metric-card" style="border-left-color: #8b5cf6;">
            <div class="metric-label">Tasa de Aprobación Global</div>
            <div class="metric-value" style="color: #c4b5fd;">{tasa_aprobacion:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)

        st.write("<br>", unsafe_allow_html=True)

        # ==========================================
        # 7. GRÁFICOS Y ANÁLISIS (PLOTLY)
        # ==========================================

        # Función para forzar letras blancas, gruesas y expandir ejes (Evita cortes)
        def aplicar_estilos_texto(fig, expand_x=False, df_max_val=0, is_pie=False):
            fig.update_layout(
                plot_bgcolor='rgba(0,0,0,0)', 
                paper_bgcolor='rgba(0,0,0,0)', 
                font=dict(color="white", size=15, family="Arial Black"),
                margin=dict(l=0, r=60, t=30, b=0) # Margen derecho para evitar cortes
            )

            if not is_pie:
                fig.update_traces(cliponaxis=False) # Permite dibujar texto por fuera del eje
                if expand_x and df_max_val > 0:
                    fig.update_xaxes(range=[0, df_max_val * 1.25]) # 25% de espacio extra para el número
                fig.update_xaxes(tickfont=dict(color='white', size=14, family='Arial Black'), title_font=dict(size=14, color='white', family='Arial Black'))
                fig.update_yaxes(tickfont=dict(color='white', size=14, family='Arial Black'), title_font=dict(size=14, color='white', family='Arial Black'))

            return fig

        if not df_aprobados.empty:

            c_graf1, c_graf2 = st.columns([1.5, 1])

            with c_graf1:
                st.markdown("##### 📈 Tendencia de Gasto Diario")
                df_tendencia = df_aprobados.groupby(pd.to_datetime(df_aprobados['FECHA']).dt.date)['TOTAL'].sum().reset_index()
                fig_trend = px.line(df_tendencia, x='FECHA', y='TOTAL', markers=True, 
                                    color_discrete_sequence=['#89F336'])
                fig_trend = aplicar_estilos_texto(fig_trend)
                fig_trend.update_layout(yaxis_tickprefix='$', yaxis_title="Monto ($)", xaxis_title="Fecha")
                fig_trend.update_traces(texttemplate='<b>$%{y:,.0f}</b>', textposition='top center', textfont=dict(color='white', size=15))
                st.plotly_chart(fig_trend, use_container_width=True)

            with c_graf2:
                st.markdown("##### 🍩 Desglose por Concepto")
                cols_conceptos = ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL']
                suma_conceptos = df_aprobados[cols_conceptos].sum().reset_index()
                suma_conceptos.columns = ['CONCEPTO', 'MONTO']
                suma_conceptos = suma_conceptos[suma_conceptos['MONTO'] > 0]

                fig_pie = px.pie(suma_conceptos, values='MONTO', names='CONCEPTO', hole=0.4,
                                 color_discrete_sequence=px.colors.sequential.RdBu)
                fig_pie = aplicar_estilos_texto(fig_pie, is_pie=True)
                fig_pie.update_traces(textposition='inside', textinfo='percent+label', 
                                      textfont=dict(color='white', size=16, family='Arial Black'))
                st.plotly_chart(fig_pie, use_container_width=True)

            st.divider()

            c_graf3, c_graf4 = st.columns(2)

            with c_graf3:
                st.markdown("##### 🏢 Gasto por Gerente")
                df_ger = df_aprobados.groupby('GERENTE')['TOTAL'].sum().reset_index().sort_values(by='TOTAL', ascending=True)
                fig_bar_ger = px.bar(df_ger, x='TOTAL', y='GERENTE', orientation='h', color_discrete_sequence=['#8b5cf6'], text='TOTAL')
                fig_bar_ger = aplicar_estilos_texto(fig_bar_ger, expand_x=True, df_max_val=df_ger['TOTAL'].max())
                fig_bar_ger.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside', textfont=dict(color='white', size=15))
                fig_bar_ger.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto Aprobado")
                st.plotly_chart(fig_bar_ger, use_container_width=True)

            with c_graf4:
                st.markdown("##### 👷‍♂️ Top 5 Técnicos (Mayor Gasto)")
                df_tec = df_aprobados.groupby('TECNICO')['TOTAL'].sum().reset_index().sort_values(by='TOTAL', ascending=True).tail(5)
                fig_bar_tec = px.bar(df_tec, x='TOTAL', y='TECNICO', orientation='h', color_discrete_sequence=['#f59e0b'], text='TOTAL')
                fig_bar_tec = aplicar_estilos_texto(fig_bar_tec, expand_x=True, df_max_val=df_tec['TOTAL'].max())
                fig_bar_tec.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside', textfont=dict(color='white', size=15))
                fig_bar_tec.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto Aprobado")
                st.plotly_chart(fig_bar_tec, use_container_width=True)

            st.divider()

            c_graf5, c_graf6 = st.columns(2)

            with c_graf5:
                st.markdown("##### 👥 Gasto por Supervisor")
                df_sup = df_aprobados.groupby('SUPERVISOR')['TOTAL'].sum().reset_index().sort_values(by='TOTAL', ascending=True).tail(10)
                fig_bar_sup = px.bar(df_sup, x='TOTAL', y='SUPERVISOR', orientation='h', color_discrete_sequence=['#e11d48'], text='TOTAL')
                fig_bar_sup = aplicar_estilos_texto(fig_bar_sup, expand_x=True, df_max_val=df_sup['TOTAL'].max())
                fig_bar_sup.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside', textfont=dict(color='white', size=15))
                fig_bar_sup.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto Aprobado")
                st.plotly_chart(fig_bar_sup, use_container_width=True)

            with c_graf6:
                st.markdown("##### 📍 Gasto Operativo por Plaza")
                df_plazas_gastos = df_aprobados.groupby('PLAZA_DEL_SERVICIO')['TOTAL'].sum().reset_index()

                # Filtramos el catálogo de plazas para mostrar solo las relacionadas con los filtros activos
                plazas_validas = df_filtrado['PLAZA_DEL_SERVICIO'].unique()
                df_catalogo_completo = pd.DataFrame({'PLAZA_DEL_SERVICIO': plazas_validas})

                df_plazas_final = pd.merge(df_catalogo_completo, df_plazas_gastos, on='PLAZA_DEL_SERVICIO', how='left').fillna(0)
                df_plazas_final = df_plazas_final.sort_values(by='TOTAL', ascending=True)

                fig_bar_plaza = px.bar(df_plazas_final, x='TOTAL', y='PLAZA_DEL_SERVICIO', orientation='h', color_discrete_sequence=['#38bdf8'], text='TOTAL')
                fig_bar_plaza = aplicar_estilos_texto(fig_bar_plaza, expand_x=True, df_max_val=df_plazas_final['TOTAL'].max())
                fig_bar_plaza.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside', textfont=dict(color='white', size=15))
                fig_bar_plaza.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto Aprobado", height=max(400, len(df_plazas_final) * 30))
                st.plotly_chart(fig_bar_plaza, use_container_width=True)

        else:
            st.info("No hay solicitudes APROBADAS bajo los filtros seleccionados para mostrar gráficos financieros.")


# =============================================================================
# =============================================================================
# PESTAÑA 2: PAGO COMISIONES (CÓDIGO ORIGINAL + COMPARATIVO MES VS MES)
# =============================================================================
# =============================================================================
with tab_comisiones:

    # ==========================================
    # 4B. EXTRACCIÓN DE DATOS COMISIONES - CORREGIDO CON CONSULTA ROBUSTA
    # ==========================================
    # Diccionario de meses en español (global para reutilizar)
    MESES_ES = {
        1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
        5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
        9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
    }

    @st.cache_data(ttl=300)
    def cargar_datos_comisiones(anio, mes):
        """Carga comisiones filtrando por YEAR y MONTH de FECHA_CONCLUSION_DEL_SERVICIO."""
        try:
            conn = pyodbc.connect(conn_str)

            # Calcular rango de fechas para el mes completo
            import calendar
            primer_dia = datetime(anio, mes, 1)
            ultimo_dia = datetime(anio, mes, calendar.monthrange(anio, mes)[1], 23, 59, 59)

            # Consulta por rango de fechas (ignora la hora, solo compara fecha)
            query = """
                SELECT 
                    IdRegistro, Periodo, CASO_NUEVO_BIMBO_ODT, REGION, PLAZA, ESTADO,
                    GERENTE, SUPERVISOR, NOMBRE_TECNICOS, PROCESO, TIPO_DE_SERVICIO,
                    PRIORIDAD, COMERCIO, ZONA, ESTATUS,
                    FECHA_CONCLUSION_DEL_SERVICIO, AFILIACION, FECHA_GARANTIA, FECHA_INICIO,
                    C_P, NUMERO_DE_VISITAS, CLIENTE, CANTIDAD_DE_ROLLOS, FECHA_CREACION,
                    ESQUEMA, MULTIPLICADOR, CONTEO_DE_SERVICIOS, SERVICIO_VIATICADO,
                    VIATICO_OTORGADO, NUMERO_DE_VECES_VIATICADO,
                    IMPORTE_TRANSPORTE, IMPORTE_BAU, IMPORTE_BAE, IMPORTE_POR_INSUMOS,
                    IMPORTE_POR_EXITO_BIMBO, IMPORTE_POR_NO_EXITO_BIMBO,
                    IMPORTE_TOSHIBA_DOMINGO_INHABIL, IMPORTE_MEXIPAY_TPV,
                    IMPORTE_MEXIPAY_INSUMOS, IMPORTE_KUSHKY_TPV, IMPORTE_KUSHKY_INSUMOS,
                    IMPORTE_TELEPERFORMANCE
                FROM COMISIONES
                WHERE FECHA_CONCLUSION_DEL_SERVICIO >= ? 
                  AND FECHA_CONCLUSION_DEL_SERVICIO <= ?
                ORDER BY FECHA_CONCLUSION_DEL_SERVICIO
            """
            df = pd.read_sql(query, conn, params=(primer_dia, ultimo_dia))
            return df
        except Exception as e:
            st.error(f"Error de base de datos (Comisiones): {e}")
            return pd.DataFrame()
        finally:
            if 'conn' in locals(): conn.close()

    # ==========================================
    # 5B. SELECTOR DE MES (Único filtro de fecha) - CORREGIDO
    # ==========================================
    st.markdown("### 📅 Selecciona el Periodo de Comisiones")

    col_m1, col_m2 = st.columns(2)

    # Generar lista de meses disponibles SOLO desde ENERO 2026 en adelante, en ESPAÑOL
    hoy = ahora_mexico()
    meses_opciones = []

    # Fecha de inicio: Enero 2026
    fecha_inicio = datetime(2026, 1, 1)
    fecha_actual = hoy.replace(day=1)

    # Generar meses desde Enero 2026 hasta el mes actual
    while fecha_inicio <= fecha_actual:
        mes_nombre = MESES_ES[fecha_inicio.month]
        meses_opciones.append((
            fecha_inicio.year, 
            fecha_inicio.month, 
            f"{mes_nombre} {fecha_inicio.year}"
        ))
        # Avanzar al siguiente mes
        if fecha_inicio.month == 12:
            fecha_inicio = fecha_inicio.replace(year=fecha_inicio.year + 1, month=1)
        else:
            fecha_inicio = fecha_inicio.replace(month=fecha_inicio.month + 1)

    # Ordenar de más reciente a más antiguo
    meses_opciones.reverse()

    meses_labels = [m[2] for m in meses_opciones]
    mes_sel = col_m1.selectbox("Periodo:", options=meses_labels, index=0, key="com_mes")

    idx_sel = meses_labels.index(mes_sel)
    anio_sel = meses_opciones[idx_sel][0]
    mes_num_sel = meses_opciones[idx_sel][1]

    # Cargar datos mes actual y mes anterior
    df_com = cargar_datos_comisiones(anio_sel, mes_num_sel)

    # Calcular mes anterior para comparativo
    mes_ant_anio = anio_sel if mes_num_sel > 1 else anio_sel - 1
    mes_ant_num = mes_num_sel - 1 if mes_num_sel > 1 else 12
    df_com_ant = cargar_datos_comisiones(mes_ant_anio, mes_ant_num)

    if df_com.empty:
        st.warning(f"No hay datos de comisiones para **{mes_sel}**.")
    else:
        # ==========================================
        # PREPARACIÓN DE DATOS
        # ==========================================
        # Columnas de importes
        cols_importes = [
            'IMPORTE_TRANSPORTE', 'IMPORTE_BAU', 'IMPORTE_BAE', 'IMPORTE_POR_INSUMOS',
            'IMPORTE_POR_EXITO_BIMBO', 'IMPORTE_POR_NO_EXITO_BIMBO',
            'IMPORTE_TOSHIBA_DOMINGO_INHABIL', 'IMPORTE_MEXIPAY_TPV',
            'IMPORTE_MEXIPAY_INSUMOS', 'IMPORTE_KUSHKY_TPV', 'IMPORTE_KUSHKY_INSUMOS',
            'IMPORTE_TELEPERFORMANCE'
        ]

        # Asegurar que sean numéricos
        for col in cols_importes:
            if col in df_com.columns:
                df_com[col] = pd.to_numeric(df_com[col], errors='coerce').fillna(0)

        # Calcular importe total por servicio
        df_com['IMPORTE_TOTAL'] = df_com[cols_importes].sum(axis=1)

        # Limpiar campos de texto para filtros
        for col in ['GERENTE', 'SUPERVISOR', 'NOMBRE_TECNICOS', 'PLAZA', 'PROCESO', 'ESQUEMA', 'TIPO_DE_SERVICIO']:
            if col in df_com.columns:
                df_com[col] = df_com[col].fillna('SIN ASIGNAR').astype(str).str.strip().str.upper()

        # --- PREPARAR MES ANTERIOR ---
        if not df_com_ant.empty:
            for col in cols_importes:
                if col in df_com_ant.columns:
                    df_com_ant[col] = pd.to_numeric(df_com_ant[col], errors='coerce').fillna(0)
            df_com_ant['IMPORTE_TOTAL'] = df_com_ant[cols_importes].sum(axis=1)
            for col in ['GERENTE', 'SUPERVISOR', 'NOMBRE_TECNICOS', 'PLAZA', 'ESQUEMA']:
                if col in df_com_ant.columns:
                    df_com_ant[col] = df_com_ant[col].fillna('SIN ASIGNAR').astype(str).str.strip().str.upper()

        # ==========================================
        # FILTROS EN CASCADA (DINÁMICOS)
        # ==========================================
        with st.expander("⚙️ Filtros Avanzados de Comisiones", expanded=False):
            fc1, fc2, fc3 = st.columns(3)

            # 1. Filtro Gerente
            gerentes_unicos = sorted(df_com['GERENTE'].unique().tolist())
            filtro_gerente_c = fc1.multiselect("Filtrar por Gerente:", options=gerentes_unicos, key="c_filt_ger")
            df_temp_ger_c = df_com[df_com['GERENTE'].isin(filtro_gerente_c)] if filtro_gerente_c else df_com

            # 2. Filtro Supervisor
            supervisores_unicos = sorted(df_temp_ger_c['SUPERVISOR'].unique().tolist())
            filtro_supervisor_c = fc2.multiselect("Filtrar por Supervisor:", options=supervisores_unicos, key="c_filt_sup")
            df_temp_sup_c = df_temp_ger_c[df_temp_ger_c['SUPERVISOR'].isin(filtro_supervisor_c)] if filtro_supervisor_c else df_temp_ger_c

            # 3. Filtro Plaza
            plazas_unicas = sorted(df_temp_sup_c['PLAZA'].unique().tolist())
            filtro_plaza_c = fc3.multiselect("Filtrar por Plaza:", options=plazas_unicas, key="c_filt_plz")
            df_temp_plz_c = df_temp_sup_c[df_temp_sup_c['PLAZA'].isin(filtro_plaza_c)] if filtro_plaza_c else df_temp_sup_c

            fc4, fc5 = st.columns(2)

            # 4. Filtro Esquema
            esquemas_unicos = sorted(df_temp_plz_c['ESQUEMA'].unique().tolist())
            filtro_esquema_c = fc4.multiselect("Filtrar por Esquema:", options=esquemas_unicos, key="c_filt_esq")
            df_temp_esq_c = df_temp_plz_c[df_temp_plz_c['ESQUEMA'].isin(filtro_esquema_c)] if filtro_esquema_c else df_temp_plz_c

            # 5. Filtro Proceso
            procesos_unicos = sorted(df_temp_esq_c['PROCESO'].unique().tolist())
            filtro_proceso_c = fc5.multiselect("Filtrar por Proceso:", options=procesos_unicos, key="c_filt_proc")

        # Aplicar todos los filtros
        df_com_filtrado = df_com.copy()
        if filtro_gerente_c:
            df_com_filtrado = df_com_filtrado[df_com_filtrado['GERENTE'].isin(filtro_gerente_c)]
        if filtro_supervisor_c:
            df_com_filtrado = df_com_filtrado[df_com_filtrado['SUPERVISOR'].isin(filtro_supervisor_c)]
        if filtro_plaza_c:
            df_com_filtrado = df_com_filtrado[df_com_filtrado['PLAZA'].isin(filtro_plaza_c)]
        if filtro_esquema_c:
            df_com_filtrado = df_com_filtrado[df_com_filtrado['ESQUEMA'].isin(filtro_esquema_c)]
        if filtro_proceso_c:
            df_com_filtrado = df_com_filtrado[df_com_filtrado['PROCESO'].isin(filtro_proceso_c)]

        # Aplicar mismos filtros al mes anterior para comparativo consistente
        df_com_ant_filt = df_com_ant.copy()
        if not df_com_ant_filt.empty:
            if filtro_gerente_c:
                df_com_ant_filt = df_com_ant_filt[df_com_ant_filt['GERENTE'].isin(filtro_gerente_c)]
            if filtro_supervisor_c:
                df_com_ant_filt = df_com_ant_filt[df_com_ant_filt['SUPERVISOR'].isin(filtro_supervisor_c)]
            if filtro_plaza_c:
                df_com_ant_filt = df_com_ant_filt[df_com_ant_filt['PLAZA'].isin(filtro_plaza_c)]
            if filtro_esquema_c:
                df_com_ant_filt = df_com_ant_filt[df_com_ant_filt['ESQUEMA'].isin(filtro_esquema_c)]
            if filtro_proceso_c:
                df_com_ant_filt = df_com_ant_filt[df_com_ant_filt['PROCESO'].isin(filtro_proceso_c)]

        # ==========================================
        # 6B. KPIs PRINCIPALES DE COMISIONES + COMPARATIVO
        # ==========================================
        st.markdown("### 💵 Resumen de Comisiones")

        total_comisiones = df_com_filtrado['IMPORTE_TOTAL'].sum()
        total_servicios = len(df_com_filtrado)
        total_tecnicos = df_com_filtrado['NOMBRE_TECNICOS'].nunique()
        total_plazas = df_com_filtrado['PLAZA'].nunique()
        promedio_por_servicio = total_comisiones / total_servicios if total_servicios > 0 else 0
        promedio_por_tecnico = total_comisiones / total_tecnicos if total_tecnicos > 0 else 0

        # Mes anterior (inicializar siempre)
        total_com_ant = 0.0
        total_serv_ant = 0
        total_tec_ant = 0
        prom_serv_ant = 0.0
        prom_tec_ant = 0.0
        var_total = 0.0
        var_serv = 0.0
        var_prom = 0.0

        if not df_com_ant_filt.empty:
            total_com_ant = df_com_ant_filt['IMPORTE_TOTAL'].sum()
            total_serv_ant = len(df_com_ant_filt)
            total_tec_ant = df_com_ant_filt['NOMBRE_TECNICOS'].nunique()
            prom_serv_ant = total_com_ant / total_serv_ant if total_serv_ant > 0 else 0
            prom_tec_ant = total_com_ant / total_tec_ant if total_tec_ant > 0 else 0

            var_total = ((total_comisiones - total_com_ant) / total_com_ant * 100) if total_com_ant > 0 else 0
            var_serv = ((total_servicios - total_serv_ant) / total_serv_ant * 100) if total_serv_ant > 0 else 0
            var_prom = ((promedio_por_servicio - prom_serv_ant) / prom_serv_ant * 100) if prom_serv_ant > 0 else 0

        # Suma por concepto
        suma_conceptos = {}
        for col in cols_importes:
            if col in df_com_filtrado.columns:
                suma_conceptos[col] = df_com_filtrado[col].sum()

        col_c1, col_c2, col_c3 = st.columns(3)
        col_c1.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Total en Comisiones</div>
            <div class="metric-value">${total_comisiones:,.2f}</div>
            <div class="metric-delta">Mes ant: ${total_com_ant:,.2f} ({var_total:+.1f}%)</div>
        </div>
        """, unsafe_allow_html=True)
        col_c2.markdown(f"""
        <div class="metric-card" style="border-left-color: #10b981;">
            <div class="metric-label">Servicios Atendidos</div>
            <div class="metric-value" style="color: #34d399;">{total_servicios:,}</div>
            <div class="metric-delta">Mes ant: {total_serv_ant:,} ({var_serv:+.1f}%)</div>
        </div>
        """, unsafe_allow_html=True)
        col_c3.markdown(f"""
        <div class="metric-card" style="border-left-color: #3b82f6;">
            <div class="metric-label">Promedio por Servicio</div>
            <div class="metric-value" style="color: #93c5fd;">${promedio_por_servicio:,.2f}</div>
            <div class="metric-delta">Mes ant: ${prom_serv_ant:,.2f} ({var_prom:+.1f}%)</div>
        </div>
        """, unsafe_allow_html=True)

        st.write("<br>", unsafe_allow_html=True)

        col_c4, col_c5, col_c6 = st.columns(3)
        col_c4.markdown(f"""
        <div class="metric-card" style="border-left-color: #f59e0b;">
            <div class="metric-label">Técnicos Activos</div>
            <div class="metric-value" style="color: #fcd34d;">{total_tecnicos:,}</div>
            <div class="metric-delta">Mes ant: {total_tec_ant:,}</div>
        </div>
        """, unsafe_allow_html=True)
        col_c5.markdown(f"""
        <div class="metric-card" style="border-left-color: #8b5cf6;">
            <div class="metric-label">Promedio por Técnico</div>
            <div class="metric-value" style="color: #c4b5fd;">${promedio_por_tecnico:,.2f}</div>
            <div class="metric-delta">Mes ant: ${prom_tec_ant:,.2f}</div>
        </div>
        """, unsafe_allow_html=True)
        col_c6.markdown(f"""
        <div class="metric-card" style="border-left-color: #06b6d4;">
            <div class="metric-label">Plazas Cubiertas</div>
            <div class="metric-value" style="color: #67e8f9;">{total_plazas:,}</div>
        </div>
        """, unsafe_allow_html=True)

        st.write("<br>", unsafe_allow_html=True)

        # ==========================================
        # 7B. GRÁFICOS DE COMISIONES
        # ==========================================

        def aplicar_estilos_texto_c(fig, expand_x=False, df_max_val=0, is_pie=False):
            fig.update_layout(
                plot_bgcolor='rgba(0,0,0,0)', 
                paper_bgcolor='rgba(0,0,0,0)', 
                font=dict(color="white", size=15, family="Arial Black"),
                margin=dict(l=0, r=60, t=30, b=0)
            )
            if not is_pie:
                fig.update_traces(cliponaxis=False)
                if expand_x and df_max_val > 0:
                    fig.update_xaxes(range=[0, df_max_val * 1.25])
                fig.update_xaxes(tickfont=dict(color='white', size=14, family='Arial Black'), title_font=dict(size=14, color='white', family='Arial Black'))
                fig.update_yaxes(tickfont=dict(color='white', size=14, family='Arial Black'), title_font=dict(size=14, color='white', family='Arial Black'))
            return fig

        # --- FILA 1: Desglose por Concepto + Por Esquema ---
        gc1, gc2 = st.columns([1.2, 1])

        with gc1:
            st.markdown("##### 🍩 Desglose por Concepto de Pago")
            conceptos_df = pd.DataFrame({
                'CONCEPTO': [
                    'Transporte', 'BAU', 'BAE', 'Insumos', 'Éxito Bimbo', 'No Éxito Bimbo',
                    'Toshiba Dom/Inhábil', 'MexiPay TPV', 'MexiPay Insumos',
                    'Kushky TPV', 'Kushky Insumos', 'Teleperformance'
                ],
                'MONTO': [
                    suma_conceptos.get('IMPORTE_TRANSPORTE', 0),
                    suma_conceptos.get('IMPORTE_BAU', 0),
                    suma_conceptos.get('IMPORTE_BAE', 0),
                    suma_conceptos.get('IMPORTE_POR_INSUMOS', 0),
                    suma_conceptos.get('IMPORTE_POR_EXITO_BIMBO', 0),
                    suma_conceptos.get('IMPORTE_POR_NO_EXITO_BIMBO', 0),
                    suma_conceptos.get('IMPORTE_TOSHIBA_DOMINGO_INHABIL', 0),
                    suma_conceptos.get('IMPORTE_MEXIPAY_TPV', 0),
                    suma_conceptos.get('IMPORTE_MEXIPAY_INSUMOS', 0),
                    suma_conceptos.get('IMPORTE_KUSHKY_TPV', 0),
                    suma_conceptos.get('IMPORTE_KUSHKY_INSUMOS', 0),
                    suma_conceptos.get('IMPORTE_TELEPERFORMANCE', 0)
                ]
            })
            conceptos_df = conceptos_df[conceptos_df['MONTO'] > 0].sort_values('MONTO', ascending=False)

            if not conceptos_df.empty:
                fig_pie_c = px.pie(conceptos_df, values='MONTO', names='CONCEPTO', hole=0.4,
                                   color_discrete_sequence=px.colors.sequential.RdBu)
                fig_pie_c = aplicar_estilos_texto_c(fig_pie_c, is_pie=True)
                fig_pie_c.update_traces(textposition='inside', textinfo='percent+label', 
                                          textfont=dict(color='white', size=14, family='Arial Black'))
                st.plotly_chart(fig_pie_c, use_container_width=True)
            else:
                st.info("No hay conceptos con monto > 0")

        with gc2:
            st.markdown("##### 📊 Comisiones por Esquema")
            df_esquema = df_com_filtrado.groupby('ESQUEMA')['IMPORTE_TOTAL'].sum().reset_index().sort_values('IMPORTE_TOTAL', ascending=True)
            if not df_esquema.empty:
                fig_esq = px.bar(df_esquema, x='IMPORTE_TOTAL', y='ESQUEMA', orientation='h', 
                                 color_discrete_sequence=['#10b981'], text='IMPORTE_TOTAL')
                fig_esq = aplicar_estilos_texto_c(fig_esq, expand_x=True, df_max_val=df_esquema['IMPORTE_TOTAL'].max())
                fig_esq.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside', 
                                      textfont=dict(color='white', size=14))
                fig_esq.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto")
                st.plotly_chart(fig_esq, use_container_width=True)
            else:
                st.info("Sin datos por esquema")

        st.divider()

        # --- FILA 2: Top Técnicos + Por Proceso ---
        gc3, gc4 = st.columns(2)

        with gc3:
            st.markdown("##### 👷‍♂️ Top 10 Técnicos (Mayor Comisión)")
            df_tec_c = df_com_filtrado.groupby('NOMBRE_TECNICOS').agg({
                'IMPORTE_TOTAL': 'sum',
                'CASO_NUEVO_BIMBO_ODT': 'count'
            }).rename(columns={'CASO_NUEVO_BIMBO_ODT': 'SERVICIOS'}).reset_index()
            df_tec_c = df_tec_c.sort_values('IMPORTE_TOTAL', ascending=True).tail(10)

            if not df_tec_c.empty:
                fig_tec_c = px.bar(df_tec_c, x='IMPORTE_TOTAL', y='NOMBRE_TECNICOS', orientation='h',
                                   color='SERVICIOS', color_continuous_scale='YlOrRd', text='IMPORTE_TOTAL')
                fig_tec_c = aplicar_estilos_texto_c(fig_tec_c, expand_x=True, df_max_val=df_tec_c['IMPORTE_TOTAL'].max())
                fig_tec_c.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside',
                                        textfont=dict(color='white', size=13))
                fig_tec_c.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Comisión Total",
                                        coloraxis_colorbar=dict(title="Servicios", tickfont=dict(color='white')))
                st.plotly_chart(fig_tec_c, use_container_width=True)
            else:
                st.info("Sin datos de técnicos")

        with gc4:
            st.markdown("##### ⚙️ Comisiones por Proceso")
            df_proc = df_com_filtrado.groupby('PROCESO')['IMPORTE_TOTAL'].sum().reset_index().sort_values('IMPORTE_TOTAL', ascending=True)
            if not df_proc.empty:
                fig_proc = px.bar(df_proc, x='IMPORTE_TOTAL', y='PROCESO', orientation='h',
                                  color_discrete_sequence=['#f59e0b'], text='IMPORTE_TOTAL')
                fig_proc = aplicar_estilos_texto_c(fig_proc, expand_x=True, df_max_val=df_proc['IMPORTE_TOTAL'].max())
                fig_proc.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside',
                                       textfont=dict(color='white', size=14))
                fig_proc.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto")
                st.plotly_chart(fig_proc, use_container_width=True)
            else:
                st.info("Sin datos por proceso")

        st.divider()

        # --- FILA 3: Por Plaza + Por Tipo de Servicio ---
        gc5, gc6 = st.columns(2)

        with gc5:
            st.markdown("##### 📍 Comisiones por Plaza")
            df_plz_c = df_com_filtrado.groupby('PLAZA')['IMPORTE_TOTAL'].sum().reset_index().sort_values('IMPORTE_TOTAL', ascending=True).tail(15)
            if not df_plz_c.empty:
                fig_plz_c = px.bar(df_plz_c, x='IMPORTE_TOTAL', y='PLAZA', orientation='h',
                                   color_discrete_sequence=['#38bdf8'], text='IMPORTE_TOTAL')
                fig_plz_c = aplicar_estilos_texto_c(fig_plz_c, expand_x=True, df_max_val=df_plz_c['IMPORTE_TOTAL'].max())
                fig_plz_c.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside',
                                        textfont=dict(color='white', size=13))
                fig_plz_c.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto",
                                        height=max(400, len(df_plz_c) * 28))
                st.plotly_chart(fig_plz_c, use_container_width=True)
            else:
                st.info("Sin datos por plaza")

        with gc6:
            st.markdown("##### 🔧 Comisiones por Tipo de Servicio")
            df_tipo = df_com_filtrado.groupby('TIPO_DE_SERVICIO')['IMPORTE_TOTAL'].sum().reset_index().sort_values('IMPORTE_TOTAL', ascending=True)
            if not df_tipo.empty:
                fig_tipo = px.bar(df_tipo, x='IMPORTE_TOTAL', y='TIPO_DE_SERVICIO', orientation='h',
                                  color_discrete_sequence=['#e11d48'], text='IMPORTE_TOTAL')
                fig_tipo = aplicar_estilos_texto_c(fig_tipo, expand_x=True, df_max_val=df_tipo['IMPORTE_TOTAL'].max())
                fig_tipo.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside',
                                       textfont=dict(color='white', size=13))
                fig_tipo.update_layout(xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto",
                                       height=max(400, len(df_tipo) * 30))
                st.plotly_chart(fig_tipo, use_container_width=True)
            else:
                st.info("Sin datos por tipo de servicio")

        st.divider()

        # --- FILA 4: Técnicos con mayor pago por Toshiba Domingo/Inhábil ---
        gc7, gc8 = st.columns([1.2, 1])

        with gc7:
            st.markdown("##### 🏆 Top Técnicos - Toshiba Domingo/Inhábil")
            df_toshiba = df_com_filtrado[df_com_filtrado['IMPORTE_TOSHIBA_DOMINGO_INHABIL'] > 0].copy()
            if not df_toshiba.empty:
                df_tec_toshiba = df_toshiba.groupby('NOMBRE_TECNICOS').agg({
                    'IMPORTE_TOSHIBA_DOMINGO_INHABIL': 'sum',
                    'CASO_NUEVO_BIMBO_ODT': 'count'
                }).rename(columns={'CASO_NUEVO_BIMBO_ODT': 'SERVICIOS'}).reset_index()
                df_tec_toshiba = df_tec_toshiba.sort_values('IMPORTE_TOSHIBA_DOMINGO_INHABIL', ascending=True).tail(15)

                fig_toshiba = px.bar(
                    df_tec_toshiba, x='IMPORTE_TOSHIBA_DOMINGO_INHABIL', y='NOMBRE_TECNICOS', orientation='h',
                    color='SERVICIOS', color_continuous_scale='YlOrRd', text='IMPORTE_TOSHIBA_DOMINGO_INHABIL'
                )
                fig_toshiba = aplicar_estilos_texto_c(fig_toshiba, expand_x=True, df_max_val=df_tec_toshiba['IMPORTE_TOSHIBA_DOMINGO_INHABIL'].max())
                fig_toshiba.update_traces(texttemplate='<b>$%{text:,.2f}</b>', textposition='outside',
                                          textfont=dict(color='white', size=13))
                fig_toshiba.update_layout(
                    xaxis_tickprefix='$', yaxis_title="", xaxis_title="Monto Toshiba Dom/Inhábil",
                    coloraxis_colorbar=dict(title="Servicios", tickfont=dict(color='white')),
                    height=max(400, len(df_tec_toshiba) * 28)
                )
                st.plotly_chart(fig_toshiba, use_container_width=True)
            else:
                st.info("No hay pagos de Toshiba Domingo/Inhábil en este periodo")

        with gc8:
            st.markdown("##### 📋 Tabla Toshiba Domingo/Inhábil")
            if not df_toshiba.empty:
                df_tec_toshiba_tabla = df_toshiba.groupby('NOMBRE_TECNICOS').agg({
                    'IMPORTE_TOSHIBA_DOMINGO_INHABIL': 'sum',
                    'CASO_NUEVO_BIMBO_ODT': 'count'
                }).rename(columns={'CASO_NUEVO_BIMBO_ODT': 'SERVICIOS'}).reset_index()
                df_tec_toshiba_tabla = df_tec_toshiba_tabla.sort_values('IMPORTE_TOSHIBA_DOMINGO_INHABIL', ascending=False)
                df_tec_toshiba_tabla['IMPORTE_TOSHIBA_DOMINGO_INHABIL'] = df_tec_toshiba_tabla['IMPORTE_TOSHIBA_DOMINGO_INHABIL'].apply(lambda x: f"${x:,.2f}")
                df_tec_toshiba_tabla = df_tec_toshiba_tabla.rename(columns={
                    'NOMBRE_TECNICOS': 'TÉCNICO',
                    'IMPORTE_TOSHIBA_DOMINGO_INHABIL': 'MONTO TOSHIBA',
                    'SERVICIOS': '# SERVICIOS'
                })
                st.dataframe(df_tec_toshiba_tabla, use_container_width=True, hide_index=True)
            else:
                st.info("No hay datos para mostrar")

        st.divider()

        # ==========================================
        # 8B. DETALLE POR TÉCNICO (DRILL-DOWN)
        # ==========================================
        st.markdown("### 🔍 Detalle Individual por Técnico")

        tecnicos_lista = sorted(df_com_filtrado['NOMBRE_TECNICOS'].unique().tolist())
        tecnico_sel = st.selectbox("Selecciona un Técnico para ver su detalle:", [""] + tecnicos_lista, key="det_tec")

        if tecnico_sel:
            df_tecnico = df_com_filtrado[df_com_filtrado['NOMBRE_TECNICOS'] == tecnico_sel].copy()

            # KPIs del técnico
            total_tecnico = df_tecnico['IMPORTE_TOTAL'].sum()
            servicios_tecnico = len(df_tecnico)
            promedio_tecnico = total_tecnico / servicios_tecnico if servicios_tecnico > 0 else 0
            plazas_tecnico = df_tecnico['PLAZA'].nunique()
            esquema_tecnico = df_tecnico['ESQUEMA'].mode().iloc[0] if not df_tecnico['ESQUEMA'].mode().empty else 'N/A'

            col_dt1, col_dt2, col_dt3, col_dt4 = st.columns(4)
            col_dt1.metric("💰 Total Comisión", f"${total_tecnico:,.2f}")
            col_dt2.metric("📋 Servicios", f"{servicios_tecnico:,}")
            col_dt3.metric("📊 Promedio/Servicio", f"${promedio_tecnico:,.2f}")
            col_dt4.metric("📍 Plazas", f"{plazas_tecnico}")

            st.write("<br>", unsafe_allow_html=True)

            # Desglose por concepto del técnico
            st.markdown(f"##### 📊 Desglose por Concepto - {tecnico_sel}")
            conceptos_tec = {}
            for col in cols_importes:
                if col in df_tecnico.columns:
                    conceptos_tec[col] = df_tecnico[col].sum()

            conceptos_tec_df = pd.DataFrame({
                'CONCEPTO': [
                    'Transporte', 'BAU', 'BAE', 'Insumos', 'Éxito Bimbo', 'No Éxito Bimbo',
                    'Toshiba Dom/Inhábil', 'MexiPay TPV', 'MexiPay Insumos',
                    'Kushky TPV', 'Kushky Insumos', 'Teleperformance'
                ],
                'MONTO': [
                    conceptos_tec.get('IMPORTE_TRANSPORTE', 0),
                    conceptos_tec.get('IMPORTE_BAU', 0),
                    conceptos_tec.get('IMPORTE_BAE', 0),
                    conceptos_tec.get('IMPORTE_POR_INSUMOS', 0),
                    conceptos_tec.get('IMPORTE_POR_EXITO_BIMBO', 0),
                    conceptos_tec.get('IMPORTE_POR_NO_EXITO_BIMBO', 0),
                    conceptos_tec.get('IMPORTE_TOSHIBA_DOMINGO_INHABIL', 0),
                    conceptos_tec.get('IMPORTE_MEXIPAY_TPV', 0),
                    conceptos_tec.get('IMPORTE_MEXIPAY_INSUMOS', 0),
                    conceptos_tec.get('IMPORTE_KUSHKY_TPV', 0),
                    conceptos_tec.get('IMPORTE_KUSHKY_INSUMOS', 0),
                    conceptos_tec.get('IMPORTE_TELEPERFORMANCE', 0)
                ]
            })
            conceptos_tec_df = conceptos_tec_df[conceptos_tec_df['MONTO'] > 0].sort_values('MONTO', ascending=False)

            if not conceptos_tec_df.empty:
                col_dt_left, col_dt_right = st.columns([1, 1.5])

                with col_dt_left:
                    fig_tec_pie = px.pie(conceptos_tec_df, values='MONTO', names='CONCEPTO', hole=0.4,
                                         color_discrete_sequence=px.colors.sequential.RdBu)
                    fig_tec_pie.update_layout(
                        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                        font=dict(color="white", size=13, family="Arial Black"),
                        margin=dict(l=0, r=0, t=20, b=0)
                    )
                    fig_tec_pie.update_traces(textposition='inside', textinfo='percent+label',
                                              textfont=dict(color='white', size=12, family='Arial Black'))
                    st.plotly_chart(fig_tec_pie, use_container_width=True)

                with col_dt_right:
                    # Tabla de conceptos
                    conceptos_tec_df['MONTO_FMT'] = conceptos_tec_df['MONTO'].apply(lambda x: f"${x:,.2f}")
                    conceptos_tec_df['PORCENTAJE'] = (conceptos_tec_df['MONTO'] / total_tecnico * 100).round(1)
                    st.dataframe(
                        conceptos_tec_df[['CONCEPTO', 'MONTO_FMT', 'PORCENTAJE']].rename(
                            columns={'MONTO_FMT': 'MONTO', 'PORCENTAJE': '% DEL TOTAL'}
                        ),
                        use_container_width=True, hide_index=True
                    )

            st.write("<br>", unsafe_allow_html=True)

            # Tabla detallada de servicios del técnico
            st.markdown(f"##### 📋 Servicios Detallados - {tecnico_sel}")

            cols_mostrar = [
                'CASO_NUEVO_BIMBO_ODT', 'FECHA_CONCLUSION_DEL_SERVICIO', 'PLAZA', 'COMERCIO',
                'TIPO_DE_SERVICIO', 'ESQUEMA', 'IMPORTE_TRANSPORTE', 'IMPORTE_BAU', 'IMPORTE_BAE',
                'IMPORTE_POR_INSUMOS', 'IMPORTE_POR_EXITO_BIMBO', 'IMPORTE_POR_NO_EXITO_BIMBO',
                'IMPORTE_TOSHIBA_DOMINGO_INHABIL', 'IMPORTE_MEXIPAY_TPV', 'IMPORTE_MEXIPAY_INSUMOS',
                'IMPORTE_KUSHKY_TPV', 'IMPORTE_KUSHKY_INSUMOS', 'IMPORTE_TELEPERFORMANCE', 'IMPORTE_TOTAL'
            ]

            # Filtrar solo columnas que existen
            cols_existen = [c for c in cols_mostrar if c in df_tecnico.columns]
            df_tecnico_show = df_tecnico[cols_existen].copy()

            # Formatear fechas
            if 'FECHA_CONCLUSION_DEL_SERVICIO' in df_tecnico_show.columns:
                df_tecnico_show['FECHA_CONCLUSION_DEL_SERVICIO'] = pd.to_datetime(
                    df_tecnico_show['FECHA_CONCLUSION_DEL_SERVICIO']
                ).dt.strftime('%d/%m/%Y')

            # Renombrar columnas para mostrar
            rename_map = {
                'CASO_NUEVO_BIMBO_ODT': 'CASO/ODT',
                'FECHA_CONCLUSION_DEL_SERVICIO': 'FECHA CIERRE',
                'TIPO_DE_SERVICIO': 'TIPO SERVICIO',
                'IMPORTE_TRANSPORTE': 'TRANSPORTE',
                'IMPORTE_BAU': 'BAU',
                'IMPORTE_BAE': 'BAE',
                'IMPORTE_POR_INSUMOS': 'INSUMOS',
                'IMPORTE_POR_EXITO_BIMBO': 'ÉXITO BIMBO',
                'IMPORTE_POR_NO_EXITO_BIMBO': 'NO ÉXITO BIMBO',
                'IMPORTE_TOSHIBA_DOMINGO_INHABIL': 'TOSHIBA DOM/INH',
                'IMPORTE_MEXIPAY_TPV': 'MEXIPAY TPV',
                'IMPORTE_MEXIPAY_INSUMOS': 'MEXIPAY INS',
                'IMPORTE_KUSHKY_TPV': 'KUSHKY TPV',
                'IMPORTE_KUSHKY_INSUMOS': 'KUSHKY INS',
                'IMPORTE_TELEPERFORMANCE': 'TELEPERF.',
                'IMPORTE_TOTAL': 'TOTAL'
            }
            df_tecnico_show = df_tecnico_show.rename(columns={k: v for k, v in rename_map.items() if k in df_tecnico_show.columns})

            # Formatear columnas numéricas a enteros
            cols_numericas = ['TRANSPORTE', 'BAU', 'BAE', 'INSUMOS', 'ÉXITO BIMBO', 'NO ÉXITO BIMBO',
                              'TOSHIBA DOM/INH', 'MEXIPAY TPV', 'MEXIPAY INS', 'KUSHKY TPV', 'KUSHKY INS',
                              'TELEPERF.', 'TOTAL']
            for col in cols_numericas:
                if col in df_tecnico_show.columns:
                    df_tecnico_show[col] = df_tecnico_show[col].apply(lambda x: f'{int(float(x))}' if pd.notna(x) and str(x).replace('.','').replace('-','').isdigit() else x)
            st.dataframe(df_tecnico_show, use_container_width=True, hide_index=True)

            # Botón de descarga
            csv = df_tecnico_show.to_csv(index=False).encode('utf-8')
            st.download_button(
                label=f"📥 Descargar detalle de {tecnico_sel}",
                data=csv,
                file_name=f"comisiones_{tecnico_sel.replace(' ', '_')}_{mes_sel.replace(' ', '_')}.csv",
                mime='text/csv',
                use_container_width=True
            )

        st.divider()

        # ==========================================
        # 9B. TABLA RESUMEN GENERAL POR TÉCNICO
        # ==========================================
        st.markdown("### 📊 Tabla Resumen General por Técnico")

        resumen_tecnicos = df_com_filtrado.groupby('NOMBRE_TECNICOS').agg({
            'IMPORTE_TOTAL': 'sum',
            'CASO_NUEVO_BIMBO_ODT': 'count',
            'PLAZA': lambda x: ', '.join(sorted(x.unique())[:3]) + ('...' if len(x.unique()) > 3 else ''),
            'ESQUEMA': lambda x: x.mode().iloc[0] if not x.mode().empty else 'N/A'
        }).rename(columns={
            'CASO_NUEVO_BIMBO_ODT': 'SERVICIOS',
            'PLAZA': 'PLAZAS',
            'ESQUEMA': 'ESQUEMA PRINCIPAL'
        }).reset_index()

        resumen_tecnicos['PROMEDIO'] = (resumen_tecnicos['IMPORTE_TOTAL'] / resumen_tecnicos['SERVICIOS']).round(2)
        resumen_tecnicos = resumen_tecnicos.sort_values('IMPORTE_TOTAL', ascending=False)

        # Formatear para mostrar
        resumen_show = resumen_tecnicos.copy()
        resumen_show['IMPORTE_TOTAL'] = resumen_show['IMPORTE_TOTAL'].apply(lambda x: f"${x:,.2f}")
        resumen_show['PROMEDIO'] = resumen_show['PROMEDIO'].apply(lambda x: f"${x:,.2f}")
        resumen_show = resumen_show.rename(columns={
            'NOMBRE_TECNICOS': 'TÉCNICO',
            'IMPORTE_TOTAL': 'TOTAL COMISIÓN',
            'SERVICIOS': '# SERVICIOS',
            'PROMEDIO': 'PROM/SERVICIO'
        })

        st.dataframe(resumen_show, use_container_width=True, hide_index=True)

        # Descargar resumen
        csv_resumen = resumen_tecnicos.to_csv(index=False).encode('utf-8')
        st.download_button(
            label=f"📥 Descargar resumen completo ({mes_sel})",
            data=csv_resumen,
            file_name=f"resumen_comisiones_{mes_sel.replace(' ', '_')}.csv",
            mime='text/csv',
            use_container_width=True
        )


# =============================================================================
# =============================================================================
# PESTAÑA 3: PRODUCTIVIDADES (NUEVA)
# =============================================================================
# =============================================================================
with tab_productividad:

    # ==========================================
    # 4C. EXTRACCIÓN DE DATOS DE PRODUCTIVIDAD
    # ==========================================
    @st.cache_data(ttl=300)
    def cargar_datos_productividad(fecha_inicio, fecha_fin):
        try:
            conn = pyodbc.connect(conn_str)
            query = """
                SELECT 
                    NOMBRE_TECNICOS, FECHA_CONCLUSION_DEL_SERVICIO,
                    PLAZA, GERENTE, SUPERVISOR, ESQUEMA, PROCESO
                FROM COMISIONES
                WHERE FECHA_CONCLUSION_DEL_SERVICIO >= ? 
                  AND FECHA_CONCLUSION_DEL_SERVICIO <= ?
            """
            df = pd.read_sql(query, conn, params=(fecha_inicio.strftime('%Y-%m-%d'), fecha_fin.strftime('%Y-%m-%d')))
            conn.close()
            return df
        except Exception as e:
            st.error(f"Error de base de datos (Productividad): {e}")
            return pd.DataFrame()

    # ==========================================
    # 5C. SELECTOR DE PERIODO (INTERVALO DE FECHAS)
    # ==========================================
    st.markdown("### 📅 Selecciona el Periodo de Productividad")

    col_p1, col_p2, col_p3, col_p4 = st.columns(4)

    hoy_p = ahora_mexico()
    fecha_inicio_p = col_p1.date_input("Fecha Inicio:", value=hoy_p.replace(day=1).date(), key="prod_fec_ini")
    fecha_fin_p = col_p2.date_input("Fecha Fin:", value=hoy_p.date(), key="prod_fec_fin")
    dias_habiles_p = col_p3.number_input("Días Hábiles (Promedio):", min_value=0.0, max_value=31.0, value=0.0, step=0.5, key="prod_dias")
    mostrar_solo_con_actividad = col_p4.checkbox("Solo técnicos con actividad", value=True, key="prod_activos")

    # Validar fechas
    if fecha_inicio_p > fecha_fin_p:
        st.error("❌ La fecha de inicio no puede ser mayor que la fecha fin.")
        st.stop()

    # Cargar datos del periodo
    df_prod = cargar_datos_productividad(fecha_inicio_p, fecha_fin_p)

    if df_prod.empty:
        st.warning(f"No hay datos de productividad para el periodo seleccionado (**{fecha_inicio_p}** al **{fecha_fin_p}**).")
    else:
        # ==========================================
        # PREPARACIÓN DE DATOS
        # ==========================================
        for col in ['GERENTE', 'SUPERVISOR', 'NOMBRE_TECNICOS', 'PLAZA', 'ESQUEMA', 'PROCESO']:
            df_prod[col] = df_prod[col].fillna('SIN ASIGNAR').astype(str).str.strip().str.upper()

        # ==========================================
        # FILTROS EN CASCADA (DINÁMICOS) + TÉCNICO
        # ==========================================
        with st.expander("⚙️ Filtros Avanzados de Productividad", expanded=False):
            fp1, fp2, fp3 = st.columns(3)

            gerentes_unicos_p = sorted(df_prod['GERENTE'].unique().tolist())
            filtro_gerente_p = fp1.multiselect("Filtrar por Gerente:", options=gerentes_unicos_p, key="p_filt_ger")
            df_temp_ger_p = df_prod[df_prod['GERENTE'].isin(filtro_gerente_p)] if filtro_gerente_p else df_prod

            supervisores_unicos_p = sorted(df_temp_ger_p['SUPERVISOR'].unique().tolist())
            filtro_supervisor_p = fp2.multiselect("Filtrar por Supervisor:", options=supervisores_unicos_p, key="p_filt_sup")
            df_temp_sup_p = df_temp_ger_p[df_temp_ger_p['SUPERVISOR'].isin(filtro_supervisor_p)] if filtro_supervisor_p else df_temp_ger_p

            plazas_unicas_p = sorted(df_temp_sup_p['PLAZA'].unique().tolist())
            filtro_plaza_p = fp3.multiselect("Filtrar por Plaza:", options=plazas_unicas_p, key="p_filt_plz")
            df_temp_plz_p = df_temp_sup_p[df_temp_sup_p['PLAZA'].isin(filtro_plaza_p)] if filtro_plaza_p else df_temp_sup_p

            fp4, fp5, fp6 = st.columns(3)

            esquemas_unicos_p = sorted(df_temp_plz_p['ESQUEMA'].unique().tolist())
            filtro_esquema_p = fp4.multiselect("Filtrar por Esquema:", options=esquemas_unicos_p, key="p_filt_esq")
            df_temp_esq_p = df_temp_plz_p[df_temp_plz_p['ESQUEMA'].isin(filtro_esquema_p)] if filtro_esquema_p else df_temp_plz_p

            procesos_unicos_p = sorted(df_temp_esq_p['PROCESO'].unique().tolist())
            filtro_proceso_p = fp5.multiselect("Filtrar por Proceso:", options=procesos_unicos_p, key="p_filt_proc")
            df_temp_proc_p = df_temp_esq_p[df_temp_esq_p['PROCESO'].isin(filtro_proceso_p)] if filtro_proceso_p else df_temp_esq_p

            tecnicos_unicos_p = sorted(df_temp_proc_p['NOMBRE_TECNICOS'].unique().tolist())
            filtro_tecnico_p = fp6.multiselect("Filtrar por Técnico:", options=tecnicos_unicos_p, key="p_filt_tec")

        # Aplicar todos los filtros
        df_prod_filtrado = df_prod.copy()
        if filtro_gerente_p:
            df_prod_filtrado = df_prod_filtrado[df_prod_filtrado['GERENTE'].isin(filtro_gerente_p)]
        if filtro_supervisor_p:
            df_prod_filtrado = df_prod_filtrado[df_prod_filtrado['SUPERVISOR'].isin(filtro_supervisor_p)]
        if filtro_plaza_p:
            df_prod_filtrado = df_prod_filtrado[df_prod_filtrado['PLAZA'].isin(filtro_plaza_p)]
        if filtro_esquema_p:
            df_prod_filtrado = df_prod_filtrado[df_prod_filtrado['ESQUEMA'].isin(filtro_esquema_p)]
        if filtro_proceso_p:
            df_prod_filtrado = df_prod_filtrado[df_prod_filtrado['PROCESO'].isin(filtro_proceso_p)]
        if filtro_tecnico_p:
            df_prod_filtrado = df_prod_filtrado[df_prod_filtrado['NOMBRE_TECNICOS'].isin(filtro_tecnico_p)]

        # ==========================================
        # EXPLICACIÓN DEL CÁLCULO
        # ==========================================
        with st.expander("ℹ️ ¿Cómo se calcula la Productividad?", expanded=False):
            st.markdown("""
            **Método de cálculo actual:**
            - Cada fila en la tabla **COMISIONES** representa **1 servicio cerrado** por ese técnico.
            - Si un técnico tiene 3 filas con la misma fecha, significa que cerró **3 servicios ese día**.
            - **Total del Periodo**: Suma de todos los servicios cerrados en el rango de fechas seleccionado.
            - **Promedio Diario**: Total del Periodo ÷ Días Hábiles configurados (default: 23).  
              *Nota: Este divisor es configurable arriba. No usa los días realmente trabajados.*
            - **Días Trabajados**: Cantidad de días distintos en los que el técnico cerró al menos 1 servicio.
            - **Semáforo por día**:
                - 🔴 **Bajo**: Lun-Vie ≤2 servicios | Sábado = 0
                - 🟡 **Regular**: Lun-Vie = 3 servicios | Sábado = 1
                - 🟢 **Bueno**: Lun-Vie ≥4 servicios | Sábado ≥2
                - ⚫ **Domingo**: Actividad registrada (no evaluado como hábil)
            """)

        # ==========================================
        # GENERAR COLUMNAS DE DÍAS DEL PERIODO
        # ==========================================
        fechas_periodo = pd.date_range(start=fecha_inicio_p, end=fecha_fin_p, freq='D')
        day_names_es = {'Mon':'Lun', 'Tue':'Mar', 'Wed':'Mie', 'Thu':'Jue', 'Fri':'Vie', 'Sat':'Sab', 'Sun':'Dom'}

        # Detectar si el periodo cruza meses para incluir mes en la etiqueta
        incluir_mes = (fecha_inicio_p.month != fecha_fin_p.month) or (fecha_inicio_p.year != fecha_fin_p.year)

        day_cols = []
        day_to_col_map = {}
        day_to_weekday = {}
        fecha_key_to_col = {}

        # Días festivos fijos
        dias_festivos = {'01-01', '05-01', '09-16', '11-20', '12-25'}

        for fecha in fechas_periodo:
            day_name_en = fecha.strftime('%a')
            day_name = day_names_es.get(day_name_en, day_name_en)
            if incluir_mes:
                col_name = f"{day_name} {fecha.day:02d}/{fecha.month:02d}"
                key = fecha.strftime('%Y-%m-%d')
            else:
                col_name = f"{day_name} {fecha.day:02d}"
                key = fecha.strftime('%m-%d')

            day_cols.append(col_name)
            day_to_col_map[fecha.day] = col_name
            es_festivo = fecha.strftime('%m-%d') in dias_festivos
            day_to_weekday[col_name] = 6 if es_festivo else fecha.weekday()
            fecha_key_to_col[key] = col_name

        # ==========================================
        # PIVOT: TÉCNICOS VS DÍAS
        # ==========================================
        if incluir_mes:
            df_prod_filtrado['Fecha_Key'] = pd.to_datetime(df_prod_filtrado['FECHA_CONCLUSION_DEL_SERVICIO']).dt.strftime('%Y-%m-%d')
        else:
            df_prod_filtrado['Fecha_Key'] = pd.to_datetime(df_prod_filtrado['FECHA_CONCLUSION_DEL_SERVICIO']).dt.strftime('%m-%d')

        df_prod_filtrado['Dia_Col'] = df_prod_filtrado['Fecha_Key'].map(fecha_key_to_col)

        # Eliminar filas que no mapean a ningún día del periodo (por seguridad)
        df_prod_filtrado = df_prod_filtrado.dropna(subset=['Dia_Col'])

        if df_prod_filtrado.empty:
            st.info("No hay servicios en el periodo seleccionado después de aplicar filtros.")
        else:
            pivot = pd.pivot_table(
                df_prod_filtrado,
                values='FECHA_CONCLUSION_DEL_SERVICIO',
                index='NOMBRE_TECNICOS',
                columns='Dia_Col',
                aggfunc='count',
                fill_value=0
            )

            # Asegurar todas las columnas de días existan
            for col in day_cols:
                if col not in pivot.columns:
                    pivot[col] = 0
            pivot = pivot[day_cols]

            # Totales y métricas (formatear como enteros)
            pivot['TOTAL_PERIODO'] = pivot[day_cols].sum(axis=1).astype(int)
            pivot['DIAS_TRABAJADOS'] = (pivot[day_cols] > 0).sum(axis=1).astype(int)
            if dias_habiles_p > 0:
                pivot['PROMEDIO_DIARIO'] = (pivot['TOTAL_PERIODO'] / dias_habiles_p).round(2)
            else:
                pivot['PROMEDIO_DIARIO'] = 0.0

            # Reset index
            pivot = pivot.reset_index()
            pivot.rename(columns={'NOMBRE_TECNICOS': 'TÉCNICO'}, inplace=True)

            # Agregar metadatos del técnico
            meta_cols = ['GERENTE', 'SUPERVISOR', 'PLAZA', 'ESQUEMA', 'PROCESO']
            meta_df = df_prod_filtrado.groupby('NOMBRE_TECNICOS')[meta_cols].first().reset_index()
            meta_df['NOMBRE_TECNICOS'] = meta_df['NOMBRE_TECNICOS'].astype(str).str.strip().str.upper()
            pivot['TÉCNICO'] = pivot['TÉCNICO'].astype(str).str.strip().str.upper()
            pivot = pivot.merge(meta_df, left_on='TÉCNICO', right_on='NOMBRE_TECNICOS', how='left')
            pivot.drop(columns=['NOMBRE_TECNICOS'], inplace=True)
            for col in meta_cols:
                pivot[col] = pivot[col].fillna('SIN ASIGNAR')

            # Reordenar columnas
            front_cols = ['TÉCNICO', 'ESQUEMA', 'PLAZA', 'SUPERVISOR', 'GERENTE', 'PROMEDIO_DIARIO', 'DIAS_TRABAJADOS', 'TOTAL_PERIODO']
            pivot = pivot[front_cols + day_cols]

            # Ordenar de menor a mayor productividad
            pivot = pivot.sort_values('PROMEDIO_DIARIO', ascending=True).reset_index(drop=True)

            if mostrar_solo_con_actividad:
                pivot = pivot[pivot['TOTAL_PERIODO'] > 0]

            # ==========================================
            # FUNCIONES DE ESTILO (SEMAFORO)
            # ==========================================
            def color_semaforo(val, col_name):
                weekday = day_to_weekday.get(col_name, 0)

                if weekday == 6:  # Domingo
                    if val > 0:
                        return 'background-color: #4B5563; color: white;'
                    return ''
                elif weekday == 5:  # Sábado
                    if val == 0:
                        return 'background-color: #FFC7CE; color: #9C0006;'
                    elif val == 1:
                        return 'background-color: #FFEB9C; color: #9C5700;'
                    else:
                        return 'background-color: #C6EFCE; color: #006100;'
                else:  # Lunes-Viernes
                    if val <= 2:
                        return 'background-color: #FFC7CE; color: #9C0006;'
                    elif val == 3:
                        return 'background-color: #FFEB9C; color: #9C5700;'
                    else:
                        return 'background-color: #C6EFCE; color: #006100;'

            def color_promedio(val):
                if val < 3:
                    return 'background-color: #FFC7CE; color: #9C0006; font-weight: bold;'
                elif val < 4:
                    return 'background-color: #FFEB9C; color: #9C5700; font-weight: bold;'
                else:
                    return 'background-color: #C6EFCE; color: #006100; font-weight: bold;'

            def color_total(val):
                return 'font-weight: bold; background-color: rgba(255,255,255,0.15); color: white;'

            # ==========================================
            # ESTILOS EXCEL: applymap con INLINE completos
            # ==========================================
            def estilo_excel_celda(val, col_name):
                weekday = day_to_weekday.get(col_name, 0)
                if weekday == 6:  # Domingo/Festivo
                    return 'background-color: #dbeafe; color: #1e3a8a; font-weight: 700; font-size: 12px; border: 1px solid #93c5fd; min-width: 45px;'
                elif weekday == 5:  # Sábado
                    if val == 0:
                        return 'background-color: #fee2e2; color: #991b1b; font-weight: 700; font-size: 12px; border: 1px solid #fca5a5; min-width: 45px;'
                    elif val == 1:
                        return 'background-color: #fef3c7; color: #92400e; font-weight: 700; font-size: 12px; border: 1px solid #fcd34d; min-width: 45px;'
                    else:
                        return 'background-color: #dcfce7; color: #166534; font-weight: 700; font-size: 12px; border: 1px solid #86efac; min-width: 45px;'
                else:  # Lun-Vie
                    if val <= 2:
                        return 'background-color: #fee2e2; color: #991b1b; font-weight: 700; font-size: 12px; border: 1px solid #fca5a5; min-width: 45px;'
                    elif val == 3:
                        return 'background-color: #fef3c7; color: #92400e; font-weight: 700; font-size: 12px; border: 1px solid #fcd34d; min-width: 45px;'
                    else:
                        return 'background-color: #dcfce7; color: #166534; font-weight: 700; font-size: 12px; border: 1px solid #86efac; min-width: 45px;'

            def estilo_excel_promedio(val):
                if val < 3:
                    return 'background-color: #fee2e2; color: #991b1b; font-weight: 700; font-size: 12px; border: 1px solid #fca5a5; min-width: 45px;'
                elif val < 4:
                    return 'background-color: #fef3c7; color: #92400e; font-weight: 700; font-size: 12px; border: 1px solid #fcd34d; min-width: 45px;'
                else:
                    return 'background-color: #dcfce7; color: #166534; font-weight: 700; font-size: 12px; border: 1px solid #86efac; min-width: 45px;'

            def estilo_excel_total(val):
                return 'background-color: #f8fafc; color: #0f172a; font-weight: 700; font-size: 12px; border: 1px solid #cbd5e1; min-width: 80px;'

            def estilo_excel_texto(val):
                return 'background-color: #ffffff; color: #000000; font-weight: 600; font-size: 12px; border: 1px solid #e2e8f0; min-width: 120px;'

            # Aplicar estilos
            styled = pivot.style
            for col in ['TÉCNICO', 'ESQUEMA', 'PLAZA', 'SUPERVISOR', 'GERENTE']:
                if col in pivot.columns:
                    styled = styled.map(estilo_excel_texto, subset=[col])
            for col in day_cols:
                styled = styled.map(lambda x, c=col: estilo_excel_celda(x, c), subset=[col])
            styled = styled.map(estilo_excel_promedio, subset=['PROMEDIO_DIARIO'])
            styled = styled.map(estilo_excel_total, subset=['TOTAL_PERIODO'])
            styled = styled.map(estilo_excel_total, subset=['DIAS_TRABAJADOS'])

            # Formato numérico
            format_dict = {'PROMEDIO_DIARIO': '{:.2f}'}
            for col in day_cols:
                format_dict[col] = '{:.0f}'
            format_dict['TOTAL_PERIODO'] = '{:.0f}'
            format_dict['DIAS_TRABAJADOS'] = '{:.0f}'
            styled = styled.format(format_dict)

            # ==========================================
            # MOSTRAR TABLA CON SEMAFORO (VISTA GENERAL)
            # ==========================================
            st.markdown("### 📊 Tablero General de Productividad Diaria (Semáforo)")
            st.caption(f"🔴 Bajo (≤2) | 🟡 Regular (3) | 🟢 Bueno (≥4) | 🔵 Festivo/Domingo | Días Hábiles: {dias_habiles_p}")

            html_table = styled.to_html(index=False, escape=False)
            st.markdown(f'<div style="overflow: auto; background-color: #f8fafc; padding: 8px; max-height: 75vh; border: 1px solid #cbd5e1;">{html_table}</div>', unsafe_allow_html=True)

            # ==========================================
            # VISTA DETALLE POR TÉCNICO
            # ==========================================
            st.divider()
            st.markdown("### 🔍 Vista Detalle por Técnico")

            tecnicos_lista = sorted(pivot['TÉCNICO'].unique().tolist())
            tecnico_sel_detalle = st.selectbox("Selecciona un Técnico para ver su detalle individual:", [""] + tecnicos_lista, key="prod_detalle_tec")

            if tecnico_sel_detalle:
                df_tec_det = pivot[pivot['TÉCNICO'] == tecnico_sel_detalle].copy()

                if not df_tec_det.empty:
                    # KPIs del técnico
                    total_serv = int(df_tec_det['TOTAL_PERIODO'].iloc[0])
                    dias_trab = int(df_tec_det['DIAS_TRABAJADOS'].iloc[0])
                    prom_dia = float(df_tec_det['PROMEDIO_DIARIO'].iloc[0])
                    esquema_tec = str(df_tec_det['ESQUEMA'].iloc[0])
                    plaza_tec = str(df_tec_det['PLAZA'].iloc[0])
                    sup_tec = str(df_tec_det['SUPERVISOR'].iloc[0])
                    ger_tec = str(df_tec_det['GERENTE'].iloc[0])

                    col_d1, col_d2, col_d3, col_d4, col_d5, col_d6 = st.columns(6)
                    col_d1.metric("Total Servicios", f"{total_serv}")
                    col_d2.metric("Días Trabajados", f"{dias_trab}")
                    col_d3.metric("Promedio Diario", f"{prom_dia:.2f}")
                    col_d4.metric("Esquema", esquema_tec)
                    col_d5.metric("Plaza", plaza_tec)
                    col_d6.metric("Supervisor", sup_tec)

                    st.write("<br>", unsafe_allow_html=True)

                    # Tabla detalle del técnico (días en filas, más legible)
                    st.markdown(f"##### 📅 Calendario de Servicios - {tecnico_sel_detalle}")

                    dias_data = []
                    for col in day_cols:
                        val = int(df_tec_det[col].iloc[0])
                        partes = col.split()
                        dia_semana = partes[0]
                        dia_num_str = partes[1] if len(partes) > 1 else "00"

                        if val == 0:
                            eval_txt = "Sin actividad"
                        elif dia_semana == 'Dom':
                            eval_txt = "Con actividad"
                        elif dia_semana == 'Sab':
                            eval_txt = "Bueno" if val >= 2 else ("Regular" if val == 1 else "Bajo")
                        else:
                            eval_txt = "Bueno" if val >= 4 else ("Regular" if val == 3 else "Bajo")

                        dias_data.append({
                            'FECHA': col,
                            'SERVICIOS': val,
                            'EVALUACIÓN': eval_txt
                        })

                    df_dias_tec = pd.DataFrame(dias_data)

                    # Semáforo en la tabla detalle - estilo Excel
                    def color_detalle_excel(val):
                        if val >= 4:
                            return 'background-color: #dcfce7; color: #166534; font-weight: 700; font-size: 12px; border: 1px solid #86efac; min-width: 45px;'
                        elif val == 3:
                            return 'background-color: #fef3c7; color: #92400e; font-weight: 700; font-size: 12px; border: 1px solid #fcd34d; min-width: 45px;'
                        elif val > 0:
                            return 'background-color: #fee2e2; color: #991b1b; font-weight: 700; font-size: 12px; border: 1px solid #fca5a5; min-width: 45px;'
                        return 'background-color: #ffffff; color: #64748b; font-weight: 600; font-size: 12px; border: 1px solid #e2e8f0;'

                    def estilo_excel_texto_det(val):
                        return 'background-color: #ffffff; color: #000000; font-weight: 600; font-size: 12px; border: 1px solid #e2e8f0; min-width: 120px;'

                    styled_det = df_dias_tec.style
                    for col in df_dias_tec.columns:
                        if col != 'SERVICIOS':
                            styled_det = styled_det.map(estilo_excel_texto_det, subset=[col])
                    styled_det = styled_det.map(color_detalle_excel, subset=['SERVICIOS'])
                    styled_det = styled_det.format({'SERVICIOS': '{:.0f}'})

                    html_det = styled_det.to_html(index=False, escape=False)
                    st.markdown(f'<div style="overflow: auto; background-color: #f8fafc; padding: 8px; max-height: 60vh; border: 1px solid #cbd5e1;">{html_det}</div>', unsafe_allow_html=True)

                    # Gráfico de barras del técnico
                    st.markdown("##### 📈 Servicios por Día")
                    df_dias_graf = df_dias_tec[df_dias_tec['SERVICIOS'] > 0].copy()

                    if not df_dias_graf.empty:
                        fig_tec_dias = px.bar(
                            df_dias_graf, 
                            x='FECHA', y='SERVICIOS', 
                            color='SERVICIOS', 
                            color_continuous_scale='RdYlGn',
                            text='SERVICIOS'
                        )
                        fig_tec_dias.update_layout(
                            plot_bgcolor='rgba(0,0,0,0)', 
                            paper_bgcolor='rgba(0,0,0,0)',
                            font=dict(color="white", size=14, family="Arial Black"),
                            margin=dict(l=0, r=0, t=30, b=0),
                            xaxis_title="Fecha", 
                            yaxis_title="Servicios Cerrados"
                        )
                        fig_tec_dias.update_traces(
                            texttemplate='<b>%{text}</b>', 
                            textposition='outside',
                            textfont=dict(color='white', size=13)
                        )
                        st.plotly_chart(fig_tec_dias, use_container_width=True)
                    else:
                        st.info("Este técnico no tiene servicios en el periodo seleccionado.")

            # ==========================================
            # GRÁFICO TOP TÉCNICOS
            # ==========================================
            st.divider()
            st.markdown("##### 👷‍♂️ Top Técnicos por Volumen de Servicios")
            df_top_prod = pivot.sort_values('TOTAL_PERIODO', ascending=True).tail(15)
            fig_top_prod = px.bar(
                df_top_prod, x='TOTAL_PERIODO', y='TÉCNICO', orientation='h',
                color='PROMEDIO_DIARIO', color_continuous_scale='RdYlGn',
                text='TOTAL_PERIODO'
            )
            fig_top_prod.update_layout(
                plot_bgcolor='rgba(0,0,0,0)', 
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(color="white", size=14, family="Arial Black"),
                margin=dict(l=0, r=60, t=30, b=0),
                xaxis_title="Servicios Cerrados", 
                yaxis_title=""
            )
            fig_top_prod.update_traces(
                texttemplate='<b>%{text}</b>', 
                textposition='outside',
                textfont=dict(color='white', size=13)
            )
            fig_top_prod.update_xaxes(tickfont=dict(color='white'), title_font=dict(color='white'))
            fig_top_prod.update_yaxes(tickfont=dict(color='white'))
            st.plotly_chart(fig_top_prod, use_container_width=True)

            # ==========================================
            # DESCARGA DE PRODUCTIVIDAD
            # ==========================================
            st.divider()
            csv_prod = pivot.to_csv(index=False).encode('utf-8')
            st.download_button(
                label=f"📥 Descargar Productividad ({fecha_inicio_p} al {fecha_fin_p})",
                data=csv_prod,
                file_name=f"productividad_{fecha_inicio_p}_{fecha_fin_p}.csv",
                mime='text/csv',
                use_container_width=True
            )