# ==========================================
# ARCHIVO: 1_Operacion.py (ACTUALIZADO v15.3 - VIATICOS+RECARGAS UNIFICADOS)
# ==========================================
import pyodbc
import pandas as pd
from datetime import datetime, timedelta, timezone, date
import streamlit as st
import base64
import re
import io
import os
import difflib
from dotenv import load_dotenv


# ==========================================
# 1. CONFIGURACIÓN DE PÁGINA Y CONEXIÓN (AZURE)
# ==========================================
st.set_page_config(page_title="OMER - Viáticos", page_icon="🚐", layout="wide") 



# 💡 FORZAR ZONA HORARIA DE MÉXICO (UTC-6)
TZ_MEX = timezone(timedelta(hours=-6))

def ahora_mexico():
    return datetime.now(TZ_MEX)

def es_dia_festivo_mexico(dt):
    """Evalúa los días festivos oficiales de México (Ley Federal del Trabajo)"""
    mes = dt.month
    dia = dt.day
    dia_semana = dt.weekday()
    
    # Festivos fijos
    if (mes == 1 and dia == 1) or \
       (mes == 5 and dia == 1) or \
       (mes == 9 and dia == 16) or \
       (mes == 12 and dia == 25):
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
        [data-testid="stSidebar"] { background-color: #FFFFFF !important; }
        [data-testid="stSidebarNav"] span { color: #000000 !important; font-weight: bold; }
        [data-testid="stSidebarNav"] svg { fill: #000000 !important; }
        [data-testid="stSidebarNav"] a[aria-current="page"] { background-color: #E63946 !important; }
        [data-testid="stSidebarNav"] a[aria-current="page"] span { color: #FFFFFF !important; }
    </style>
""", unsafe_allow_html=True)
# ----------------------------------------------------------


# Leemos las contraseñas para la nube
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

def formatear_gerente(nombre):
    if not nombre: return nombre
    nombre_upper = str(nombre).upper()
    if "ARAUJO" in nombre_upper: return "CARLOS ARAUJO"
    if "SANCHEZ" in nombre_upper: return "LUIS SANCHEZ"
    return nombre_upper

estilo_html = f"""
<style>
header[data-testid="stHeader"] {{ display: none !important; visibility: hidden !important; }}
.stApp {{
    background-image: linear-gradient(rgba(10,15,30,0.85), rgba(10,15,30,0.85)), url("data:image/jpeg;base64,{logo_b64}");
    background-size: cover; background-position: center; background-repeat: no-repeat; background-attachment: fixed;
}}
.block-container {{ background: rgba(20,25,45,0.75) !important; padding: 2rem; padding-top: 1.5rem !important; border-radius: 12px; }}

/* ---> AQUÍ AGREGAMOS LAS MÉTRICAS EN BLANCO <--- */
[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {{ color: #FFFFFF !important; }}
[data-testid="stCaption"] {{ color: #FFFFFF !important; }}
.stMarkdown li, .stMarkdown ul {{ color: #FFFFFF !important; }}

h1, h2, h3, h4, h5, h6 {{ color: white !important; }}
p, label, span {{ color: #e5e7eb !important; }}
input, textarea, select {{ background-color: rgba(255,255,255,0.95) !important; color: black !important; border-radius: 8px !important; }}
.stButton > button, div[data-testid="stFormSubmitButton"] > button {{ background-color: #e11d48 !important; color: white !important; border-radius: 8px !important; border: none !important; font-weight: bold !important; transition: 0.2s ease; }}
.stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {{ background-color: #be123c !important; }}
.stButton > button:active, div[data-testid="stFormSubmitButton"] > button:active {{ background-color: #16a34a !important; color: white !important; }}
.firma-desarrollador {{ position: fixed; bottom: 12px; right: 18px; font-size: 12px; color: #f1f5f9; font-family: 'Courier New', monospace; font-weight: bold; background-color: rgba(0,0,0,0.6); padding: 6px 12px; border-radius: 6px; z-index: 999; }}
</style>
<div class='firma-desarrollador'>Desarrollado por: Ing. Jose Diego Fernandez Avila</div>
"""
st.markdown(estilo_html, unsafe_allow_html=True)

# ==============================================================================
# 🚀 2. ESCUDO DE PROTECCIÓN DE BASE DE DATOS (ÚLTIMOS 10 MINUTOS L-V)
# ==============================================================================
ahora = ahora_mexico()
es_lunes_a_viernes = ahora.weekday() < 5  

if es_lunes_a_viernes and ahora.minute >= 50:
    minutos_restantes = 60 - ahora.minute
    st.write("<br><br><br>", unsafe_allow_html=True)
    st.markdown("<h1 style='text-align: center; color: #e11d48 !important; font-size: 3rem;'>⏳ SISTEMA EN MANTENIMIENTO ⏳</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center; color: #f1f5f9;'>Sincronización automática de Base de Datos en progreso.</h3>", unsafe_allow_html=True)
    
    st.info("ℹ️ **¿Por qué veo esto?** El sistema bloquea las capturas de viáticos por seguridad durante los **últimos 10 minutos de cada hora** (de Lunes a Viernes). Esto evita errores mientras el servidor integra los nuevos folios de la operación.")
    
    st.markdown(f"<p style='text-align: center; font-size: 22px; color: #89F336; margin-top: 20px;'>✅ El sistema se desbloqueará automáticamente en <b>{minutos_restantes} minuto(s)</b>.</p>", unsafe_allow_html=True)
    
    if st.button("🔄 Actualizar e Intentar de Nuevo", use_container_width=True):
        st.rerun()
        
    st.stop()  

# ==========================================
# 3. CARGA DE CATÁLOGOS DESDE SQL (V15.1 - CACHÉ RENOMBRADO)
# ==========================================
@st.cache_data(ttl=600)
def cargar_catalogos_v15_1():
    tecnicos_por_plaza = {}
    todos_los_tecnicos = []
    usuarios_admin = {}
    tecnico_plaza_region = {}
    
    try:
        conn = pyodbc.connect(conn_str)
        
        df_op = pd.read_sql("""
            SELECT O.NOMBRE_TRABAJADOR, O.PLAZA, FS.REGION_OMER 
            FROM CATALOGO_PERSONAL_OPERATIVO O
            LEFT JOIN FIELD_SERVICE FS ON LTRIM(RTRIM(UPPER(O.PLAZA))) = LTRIM(RTRIM(UPPER(FS.PLAZA)))
            WHERE O.ESTATUS = 'ACTIVO'
        """, conn)
        
        for _, row in df_op.iterrows():
            plaza = str(row['PLAZA']).strip().upper() if pd.notna(row['PLAZA']) else ""
            tecnico = str(row['NOMBRE_TRABAJADOR']).strip() if pd.notna(row['NOMBRE_TRABAJADOR']) else ""
            region = str(row['REGION_OMER']).strip().upper() if pd.notna(row['REGION_OMER']) else ""
            
            if plaza and plaza != 'NONE' and tecnico and tecnico != 'NONE':
                if plaza not in tecnicos_por_plaza: 
                    tecnicos_por_plaza[plaza] = []
                tecnicos_por_plaza[plaza].append(tecnico)
                
                tecnico_plaza_region[tecnico] = {'plaza': plaza, 'region': region}
                
                if tecnico not in todos_los_tecnicos: 
                    todos_los_tecnicos.append(tecnico)
                    
        for p in tecnicos_por_plaza: 
            tecnicos_por_plaza[p].sort()
        todos_los_tecnicos.sort()

        df_adm = pd.read_sql("SELECT NOMBRE, PUESTO, JEFE_INMEDIATO, GERENTE_ASIGNADO, CONTRASEÑA_VIATICOS FROM CATALOGO_PERSONAL_ADMINISTRATIVO WHERE ESTATUS = 'ACTIVO'", conn)
        for _, row in df_adm.iterrows():
            puesto = str(row['PUESTO']).upper()
            nombre = str(row['NOMBRE']).strip()
            nombre_upper = nombre.upper()
            
            rol_asignado = 'SUPERVISOR'
            if 'GERENTE' in puesto:
                rol_asignado = 'GERENTE'
                
            if ("JUAN" in nombre_upper and "OSORIO" in nombre_upper) or \
               ("ARMANDO" in nombre_upper and "HUERTA" in nombre_upper):
                rol_asignado = 'GERENTE'

            if 'SUPERVISOR' in puesto or 'GERENTE' in puesto or rol_asignado == 'GERENTE':
                es_hibrido = True if (("JUAN" in nombre_upper and "OSORIO" in nombre_upper) or ("ARMANDO" in nombre_upper and "HUERTA" in nombre_upper)) else False
                
                usuarios_admin[nombre] = {
                    'rol': rol_asignado,
                    'jefe_inmediato': str(row['JEFE_INMEDIATO']).strip(),
                    'password': str(row['CONTRASEÑA_VIATICOS']).strip() if str(row['CONTRASEÑA_VIATICOS']) != 'None' else '1234',
                    'es_dual': es_hibrido
                }
        
        usuarios_admin["DANIEL HERNANDEZ"] = {'rol': 'DIRECTOR', 'jefe_inmediato': 'N/A', 'password': os.getenv("PASS_DIR_DANIEL"), 'es_dual': False}
        usuarios_admin["ALEJANDRA REYMUNDO"] = {'rol': 'DIRECTOR', 'jefe_inmediato': 'N/A', 'password': os.getenv("PASS_DIR_ALE"), 'es_dual': False}
        usuarios_admin["GERARDO SANCHEZ"] = {'rol': 'DIRECTOR', 'jefe_inmediato': 'N/A', 'password': os.getenv("PASS_DIR_GERA"), 'es_dual': False}
        
    except Exception as e:
        st.error(f"Error cargando Catálogos: {e}")
    finally:
        if 'conn' in locals(): conn.close()
        
    return tecnicos_por_plaza, todos_los_tecnicos, usuarios_admin, tecnico_plaza_region

tecnicos_por_plaza, lista_global_tecnicos, usuarios_dict, mapa_tecnico_ubicacion = cargar_catalogos_v15_1()

# ==============================================================
# 💡 4. MOTOR DINÁMICO DE ASIGNACIÓN DE CORTES
# ==============================================================
def obtener_siguiente_corte_bd(baseline=1):
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        hoy = ahora_mexico().strftime('%Y-%m-%d')
        cursor.execute("""
            SELECT ISNULL(MAX(CORTE), 0) FROM (
                SELECT CORTE FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE FECHA = ?
                UNION ALL
                SELECT CORTE FROM VIATICOS_PRE_AUTORIZADOS WHERE FECHA = ?
            ) AS T
        """, (hoy, hoy))
        max_corte = cursor.fetchone()[0]
        return max(baseline, max_corte) + 1
    except Exception:
        return baseline + 1
    finally:
        if 'conn' in locals(): conn.close()

def calcular_corte_dinamico():
    now = ahora_mexico()
    h = now.hour
    m = now.minute
    dia = now.weekday() 

    # 💡 LÓGICA V15: Si es festivo, crea cortes ilimitados como si fuera Domingo
    if es_dia_festivo_mexico(now):
        return obtener_siguiente_corte_bd(baseline=1)

    # CAMBIO 1: El reinicio (Corte 1) ahora empieza a las 20:31 en lugar de 20:41
    if (h == 20 and m >= 31) or (h >= 21) or (h <= 8):
        return 1

    if dia < 5:
        if 9 <= h <= 16: return h - 7  
        elif h == 17:
            # CAMBIO 2: Corte 10 hasta las 17:29, y a partir de las 17:30 pasa al Corte 11
            if m <= 29: return 10 
            else: return 11 
        # CAMBIO 3: El Corte 11 aplica de las 18:00 hasta las 20:30
        elif 18 <= h <= 19 or (h == 20 and m <= 30): return 11     
    elif dia == 5:
        if 9 <= h <= 12: return h - 7  
        # CAMBIO 4: Alineado el fin de semana para que también cierre a las 20:30
        elif 13 <= h <= 19 or (h == 20 and m <= 30): return obtener_siguiente_corte_bd(baseline=5)
    elif dia == 6:
        # CAMBIO 5: Alineado el domingo para que cierre a las 20:30
        if 9 <= h <= 19 or (h == 20 and m <= 30): return obtener_siguiente_corte_bd(baseline=1)
            
    return 1 

# ==========================================
# 5. MANEJO DE SESIÓN Y LOGIN
# ==========================================
if 'logged_in' not in st.session_state: st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.write("<br><br>", unsafe_allow_html=True)
    st.markdown("<h1 style='text-align: center; color: #38bdf8 !important;'>🔐 OMER SOLICITUD VIATICOS</h1>", unsafe_allow_html=True)
    st.divider()
    
    with st.container():
        rol_sel = st.selectbox("Puesto:", ["", "SUPERVISOR", "GERENTE", "DIRECTOR"])
        if rol_sel:
            lista = sorted([nom for nom, dat in usuarios_dict.items() if dat['rol'] == rol_sel or (rol_sel == 'SUPERVISOR' and dat.get('es_dual', False))])
            u_sel = st.selectbox("Nombre:", [""] + lista)
            pwd = st.text_input("Contraseña:", type="password")
            
            if st.button("INGRESAR AL SISTEMA", type="primary", use_container_width=True):
                if u_sel and pwd == usuarios_dict[u_sel]['password']:
                    st.session_state.logged_in = True
                    st.session_state.usuario_actual = u_sel
                    
                    if usuarios_dict[u_sel].get('es_dual', False) and rol_sel:
                        st.session_state.rol = rol_sel
                    else:
                        st.session_state.rol = usuarios_dict[u_sel]['rol']
                        
                    st.session_state.jefe = usuarios_dict[u_sel]['jefe_inmediato']
                    st.rerun()
                else: 
                    st.error("❌ Credenciales incorrectas.")

# ==========================================
# 6. PANTALLA PRINCIPAL
# ==========================================
else:
    col1, col2 = st.columns([4, 1])
    with col1:
        st.header("SISTEMA DE CORTE Y VIÁTICOS")
        st.caption(f"🛡️ **Rol:** {st.session_state.rol} | 👤 **Usuario:** {st.session_state.usuario_actual}")
    with col2:
        st.write("<br>", unsafe_allow_html=True)
        if st.button("🚪 Cerrar Sesión", use_container_width=True):
            st.session_state.logged_in = False
            st.rerun()
            
    st.divider()

    ahora_local = ahora_mexico()
    dia_semana = ahora_local.weekday()
    hora_actual = ahora_local.hour
    
    es_fin_de_semana = dia_semana >= 5 or es_dia_festivo_mexico(ahora_local)
    es_sabado_temprano = (dia_semana == 5 and hora_actual < 13) and not es_dia_festivo_mexico(ahora_local)
    es_fds_tarde = es_fin_de_semana and not es_sabado_temprano
    
    nombres_tabs = []
    if es_fin_de_semana:
        nombres_tabs.append("🌴 Fin de Semana / Día Inhábil")
    else:
        nombres_tabs.append("📝 Capturar Viático")
    
    nombres_tabs.append("📦 Carga Masiva")
    nombres_tabs.append("📱 Solicitud Recargas")
        
    if st.session_state.rol in ['GERENTE', 'DIRECTOR']:
        nombres_tabs.append("✅ Bandeja de Aprobaciones")
        nombres_tabs.append("📅 Histórico de Viáticos")
    elif st.session_state.rol == 'SUPERVISOR':
        nombres_tabs.append("📅 Histórico de Viáticos") 
        
    nombres_tabs.append("📊 Consulta Pendientes")
    
    if st.session_state.rol == 'SUPERVISOR':
        nombres_tabs.append("📋 Estatus de Mis Viáticos y Recargas")

    nombres_tabs.append("🔋 Vigencia Recargas")

    tabs = st.tabs(nombres_tabs)
    
    idx_tab = 0
    tab_captura = tabs[idx_tab]; idx_tab += 1
    tab_carga_masiva = tabs[idx_tab]; idx_tab += 1
    tab_recargas = tabs[idx_tab]; idx_tab += 1
    
    if st.session_state.rol in ['GERENTE', 'DIRECTOR']:
        tab_aprobacion = tabs[idx_tab]; idx_tab += 1
        tab_historico = tabs[idx_tab]; idx_tab += 1
    elif st.session_state.rol == 'SUPERVISOR':
        tab_aprobacion = None
        tab_historico = tabs[idx_tab]; idx_tab += 1
    else:
        tab_aprobacion = None
        tab_historico = None

    tab_consulta = tabs[idx_tab]; idx_tab += 1
    
    if st.session_state.rol == 'SUPERVISOR':
        tab_mis_viaticos = tabs[idx_tab]
        idx_tab += 1
    else:
        tab_mis_viaticos = None

    tab_vigencia = tabs[idx_tab]

    # ==============================================================
    # 💡 MOTOR CENTRAL DE CAPTURA (VIÁTICOS INDIVIDUAL)
    # ==============================================================
    def render_interfaz_captura(es_modo_fds):
        prefijo = "fds_" if es_modo_fds else "norm_"
        
        if f'{prefijo}odts_validas' not in st.session_state: st.session_state[f'{prefijo}odts_validas'] = []
        if f'{prefijo}errores_busqueda' not in st.session_state: st.session_state[f'{prefijo}errores_busqueda'] = []
        if f'{prefijo}msg_alerta' not in st.session_state: st.session_state[f'{prefijo}msg_alerta'] = None
        if f'{prefijo}tipo_alerta' not in st.session_state: st.session_state[f'{prefijo}tipo_alerta'] = None
            
        if st.session_state[f'{prefijo}msg_alerta']:
            if st.session_state[f'{prefijo}tipo_alerta'] == 'warning':
                st.warning(st.session_state[f'{prefijo}msg_alerta'])
            else:
                st.success(st.session_state[f'{prefijo}msg_alerta'])
            st.session_state[f'{prefijo}msg_alerta'] = None
            st.session_state[f'{prefijo}tipo_alerta'] = None

        # 💡 LÓGICA V15: El selector es SIEMPRE visible, igualando el proceso de lunes a domingo.
        if f'{prefijo}modo_actual' not in st.session_state: st.session_state[f'{prefijo}modo_actual'] = "Viático Individual"
        
        tipo_captura = st.radio("MODO DE CAPTURA:", ["Viático Individual", "Ruta Extendida / Proyecto BAU (Múltiples ODTs)"], horizontal=True, key=f"{prefijo}radio")
        es_ruta_extendida = (tipo_captura == "Ruta Extendida / Proyecto BAU (Múltiples ODTs)")
        es_multi = es_ruta_extendida
        
        if tipo_captura != st.session_state[f'{prefijo}modo_actual']:
            st.session_state[f'{prefijo}odts_validas'] = []
            st.session_state[f'{prefijo}errores_busqueda'] = []
            st.session_state[f'{prefijo}modo_actual'] = tipo_captura
            st.rerun()
            
        if es_modo_fds and not es_sabado_temprano:
            st.info("🌴 **Modo Fin de Semana / Día Inhábil:** El sistema generará un corte nuevo automáticamente para cada envío y agilizar su auditoría.")
        elif es_sabado_temprano:
            st.info("🌴 **MODO SÁBADO MAÑANA (Hasta 1:00 PM):** Captura con esquema tradicional. Después de la 1:00 PM el sistema generará cortes automáticos por solicitud.")

        st.subheader("🔎 Buscar Servicio(s)")
        with st.form(f"{prefijo}form_busqueda"):
            if not es_multi:
                f_in = st.text_input("FOLIO ÚNICO (ODT o CASO-BLMID):", key=f"{prefijo}fin_single")
            else:
                f_in = st.text_area("FOLIOS ÚNICOS (Pega las ODTs separadas por comas o saltos de línea):", height=100, key=f"{prefijo}fin_multi")
                
            btn_buscar = st.form_submit_button("🔍 Buscar en Base de Datos")
            
            if btn_buscar and f_in:
                if not es_multi: folios_crudos = [f_in.strip()]
                else: folios_crudos = [f.strip() for f in re.split(r',|\n', f_in) if f.strip()]
                
                folios = list(dict.fromkeys(folios_crudos))
                odts_encontradas = []
                errores = []
                
                try:
                    conn = pyodbc.connect(conn_str)
                    cursor = conn.cursor()
                    
                    for f_limpio in folios:
                        base_f = re.sub(r'-\d{1,2}$', '', f_limpio)
                        
                        cursor.execute("SELECT COUNT(*) FROM VIATICOS_PRE_AUTORIZADOS WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", (base_f, f"{base_f}-%%"))
                        if cursor.fetchone()[0] > 0:
                            if es_multi: errores.append(f"🛑 {base_f}: EN PROCESO DE AUTORIZACIÓN.")
                            else: errores.append("🛑 ESTÁ EN PROCESO DE AUTORIZACIÓN. NO PUEDES VIATICARLA.")
                            continue
                            
                        cursor.execute("SELECT COUNT(*) FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", (base_f, f"{base_f}-%%"))
                        veces = cursor.fetchone()[0]
                        
                        encontrado = False
                        for t, e in [('SOLICITUD_SERVICIOS_ATENDIDOS','ATENDIDO'),('SOLICITUD_SERVICIOS_PENDIENTES','PENDIENTE'),('SOLICITUD_SERVICIOS_CANCELADOS','CANCELADO')]:
                            cursor.execute(f"SELECT FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, PROCESO, VISITA, SUPERVISOR FROM {t} WHERE FOLIO_UNICO = ?", f_limpio)
                            row = cursor.fetchone()
                            if row:
                                odts_encontradas.append({'row': row, 'tabla': t, 'estatus': e, 'veces': veces, 'base_folio': base_f})
                                encontrado = True; break
                                
                        if not encontrado:
                            cursor.execute("SELECT FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, PROCESO, VISITA, SUPERVISOR, ESTATUS_DEL_SERVICIO FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE FOLIO_UNICO = ?", f_limpio)
                            row = cursor.fetchone()
                            if row: 
                                odts_encontradas.append({'row': row[:11], 'tabla': 'SOLICITUD_SERVICIOS_SUPERVISORES', 'estatus': row[11], 'veces': veces, 'base_folio': base_f})
                                encontrado = True
                                
                        if not encontrado: 
                            if es_multi: errores.append(f"❌ {base_f}: No se encontró en la base de datos.")
                            else: errores.append("❌ Folio no encontrado en la base de datos.")
                            
                except Exception as e: st.error(f"Error de conexión: {e}")
                finally: conn.close()
                
                st.session_state[f'{prefijo}odts_validas'] = odts_encontradas
                st.session_state[f'{prefijo}errores_busqueda'] = errores
                
        if st.session_state[f'{prefijo}errores_busqueda']:
            for err in st.session_state[f'{prefijo}errores_busqueda']: st.error(err)
            if es_multi: st.error("🛑 Tienes ODTs con errores o en proceso. DEBES CORREGIR LA LISTA Y VOLVER A BUSCAR PARA PODER CAPTURAR.")
            
        elif st.session_state[f'{prefijo}odts_validas']:
            validas = st.session_state[f'{prefijo}odts_validas']
            N = len(validas)
            
            if not es_multi:
                st.success(f"✅ ODT lista: **{validas[0]['base_folio']}** | Estatus: **{validas[0]['estatus']}** | Com: {validas[0]['row'][4]} | Plaza: {validas[0]['row'][6]} | Visita: {validas[0]['row'][9]}")
                if validas[0]['veces'] > 0: st.warning(f"⚠️ Esta ODT ya se solicitó el viático **{validas[0]['veces']} vez/veces**.")
            else:
                st.success(f"✅ **BATEA DE SOLICITUDES:** Se cargaron {N} ODTs válidas. El monto que captures se dividirá equitativamente entre las {N}.")
                for v in validas:
                    st.caption(f"📌 **{v['base_folio']}** | Estatus: **{v['estatus']}** | Com: {v['row'][4]} | Plz: {v['row'][6]} | Vis: {v['row'][9]} | Solicitudes previas: {v['veces']}")
            
            st.divider()
            
            c_cat, c_tra = st.columns(2)
            with c_cat:
                if es_ruta_extendida:
                    cat = st.selectbox("Categoría Especial (Pase Directo):", ["RUTA EXTENDIDA", "PROYECTO(BAU)"], key=f"{prefijo}cat")
                else:
                    opciones_cat = ["", "BAU", "BAE", "PROYECTO", "ENVIO DE APOYO", "GUARDIAS", "ESPECIAL", "OTRO"]
                    cat = st.selectbox("Categoría:", opciones_cat, key=f"{prefijo}cat")
                    
            with c_tra:
                tra = st.selectbox("Transporte:", ["", "TRANSPORTE", "AUTOMOVIL", "MOTOCICLETA", "TRANSPORTE/AUTOMOVIL"], key=f"{prefijo}tra")
                
            col_g, col_s, col_t = st.columns(3)
            with col_g:
                if st.session_state.rol == 'DIRECTOR':
                    ger_ui = st.selectbox("Gerente a cargo:", ["CARLOS ARAUJO", "LUIS SANCHEZ", "JUAN OSORIO", "ARMANDO HUERTA"], key=f"{prefijo}ger")
                elif st.session_state.rol == 'GERENTE':
                    ger_ui = formatear_gerente(st.session_state.usuario_actual)
                    st.text_input("Gerente a cargo:", value=ger_ui, disabled=True, key=f"{prefijo}ger")
                else: 
                    ger_ui = formatear_gerente(st.session_state.jefe)
                    st.text_input("Gerente a cargo:", value=ger_ui, disabled=True, key=f"{prefijo}ger")

            with col_s:
                if st.session_state.rol in ['GERENTE', 'DIRECTOR']:
                    sup_ui = st.selectbox("Supervisor a cargo:", sorted([n for n, d in usuarios_dict.items() if d['rol'] == 'SUPERVISOR' or d.get('es_dual', False)]), key=f"{prefijo}sup")
                else:
                    sup_ui = st.session_state.usuario_actual
                    st.text_input("Supervisor:", value=sup_ui, disabled=True, key=f"{prefijo}sup")
            
            with col_t:
                list_t = [""] + lista_global_tecnicos
                # 💡 V15.3: Técnico siempre en blanco, nunca precargado de la BD
                tec_final = st.selectbox("Técnico Asignado (Nacional):", list_t, index=0, key=f"{prefijo}tec")
            
            c_km, c_tu, c_tn = st.columns([2, 1, 1])
            km_v = c_km.number_input("Kilometraje (KM) Total del viaje:", min_value=0.0, value=None, step=0.5, format="%.2f", key=f"{prefijo}km")
            t_un = c_tu.selectbox("Traslado en:", ["", "HORAS", "DÍAS"], key=f"{prefijo}tun")
            t_nu = c_tn.number_input("Cantidad:", min_value=0.0, value=None, step=0.5, format="%.2f", key=f"{prefijo}tnu")

            st.markdown("##### 💵 Autorización de Viáticos (Monto Total a dividir)")
            
            if es_ruta_extendida or tra == "TRANSPORTE/AUTOMOVIL":
                v_activos = ["CAMION", "TAXI", "GASOLINA", "CASETAS", "COMIDA", "HOSPEDAJE", "RENTA_AUTOMOVIL"]
            elif tra == "TRANSPORTE": 
                v_activos = ["CAMION", "TAXI", "COMIDA", "HOSPEDAJE", "RENTA_AUTOMOVIL"]
            elif tra in ["AUTOMOVIL", "MOTOCICLETA"]: 
                v_activos = ["GASOLINA", "CASETAS", "COMIDA", "HOSPEDAJE"]
            else: 
                v_activos = []
                
            m_capturados, err_cero = {}, []
            if not tra and not es_ruta_extendida: 
                st.info("👆 Selecciona un método de Transporte para ver los conceptos.")
            else:
                cols = st.columns(3)
                for i, v in enumerate(v_activos):
                    with cols[i % 3]:
                        act = st.checkbox(v, key=f"{prefijo}chk_{v}")
                        m_i = st.number_input(f"$ {v}", min_value=0.0, value=None, step=50.0, key=f"{prefijo}n_{v}", disabled=not act)
                        # 💡 FIX V15.3: Protección contra None cuando el campo está vacío
                        if act and (m_i is None or m_i <= 0): err_cero.append(v)
                        m_capturados[v] = m_i if (act and m_i is not None) else 0.0

            st.markdown("##### 📝 Comentarios por ODT")
            comentarios_capturados = {}
            
            for v_item in validas:
                b_folio = v_item['base_folio']
                v_count = v_item['veces']
                
                # 💡 CAMBIO V15.4: Comentario obligatorio si es ATENDIDO o ya se viaticó
                if v_count > 0 or v_item['estatus'] == 'ATENDIDO':
                    if v_count > 0:
                        label = f"Comentario para {b_folio} ⚠️ (OBLIGATORIO - Ya se solicitó viático {v_count} veces)"
                    else:
                        label = f"Comentario para {b_folio} ⚠️ (OBLIGATORIO - Servicio ATENDIDO requiere justificación)"
                else:
                    label = f"Comentario para {b_folio} (Opcional)"
                    
                comentarios_capturados[b_folio] = st.text_input(label, key=f"{prefijo}coment_{b_folio}")
            
            st.write("<br>", unsafe_allow_html=True)

            if st.button("💾 ENVIAR / GUARDAR", type="primary", use_container_width=True, key=f"{prefijo}btn_guardar"):
                total_global = sum(m_capturados.values())
                faltan_comentarios = [v['base_folio'] for v in validas if (v['veces'] > 0 or v['estatus'] == 'ATENDIDO') and not comentarios_capturados[v['base_folio']].strip()]
                
                if cat == "" or tra == "" or t_un == "":
                    st.error("🛑 ERROR: Es OBLIGATORIO llenar Categoría, Transporte y Traslado.")
                elif tec_final == "":
                    st.error("🛑 ERROR: Debes seleccionar un TÉCNICO. No puede quedar en blanco.")
                elif t_nu is None or t_nu <= 0:
                    st.error("🛑 ERROR: La 'Cantidad' de horas o días NO puede ser 0.")
                elif km_v is None or km_v <= 0:
                    st.error("🛑 ERROR: El Kilometraje (KM) es OBLIGATORIO para todos los servicios y no puede ser 0.")
                elif err_cero: 
                    st.error(f"🛑 ERROR: Seleccionaste un concepto pero dejaste el monto en $0.00: {', '.join(err_cero)}")
                elif total_global <= 0:
                    st.error("🛑 ERROR: El total del viático es $0.00. No puedes enviar un viático vacío.")
                elif faltan_comentarios:
                    st.error(f"🛑 ERROR: Las siguientes ODTs son repetidas o son ATENDIDAS y DEBES escribir su justificación en el cuadro de comentario: {', '.join(faltan_comentarios)}")
                else:
                    total_por_odt = total_global / N
                    km_por_odt = km_v / N
                    tnu_por_odt = t_nu / N 
                    m_final_por_odt = {k: v / N for k, v in m_capturados.items()}
                    
                    procesar = True
                    monto_evaluacion = total_por_odt 
                    
                    if cat == "RUTA EXTENDIDA":
                        tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                        autoriza_final = st.session_state.usuario_actual if st.session_state.rol in ['GERENTE', 'DIRECTOR'] else None
                        msj_exito = f"✅ Guardado y pase directo a Finanzas. ({N} ODT(s), Total Global: ${total_global:,.2f})"
                        st.session_state[f'{prefijo}tipo_alerta'] = "success"
                        
                    elif monto_evaluacion <= 500:
                        tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                        autoriza_final = st.session_state.usuario_actual if st.session_state.rol in ['GERENTE', 'DIRECTOR'] else None
                        msj_exito = f"✅ Guardado y pase directo a Finanzas. ({N} ODT(s), Total Global: ${total_global:,.2f})"
                        st.session_state[f'{prefijo}tipo_alerta'] = "success"
                        
                    elif monto_evaluacion > 2000:
                        if st.session_state.rol == 'DIRECTOR':
                            tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                            autoriza_final = st.session_state.usuario_actual
                            msj_exito = f"✅ Guardado y Aprobado con éxito. ({N} ODT(s), Total Global: ${total_global:,.2f})"
                            st.session_state[f'{prefijo}tipo_alerta'] = "success"
                        else:
                            tabla_destino = "VIATICOS_PRE_AUTORIZADOS"
                            autoriza_final = 'REQUIERE VOBO DE DIRECTOR'
                            msj_exito = f"⏳ Guardado en la bandeja. ⚠️ AVÍSALE AL DIRECTOR para su VoBo. ({N} ODT(s), Total Global: ${total_global:,.2f})"
                            st.session_state[f'{prefijo}tipo_alerta'] = "warning"
                            
                    else:
                        if st.session_state.rol in ['GERENTE', 'DIRECTOR']:
                            tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                            autoriza_final = st.session_state.usuario_actual
                            msj_exito = f"✅ Guardado y Aprobado con éxito. ({N} ODT(s), Total Global: ${total_global:,.2f})"
                            st.session_state[f'{prefijo}tipo_alerta'] = "success"
                        else:
                            tabla_destino = "VIATICOS_PRE_AUTORIZADOS"
                            autoriza_final = 'REQUIERE VOBO DE GERENTE'
                            msj_exito = f"⏳ Guardado en la bandeja. ⚠️ AVÍSALE A TU GERENTE para su VoBo. ({N} ODT(s), Total Global: ${total_global:,.2f})"
                            st.session_state[f'{prefijo}tipo_alerta'] = "warning"

                    if procesar:
                        try:
                            conn = pyodbc.connect(conn_str)
                            cursor = conn.cursor()
                            
                            corte_aplicar = calcular_corte_dinamico()
                            hoy_mexico_str = ahora_mexico().strftime('%Y-%m-%d')
                            
                            for v_item in validas:
                                row_db = v_item['row']
                                v_count = v_item['veces']
                                b_folio = v_item['base_folio']
                                t_origen = v_item['tabla']
                                est_origen = v_item['estatus']
                                
                                f_ins = b_folio if v_count == 0 else f"{b_folio}-{v_count}"
                                coment_individual = comentarios_capturados[b_folio]
                                
                                sql = f"""INSERT INTO {tabla_destino} (FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, PROCESO, VISITA, ESTATUS_DEL_SERVICIO, CORTE, FECHA, CATEGORIA, TRANSPORTE, KM, CAMION, TAXI, GASOLINA, CASETAS, COMIDA, HOSPEDAJE, RENTA_AUTOMOVIL, TIEMPO_TRASLADO, COMENTARIOS, TOTAL, GERENTE, SOLICITUD_REALIZADA, SUPERVISOR, NUMERO_DE_VECES_VIATICADO, AUTORIZA) 
                                         VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
                                cursor.execute(sql, (f_ins, row_db[1], row_db[2], tec_final, row_db[4], row_db[5], row_db[6], row_db[7], row_db[8], row_db[9], est_origen, corte_aplicar, hoy_mexico_str, cat, tra, km_por_odt, m_final_por_odt.get('CAMION',0), m_final_por_odt.get('TAXI',0), m_final_por_odt.get('GASOLINA',0), m_final_por_odt.get('CASETAS',0), m_final_por_odt.get('COMIDA',0), m_final_por_odt.get('HOSPEDAJE',0), m_final_por_odt.get('RENTA_AUTOMOVIL',0), f"{tnu_por_odt:.2f} {t_un}", coment_individual, total_por_odt, ger_ui, 1, sup_ui, v_count + 1, autoriza_final))

                                if v_count > 0: 
                                    cursor.execute(f"UPDATE {tabla_destino} SET NUMERO_DE_VECES_VIATICADO = ? WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", (v_count+1, b_folio, f"{b_folio}-%%"))
                                    if tabla_destino == "VIATICOS_PRE_AUTORIZADOS":
                                        cursor.execute("UPDATE SOLICITUD_SERVICIOS_SUPERVISORES SET NUMERO_DE_VECES_VIATICADO = ? WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", (v_count+1, b_folio, f"{b_folio}-%%"))
                                    cursor.execute("UPDATE VIATICOS_FINAL SET NUMERO_DE_VECES_VIATICADO = ? WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", (v_count+1, b_folio, f"{b_folio}-%%"))
                                
                                if tabla_destino == "SOLICITUD_SERVICIOS_SUPERVISORES" and t_origen != 'SOLICITUD_SERVICIOS_SUPERVISORES': 
                                    cursor.execute(f"DELETE FROM {t_origen} WHERE FOLIO_UNICO = ?", row_db[0])
                            
                            conn.commit()
                            st.session_state[f'{prefijo}msg_alerta'] = msj_exito
                            st.session_state[f'{prefijo}odts_validas'] = []
                            st.session_state[f'{prefijo}errores_busqueda'] = []
                            st.rerun()
                            
                        except Exception as e: 
                            st.error(f"Error al procesar: {e}")
                        finally: 
                            if 'conn' in locals(): conn.close()


    # ==============================================================
    # 💡 MÓDULO CARGA MASIVA v9 - ERRORES AGRUPADOS Y REGLAS EXPLICITAS
    # ==============================================================
    def render_carga_masiva():
        st.subheader("📦 Carga Masiva de Viáticos")
        
        st.info("""
        💡 **GUÍA DE CAPTURA:**
        * **Obligatorios para todos:** Categoría, Transporte, Técnico, Cantidad de Traslado y **Kilometraje (KM)**.
        * **Si viajas en Automóvil / Motocicleta:** NO debes capturar montos en Camión, Taxi ni Renta Auto.
        * **Si viajas en Transporte:** NO debes capturar montos en Gasolina ni Casetas.
        """)
        
        prefijo = "cm_"
        
        if f'{prefijo}odts_validas' not in st.session_state: st.session_state[f'{prefijo}odts_validas'] = []
        if f'{prefijo}errores_busqueda' not in st.session_state: st.session_state[f'{prefijo}errores_busqueda'] = []
        if f'{prefijo}msg_alerta' not in st.session_state: st.session_state[f'{prefijo}msg_alerta'] = None
        if f'{prefijo}tipo_alerta' not in st.session_state: st.session_state[f'{prefijo}tipo_alerta'] = None
        if f'{prefijo}odts_hash' not in st.session_state: st.session_state[f'{prefijo}odts_hash'] = ""
            
        if st.session_state[f'{prefijo}msg_alerta']:
            if st.session_state[f'{prefijo}tipo_alerta'] == 'warning': st.warning(st.session_state[f'{prefijo}msg_alerta'])
            elif st.session_state[f'{prefijo}tipo_alerta'] == 'success': st.success(st.session_state[f'{prefijo}msg_alerta'])
            else: st.error(st.session_state[f'{prefijo}msg_alerta'])
            st.session_state[f'{prefijo}msg_alerta'] = None
            st.session_state[f'{prefijo}tipo_alerta'] = None

        st.markdown("#### 🔎 Paso 1: Cargar Folios")
        with st.form(f"{prefijo}form_busqueda"):
            f_in = st.text_area("FOLIOS ÚNICOS (separados por comas o saltos de línea):", height=80, key=f"{prefijo}fin")
            btn_buscar = st.form_submit_button("🔍 Buscar en Base de Datos")
            
            if btn_buscar and f_in:
                folios_crudos = [f.strip() for f in re.split(r',|\n', f_in) if f.strip()]
                folios = list(dict.fromkeys(folios_crudos))
                odts_encontradas, errores = [], []
                
                try:
                    conn = pyodbc.connect(conn_str)
                    cursor = conn.cursor()
                    for f_limpio in folios:
                        base_f = re.sub(r'-\d{1,2}$', '', f_limpio)
                        
                        cursor.execute("SELECT COUNT(*) FROM VIATICOS_PRE_AUTORIZADOS WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", (base_f, f"{base_f}-%%"))
                        if cursor.fetchone()[0] > 0:
                            errores.append(f"🛑 {base_f}: EN PROCESO DE AUTORIZACIÓN.")
                            continue
                        
                        cursor.execute("SELECT COUNT(*) FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", (base_f, f"{base_f}-%%"))
                        veces = cursor.fetchone()[0]
                        
                        encontrado = False
                        for t, e in [('SOLICITUD_SERVICIOS_ATENDIDOS','ATENDIDO'),('SOLICITUD_SERVICIOS_PENDIENTES','PENDIENTE'),('SOLICITUD_SERVICIOS_CANCELADOS','CANCELADO')]:
                            cursor.execute(f"SELECT FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, PROCESO, VISITA, SUPERVISOR FROM {t} WHERE FOLIO_UNICO = ?", f_limpio)
                            row = cursor.fetchone()
                            if row:
                                odts_encontradas.append({'row': row, 'tabla': t, 'estatus': e, 'veces': veces, 'base_folio': base_f})
                                encontrado = True; break
                        
                        if not encontrado:
                            cursor.execute("SELECT FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, PROCESO, VISITA, SUPERVISOR, ESTATUS_DEL_SERVICIO FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE FOLIO_UNICO = ?", f_limpio)
                            row = cursor.fetchone()
                            if row:
                                odts_encontradas.append({'row': row[:11], 'tabla': 'SOLICITUD_SERVICIOS_SUPERVISORES', 'estatus': row[11], 'veces': veces, 'base_folio': base_f})
                                encontrado = True
                        
                        if not encontrado: errores.append(f"❌ {base_f}: No encontrado.")
                except Exception as e: st.error(f"Error: {e}")
                finally:
                    if 'conn' in locals(): conn.close()
                
                st.session_state[f'{prefijo}odts_validas'] = odts_encontradas
                st.session_state[f'{prefijo}errores_busqueda'] = errores

        if st.session_state[f'{prefijo}errores_busqueda']:
            for err in st.session_state[f'{prefijo}errores_busqueda']: st.error(err)
            st.error("🛑 Corrige los folios y vuelve a buscar.")

        elif st.session_state[f'{prefijo}odts_validas']:
            validas = st.session_state[f'{prefijo}odts_validas']
            N = len(validas)
            st.success(f"✅ **{N} ODT(s)** listas para capturar.")
            st.divider()
            
            st.markdown("#### ⚙️ Responsables del Lote")
            c1, c2 = st.columns(2)
            with c1:
                if st.session_state.rol == 'DIRECTOR':
                    ger_global = st.selectbox("Gerente:", ["CARLOS ARAUJO", "LUIS SANCHEZ", "JUAN OSORIO", "ARMANDO HUERTA"], key=f"{prefijo}ger_g")
                elif st.session_state.rol == 'GERENTE':
                    ger_global = formatear_gerente(st.session_state.usuario_actual)
                    st.text_input("Gerente:", value=ger_global, disabled=True, key=f"{prefijo}ger_g")
                else:
                    ger_global = formatear_gerente(st.session_state.jefe)
                    st.text_input("Gerente:", value=ger_global, disabled=True, key=f"{prefijo}ger_g")
            with c2:
                if st.session_state.rol in ['GERENTE', 'DIRECTOR']:
                    sup_global = st.selectbox("Supervisor:", sorted([n for n, d in usuarios_dict.items() if d['rol'] == 'SUPERVISOR' or d.get('es_dual', False)]), key=f"{prefijo}sup_g")
                else:
                    sup_global = st.session_state.usuario_actual
                    st.text_input("Supervisor:", value=sup_global, disabled=True, key=f"{prefijo}sup_g")
            
            st.divider()
            
            # =================================================================
            # PASO 2: MENÚS DESPLEGABLES
            # =================================================================
            st.markdown("#### 🎯 Configuración Individual por ODT")
            st.caption("🏢 BAU/BAE/Guardias/Otro/Envío Apoyo = Técnicos de la plaza | 🌍 Proyecto/Especial = Técnicos nacionales")
            
            opciones_cat = ["", "BAU", "BAE", "PROYECTO", "ENVIO DE APOYO", "GUARDIAS", "ESPECIAL", "OTRO", "RUTA EXTENDIDA"]
            opciones_tra = ["", "TRANSPORTE", "AUTOMOVIL", "MOTOCICLETA", "TRANSPORTE/AUTOMOVIL"]
            
            cfg_cats = []
            cfg_tras = []
            cfg_tecs = []
            
            for i in range(0, N, 3):
                cols = st.columns(3)
                for j in range(3):
                    idx = i + j
                    if idx < N:
                        v = validas[idx]
                        r = v['row']
                        plaza_bd = str(r[6]).strip().upper() if pd.notna(r[6]) else ""
                        p_buscar = "OMER CDMX" if plaza_bd == "OMER CDMX ZC" else plaza_bd
                        tec_bd = r[3] if pd.notna(r[3]) else ""
                        
                        with cols[j]:
                            st.markdown(f"**{v['base_folio']}**")
                            st.caption(f"{str(r[4])[:20]} | {plaza_bd}")
                            if v['veces'] > 0:
                                st.caption(f"🔴 Ya viaticada {v['veces']} vez/veces")
                            
                            cat_sel = st.selectbox("Categoría", opciones_cat, key=f"{prefijo}cfg_cat_{idx}", label_visibility="collapsed")
                            cfg_cats.append(cat_sel)
                            
                            tra_sel = st.selectbox("Transporte", opciones_tra, key=f"{prefijo}cfg_tra_{idx}", label_visibility="collapsed")
                            cfg_tras.append(tra_sel)
                            
                            opts = lista_global_tecnicos
                            tec_idx = opts.index(tec_bd) if tec_bd in opts else 0
                            tec_sel = st.selectbox("Técnico", opts, index=tec_idx, key=f"{prefijo}cfg_tec_{idx}", label_visibility="collapsed")
                            cfg_tecs.append(tec_sel)
                            st.caption("🌍 Nacional")
            
            st.divider()
            
            # =================================================================
            # PASO 3: DATA EDITOR ESTABLE
            # =================================================================
            st.markdown("#### 💵 Captura de Montos por ODT")
            
            current_hash = "".join([v['base_folio'] for v in validas])
            
            if st.session_state[f'{prefijo}odts_hash'] != current_hash:
                data_rows = []
                for v in validas:
                    data_rows.append({
                        'ODT': v['base_folio'],
                        'CATEGORIA': '',
                        'TRANSPORTE': '',
                        'TECNICO': '',
                        'TRASLADO_U': 'HORAS',
                        'TRASLADO_Q': 0.0,
                        'KM': 0.0,
                        'CAMION': 0.0,
                        'TAXI': 0.0,
                        'GASOLINA': 0.0,
                        'CASETAS': 0.0,
                        'COMIDA': 0.0,
                        'HOSPEDAJE': 0.0,
                        'RENTA_AUTOMOVIL': 0.0,
                        'COMENTARIO': ''
                    })
                st.session_state[f'{prefijo}df_edit_montos'] = pd.DataFrame(data_rows)
                st.session_state[f'{prefijo}odts_hash'] = current_hash
            
            st.session_state[f'{prefijo}df_edit_montos']['CATEGORIA'] = cfg_cats
            st.session_state[f'{prefijo}df_edit_montos']['TRANSPORTE'] = cfg_tras
            st.session_state[f'{prefijo}df_edit_montos']['TECNICO'] = cfg_tecs
            
            column_config = {
                'ODT': st.column_config.TextColumn("ODT", disabled=True, width="small"),
                'CATEGORIA': st.column_config.TextColumn("Categoría", disabled=True, width="medium"),
                'TRANSPORTE': st.column_config.TextColumn("Transporte", disabled=True, width="medium"),
                'TECNICO': st.column_config.TextColumn("Técnico", disabled=True, width="medium"),
                'TRASLADO_U': st.column_config.SelectboxColumn("Unidad", options=["HORAS", "DÍAS"], width="small"),
                'TRASLADO_Q': st.column_config.NumberColumn("Cant. Traslado", min_value=0.0, step=0.5, format="%.1f", width="small"),
                'KM': st.column_config.NumberColumn("KM", min_value=0.0, step=0.5, format="%.1f", width="small"),
                'CAMION': st.column_config.NumberColumn("Camión", min_value=0.0, step=50.0, format="$%.2f", width="small"),
                'TAXI': st.column_config.NumberColumn("Taxi", min_value=0.0, step=50.0, format="$%.2f", width="small"),
                'GASOLINA': st.column_config.NumberColumn("Gasolina", min_value=0.0, step=50.0, format="$%.2f", width="small"),
                'CASETAS': st.column_config.NumberColumn("Casetas", min_value=0.0, step=50.0, format="$%.2f", width="small"),
                'COMIDA': st.column_config.NumberColumn("Comida", min_value=0.0, step=50.0, format="$%.2f", width="small"),
                'HOSPEDAJE': st.column_config.NumberColumn("Hospedaje", min_value=0.0, step=50.0, format="$%.2f", width="small"),
                'RENTA_AUTOMOVIL': st.column_config.NumberColumn("Renta Auto", min_value=0.0, step=50.0, format="$%.2f", width="small"),
                'COMENTARIO': st.column_config.TextColumn("Comentario", width="large")
            }
            
            df_editado = st.data_editor(
                st.session_state[f'{prefijo}df_edit_montos'],
                column_config=column_config,
                disabled=['ODT', 'CATEGORIA', 'TRANSPORTE', 'TECNICO'],
                use_container_width=True,
                hide_index=True,
                num_rows="fixed",
                key=f"{prefijo}grid"
            )
            
            st.divider()
            
            st.markdown("#### 📊 Resumen de Envío")
            
            cols_monto = ['CAMION', 'TAXI', 'GASOLINA', 'CASETAS', 'COMIDA', 'HOSPEDAJE', 'RENTA_AUTOMOVIL']
            df_resumen = df_editado.copy()
            df_resumen['TOTAL'] = df_resumen[cols_monto].sum(axis=1)
            
            def get_destino(row):
                if row['CATEGORIA'] == "RUTA EXTENDIDA": return "✅ Directo a Finanzas"
                if row['TOTAL'] <= 500: return "✅ Directo a Finanzas"
                if row['TOTAL'] > 2000:
                    if st.session_state.rol == 'DIRECTOR': return "✅ Aprob. Directa (Dir)"
                    return "🔒 Bandeja DIRECTOR"
                if st.session_state.rol in ['GERENTE', 'DIRECTOR']: return "✅ Aprob. Directa (Ger)"
                return "🔒 Bandeja GERENTE"
            
            df_resumen['DESTINO'] = df_resumen.apply(get_destino, axis=1)
            
            c_f, c_g, c_d = st.columns(3)
            finanzas_n = sum(df_resumen['DESTINO'].str.contains('✅'))
            gerente_n = sum(df_resumen['DESTINO'].str.contains('GERENTE'))
            director_n = sum(df_resumen['DESTINO'].str.contains('DIRECTOR'))
            c_f.metric("A Finanzas", finanzas_n)
            c_g.metric("A Bandeja Gerente", gerente_n)
            c_d.metric("A Bandeja Director", director_n)
            
            def color_resumen(row):
                val = row['DESTINO']
                if '✅' in val: return ['background-color: #dcfce7'] * len(row)
                elif 'DIRECTOR' in val: return ['background-color: #fee2e2'] * len(row)
                else: return ['background-color: #fef9c3'] * len(row)
            
            st.dataframe(
                df_resumen[['ODT', 'CATEGORIA', 'TRANSPORTE', 'TOTAL', 'DESTINO']].style.apply(color_resumen, axis=1),
                use_container_width=True, hide_index=True,
                column_config={"TOTAL": st.column_config.NumberColumn(format="$%.2f")}
            )
            
            st.divider()
            
            # =================================================================
            # PASO 4: EJECUCIÓN CON ERRORES AGRUPADOS POR ODT
            # =================================================================
            if st.button("🚀 ENVIAR TODO EL LOTE", type="primary", use_container_width=True):
                errores_envio_dict = {}
                filas_procesar = []
                
                for idx, row in df_editado.iterrows():
                    odt = validas[idx]['base_folio']
                    total_fila = sum(row[c] for c in cols_monto)
                    veces = validas[idx]['veces']
                    
                    cat = row['CATEGORIA']
                    tra = row['TRANSPORTE']
                    tec = row['TECNICO']
                    
                    errores_fila = []
                    
                    # Candados base
                    if cat == "": errores_fila.append("Falta Categoría")
                    if tra == "": errores_fila.append("Falta Transporte")
                    if tec == "": errores_fila.append("Falta Técnico")
                    if row['TRASLADO_Q'] <= 0: errores_fila.append("Cant. de Traslado en 0")
                    if row['KM'] <= 0: errores_fila.append("Faltan KM (Obligatorio para todos los transportes)")
                    if total_fila <= 0: errores_fila.append("El Total está en $0.00")
                    es_atendido = validas[idx]['estatus'] == 'ATENDIDO'
                    if (veces > 0 or es_atendido) and not row['COMENTARIO'].strip(): 
                        errores_fila.append("Falta Comentario (ODT repetida o ATENDIDO sin justificar)")
                    
                    # Candados de congruencia
                    if tra == "TRANSPORTE":
                        if row['GASOLINA'] > 0 or row['CASETAS'] > 0: 
                            errores_fila.append("Borrar montos de Gasolina/Casetas (Solo aplican en Auto/Moto)")
                    elif tra in ["AUTOMOVIL", "MOTOCICLETA"]:
                        if row['CAMION'] > 0 or row['TAXI'] > 0 or row['RENTA_AUTOMOVIL'] > 0: 
                            errores_fila.append("Borrar montos de Camión/Taxi/Renta Auto (Solo aplican en Transporte)")
                    
                    if errores_fila:
                        errores_envio_dict[odt] = errores_fila
                    else:
                        filas_procesar.append({
                            'idx': idx, 'odt': odt, 'total': total_fila, 'row_df': row,
                            'cat': cat, 'tra': tra, 'tec': tec, 'veces': veces, 'valida': validas[idx]
                        })
                
                if errores_envio_dict:
                    st.error("🛑 HAY ERRORES EN TU CAPTURA. Corrige las celdas de las siguientes ODTs antes de enviar:")
                    for odt_err, lista_err in errores_envio_dict.items():
                        st.warning(f"📌 **{odt_err}:** {', '.join(lista_err)}")
                    return
                
                try:
                    conn = pyodbc.connect(conn_str)
                    cursor = conn.cursor()
                    corte_aplicar = calcular_corte_dinamico()
                    hoy_str = ahora_mexico().strftime('%Y-%m-%d')
                    
                    exitos_f, exitos_g, exitos_d = [], [], []
                    
                    for item in filas_procesar:
                        odt = item['odt']
                        total = item['total']
                        row_df = item['row_df']
                        cat = item['cat']
                        tra = item['tra']
                        tec = item['tec']
                        v = item['valida']
                        row_db = v['row']
                        v_count = item['veces']
                        f_ins = odt if v_count == 0 else f"{odt}-{v_count}"
                        
                        if cat == "RUTA EXTENDIDA" or total <= 500:
                            tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                            autoriza_final = st.session_state.usuario_actual if st.session_state.rol in ['GERENTE', 'DIRECTOR'] else None
                            exitos_f.append(odt)
                        elif total > 2000:
                            if st.session_state.rol == 'DIRECTOR':
                                tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                                autoriza_final = st.session_state.usuario_actual
                                exitos_f.append(odt)
                            else:
                                tabla_destino = "VIATICOS_PRE_AUTORIZADOS"
                                autoriza_final = 'REQUIERE VOBO DE DIRECTOR'
                                exitos_d.append(odt)
                        else:
                            if st.session_state.rol in ['GERENTE', 'DIRECTOR']:
                                tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                                autoriza_final = st.session_state.usuario_actual
                                exitos_f.append(odt)
                            else:
                                tabla_destino = "VIATICOS_PRE_AUTORIZADOS"
                                autoriza_final = 'REQUIERE VOBO DE GERENTE'
                                exitos_g.append(odt)
                        
                        sql = f"""INSERT INTO {tabla_destino} 
                            (FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, PROCESO, VISITA, ESTATUS_DEL_SERVICIO, 
                             CORTE, FECHA, CATEGORIA, TRANSPORTE, KM, CAMION, TAXI, GASOLINA, CASETAS, COMIDA, HOSPEDAJE, RENTA_AUTOMOVIL, 
                             TIEMPO_TRASLADO, COMENTARIOS, TOTAL, GERENTE, SOLICITUD_REALIZADA, SUPERVISOR, NUMERO_DE_VECES_VIATICADO, AUTORIZA) 
                            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)"""
                        
                        cursor.execute(sql, (
                            f_ins, row_db[1], row_db[2], tec, row_db[4], row_db[5],
                            row_db[6], row_db[7], row_db[8], row_db[9], v['estatus'],
                            corte_aplicar, hoy_str, cat, tra,
                            row_df['KM'], row_df['CAMION'], row_df['TAXI'], row_df['GASOLINA'],
                            row_df['CASETAS'], row_df['COMIDA'], row_df['HOSPEDAJE'], row_df['RENTA_AUTOMOVIL'],
                            f"{row_df['TRASLADO_Q']:.2f} {row_df['TRASLADO_U']}",
                            row_df['COMENTARIO'], total, ger_global, 1, sup_global,
                            v_count + 1, autoriza_final
                        ))
                        
                        if v_count > 0:
                            for tbl in [tabla_destino, "SOLICITUD_SERVICIOS_SUPERVISORES", "VIATICOS_FINAL"]:
                                if tbl == "VIATICOS_PRE_AUTORIZADOS" and tabla_destino != "VIATICOS_PRE_AUTORIZADOS":
                                    continue
                                cursor.execute(f"UPDATE {tbl} SET NUMERO_DE_VECES_VIATICADO = ? WHERE FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?", 
                                             (v_count+1, odt, f"{odt}-%%"))
                        
                        if tabla_destino == "SOLICITUD_SERVICIOS_SUPERVISORES" and v['tabla'] != 'SOLICITUD_SERVICIOS_SUPERVISORES':
                            cursor.execute(f"DELETE FROM {v['tabla']} WHERE FOLIO_UNICO = ?", row_db[0])
                
                    conn.commit()
                    
                    msg_parts = []
                    if exitos_f: msg_parts.append(f"✅ {len(exitos_f)} a Finanzas")
                    if exitos_g: msg_parts.append(f"⏳ {len(exitos_g)} a Gerente")
                    if exitos_d: msg_parts.append(f"⏳ {len(exitos_d)} a Director")
                    
                    st.session_state[f'{prefijo}msg_alerta'] = " | ".join(msg_parts)
                    st.session_state[f'{prefijo}tipo_alerta'] = "success"
                    st.session_state[f'{prefijo}odts_validas'] = []
                    st.session_state[f'{prefijo}odts_hash'] = ""
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"❌ Error al procesar: {e}")
                finally:
                    if 'conn' in locals(): conn.close()


    # ==============================================================
    # 💡 MÓDULO SOLICITUD DE RECARGAS TELEFÓNICAS
    # ==============================================================
    def render_solicitud_recargas():
        st.subheader("📱 Solicitud de Recargas Telefónicas")
        st.write("Completa los datos para solicitar saldo telefónico. Finanzas autorizará el monto.")
        
        if 'rec_tecnico' not in st.session_state: st.session_state.rec_tecnico = ""
        if 'rec_compania' not in st.session_state: st.session_state.rec_compania = ""
        if 'rec_msg' not in st.session_state: st.session_state.rec_msg = None
        if 'rec_tipo_msg' not in st.session_state: st.session_state.rec_tipo_msg = None
            
        if st.session_state.rec_msg:
            if st.session_state.rec_tipo_msg == 'success': 
                st.success(st.session_state.rec_msg)
            elif st.session_state.rec_tipo_msg == 'warning': 
                st.warning(st.session_state.rec_msg)
            else: 
                st.error(st.session_state.rec_msg)
            st.session_state.rec_msg = None
            st.session_state.rec_tipo_msg = None
        
        tipo_recarga = st.radio("Perfil a recargar:", ["TÉCNICO", "SUPERVISOR"], horizontal=True)
        
        def on_tecnico_change():
            st.session_state.rec_tecnico = st.session_state.sel_tecnico
            
        if tipo_recarga == "TÉCNICO":
            lista_opciones = [""] + lista_global_tecnicos
        else:
            lista_opciones = [""] + sorted([n for n, d in usuarios_dict.items() if d['rol'] in ['SUPERVISOR', 'GERENTE']])
            
        tecnico_sel = st.selectbox("Nombre:", lista_opciones, key="sel_tecnico", on_change=on_tecnico_change)
        
        plaza_val = ""
        region_val = ""
        
        if tipo_recarga == "TÉCNICO" and tecnico_sel:
            if tecnico_sel in mapa_tecnico_ubicacion:
                plaza_val = mapa_tecnico_ubicacion[tecnico_sel]['plaza']
                region_val = mapa_tecnico_ubicacion[tecnico_sel]['region']
            else:
                for plaza, tecnicos in tecnicos_por_plaza.items():
                    if tecnico_sel in tecnicos:
                        plaza_val = plaza
                        for tec in tecnicos:
                            if tec in mapa_tecnico_ubicacion:
                                region_val = mapa_tecnico_ubicacion[tec]['region']
                                break
                        break
        
        col_p, col_r = st.columns(2)
        with col_p:
            if tipo_recarga == "SUPERVISOR":
                plaza_val = st.selectbox("Plaza:", [""] + sorted(list(tecnicos_por_plaza.keys())), key="rec_plaza_sup")
            else:
                st.markdown("**Plaza:**")
                st.info(plaza_val if plaza_val else "Selecciona un perfil...")
                
        with col_r:
            if tipo_recarga == "SUPERVISOR":
                regiones = sorted(list(set([d['region'] for d in mapa_tecnico_ubicacion.values() if d['region']])))
                region_val = st.selectbox("Región:", [""] + regiones, key="rec_region_sup")
            else:
                st.markdown("**Región:**")
                st.info(region_val if region_val else "Selecciona un perfil...")
        
        st.divider()
        
        col_num, col_comp, col_plan = st.columns([1, 1, 1])
        with col_num:
            numero_tel = st.text_input("Número Telefónico (10 dígitos):", max_chars=10, key="rec_numero")
        with col_comp:
            companias_oficiales = ["", "TELCEL", "MOVISTAR", "AT&T", "UNEFON", "VIRGIN MOBILE", "BAIT", "WEEX", "OUI MÓVIL", "MAZ TIEMPO", "FLASH MOBILE", "NEUS", "OTRO"]
            compania_sel = st.selectbox("Compañía:", companias_oficiales, key="rec_compania_select")

        with col_plan:
            tiene_plan = st.selectbox("¿Cuenta con Plan?:", ["", "SI", "NO"], key="rec_plan_select")

        compania_otro_val = ""
        if compania_sel == "OTRO":
            st.markdown("**Especifica la Compañía:**")
            compania_otro_val = st.text_input("Escribe la compañía (se convertirá a mayúsculas automáticamente):", key="rec_compania_otro_input")
            if compania_otro_val:
                compania_otro_val = compania_otro_val.upper()
                st.caption(f"✓ Se guardará como: **{compania_otro_val}**")

        # ==============================================================
        # 🛡️ PROTECCIÓN SILENCIOSA ANTI-ESPAÑOLIZACIÓN
        # ==============================================================
        def normalizar_compania(valor_bruto, otro_manual=""):
            """
            Si Streamlit o el navegador distorsionan el selectbox,
            esta función fuerza el valor correcto antes de guardar.
            No altera la UI, solo protege la base de datos.
            """
            if not valor_bruto or valor_bruto == "OTRO":
                return otro_manual.upper().strip() if otro_manual else "OTRO"

            # Diccionario de aliases conocidos (lo que distorsiona -> lo correcto)
            aliases = {
                "TELEFONO": "TELCEL",
                "TELEFONICA": "TELCEL",
                "TELCEL": "TELCEL",
                "MOVISTAR": "MOVISTAR",
                "ATT": "AT&T",
                "A T T": "AT&T",
                "AT Y T": "AT&T",
                "UNEFON": "UNEFON",
                "VIRGEN MOBILE": "VIRGIN MOBILE",
                "VIRGIN MOBIL": "VIRGIN MOBILE",
                "VIRGIN": "VIRGIN MOBILE",
                "BAIT": "BAIT",
                "WEEX": "WEEX",
                "OUI MOVIL": "OUI MÓVIL",
                "OUI MÓVIL": "OUI MÓVIL",
                "MAZ TIEMPO": "MAZ TIEMPO",
                "FLASH MOBILE": "FLASH MOBILE",
                "FLASH MOBIL": "FLASH MOBILE",
                "NEUS": "NEUS",
            }

            limpio = valor_bruto.upper().strip()

            # 1. Coincidencia exacta en aliases
            if limpio in aliases:
                return aliases[limpio]

            # 2. Coincidencia exacta en lista oficial
            if limpio in [c.upper() for c in companias_oficiales]:
                return limpio

            # 3. Si no, buscar la más parecida (difflib)
            from difflib import get_close_matches
            posibles = get_close_matches(limpio, list(aliases.keys()), n=1, cutoff=0.6)
            if posibles:
                return aliases[posibles[0]]

            # 4. Último recurso: devolver OTRO
            return "OTRO"

        # Aplicar la protección justo antes de usar el valor
        compania_final = normalizar_compania(compania_sel, compania_otro_val) if compania_sel else ""

        # (Opcional) Si quieres verificar que está funcionando, descomenta esta línea:
        # st.caption(f"🔒 Valor protegido a guardar: **{compania_final}**")
        
        comentario_obligatorio = False
        tiene_activo = False
        texto_placeholder = "Opcional..."
        
        if len(numero_tel) == 10 and numero_tel.isdigit():
            try:
                conn_val = pyodbc.connect(conn_str)
                cursor_val = conn_val.cursor()
                
                cursor_val.execute("SELECT COUNT(*) FROM RECARGAS WHERE NUMERO_TELEFONICO = ? AND ESTATUS_RECARGA = 'PENDIENTE'", (numero_tel,))
                if cursor_val.fetchone()[0] > 0:
                    st.error(f"🛑 BLOQUEADO: Ya existe una solicitud PENDIENTE para el número {numero_tel}. Finanzas debe auditarla primero.")
                    st.stop() 
                
                cursor_val.execute("SELECT COUNT(*) FROM RECARGAS WHERE NUMERO_TELEFONICO = ? AND ESTATUS_VIGENCIA = 'ACTIVO'", (numero_tel,))
                tiene_activo = cursor_val.fetchone()[0] > 0
                
                if tiene_activo:
                    st.warning(f"⚠️ ATENCIÓN: El número {numero_tel} ya tiene una recarga ACTIVA. Si pides otra, la justificación es obligatoria.")
                    comentario_obligatorio = True
                    texto_placeholder = "OBLIGATORIO: Justifica el porqué de tu recarga si sigue vigente."
                    
            except Exception as e: pass
            finally:
                if 'conn_val' in locals() and conn_val: conn_val.close()

        comentario_rec = st.text_area("Comentario / Justificación:", placeholder=texto_placeholder, height=100, key="rec_comentario_input")
        
        st.write("<br>", unsafe_allow_html=True)
        if st.button("📤 ENVIAR SOLICITUD DE RECARGA", type="primary", use_container_width=True):
            errores = []
            if not tecnico_sel: errores.append("Debes seleccionar un Nombre.")
            if not plaza_val: errores.append("El perfil seleccionado no tiene plaza asignada o no la has seleccionado.")
            if tipo_recarga == "SUPERVISOR" and not region_val: errores.append("Debes seleccionar la Región.")
            if not numero_tel or len(numero_tel) != 10 or not numero_tel.isdigit(): errores.append("El número telefónico debe tener exactamente 10 dígitos numéricos.")
            if not compania_final:
                if compania_sel == "OTRO": errores.append("Debes escribir el nombre de la compañía cuando seleccionas 'OTRO'.")
                else: errores.append("Debes seleccionar la Compañía.")
            if not tiene_plan: errores.append("Debes indicar si cuenta con plan.")
            
            if comentario_obligatorio and not comentario_rec.strip():
                errores.append("ESTE NÚMERO YA TIENE RECARGA ACTIVA. Debes escribir en el comentario por qué necesitas otra.")
            
            if errores:
                for err in errores: st.error(f"🛑 {err}")
                return
            
            try:
                conn = pyodbc.connect(conn_str)
                cursor = conn.cursor()
                
                meses_es = {1: 'ENERO', 2: 'FEBRERO', 3: 'MARZO', 4: 'ABRIL', 5: 'MAYO', 6: 'JUNIO', 7: 'JULIO', 8: 'AGOSTO', 9: 'SEPTIEMBRE', 10: 'OCTUBRE', 11: 'NOVIEMBRE', 12: 'DICIEMBRE'}
                periodo = meses_es[ahora_mexico().month]
                
                cursor.execute("SELECT ISNULL(MAX(NUMERO_DE_VECES_SOLICITADA), 0) FROM RECARGAS WHERE NUMERO_TELEFONICO = ? AND PERIODO = ?", (numero_tel, periodo))
                max_veces = cursor.fetchone()[0]
                nuevo_conteo = max_veces + 1
                
                if max_veces > 0:
                    cursor.execute("UPDATE RECARGAS SET NUMERO_DE_VECES_SOLICITADA = ? WHERE NUMERO_TELEFONICO = ? AND PERIODO = ?", (nuevo_conteo, numero_tel, periodo))
                
                estatus_inicial_vigencia = 'TRASLAPADA' if tiene_activo else 'INACTIVO'
                fecha_hoy = ahora_mexico().strftime('%Y-%m-%d')
                
                cursor.execute("""
                    INSERT INTO RECARGAS (
                        FECHA, PERIODO, SOLICITANTE, NUMERO_TELEFONICO, REGION, PLAZA, 
                        TECNICO, COMPAÑIA, CUENTA_CON_PLAN, COMENTARIO, 
                        ESTATUS_RECARGA, ESTATUS_VIGENCIA, DIAS, NUMERO_DE_VECES_SOLICITADA
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDIENTE', ?, 0, ?)
                """, (
                    fecha_hoy, periodo, st.session_state.usuario_actual, numero_tel, 
                    region_val, plaza_val, tecnico_sel, compania_final, tiene_plan,
                    comentario_rec, estatus_inicial_vigencia, nuevo_conteo
                ))
                
                conn.commit()
                
                for key in ["rec_numero", "rec_compania_select", "rec_plan_select", "rec_comentario_input", "rec_compania_otro_input"]:
                    if key in st.session_state: del st.session_state[key]
                
                st.session_state.rec_msg = f"✅ Solicitud enviada. (Solicitud #{nuevo_conteo} de este número en {periodo})."
                st.session_state.rec_tipo_msg = "success"
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Error al procesar la solicitud: {e}")
            finally:
                if 'conn' in locals() and conn: conn.close()

    # ==============================================================
    # 💡 MÓDULO VIGENCIA DE RECARGAS (ACTUALIZADO - CÁLCULO EN VIVO)
    # ==============================================================
    def render_vigencia_recargas():
        st.subheader("🔋 Consulta de Vigencia de Recargas")
        st.write("Verifica cuántos días de servicio le quedan a un número telefónico.")
        
        tipo_v = st.radio("Tipo de perfil a consultar:", ["TÉCNICO", "SUPERVISOR"], horizontal=True, key="radio_v")
        
        if tipo_v == "TÉCNICO":
            lista_opciones_v = [""] + lista_global_tecnicos
        else:
            lista_opciones_v = [""] + sorted([n for n, d in usuarios_dict.items() if d['rol'] in ['SUPERVISOR', 'GERENTE']])
            
        nombre_v = st.selectbox("Selecciona el Nombre:", lista_opciones_v, key="select_v")
        
        if nombre_v:
            try:
                conn = pyodbc.connect(conn_str)
                # 💡 CÁLCULO EN VIVO: Calculamos DATEDIFF directo en SQL para no depender de Finanzas
                hoy_sql = ahora_mexico().strftime('%Y-%m-%d')
                query = """
                    SELECT TOP 1 
                        NUMERO_TELEFONICO, 
                        MONTO_RECARGA, 
                        VIGENCIA, 
                        COMPAÑIA, 
                        FECHA,
                        CASE 
                            WHEN DATEDIFF(day, ?, VIGENCIA) < 0 THEN 0 
                            ELSE DATEDIFF(day, ?, VIGENCIA) 
                        END AS DIAS_REALES
                    FROM RECARGAS 
                    WHERE TECNICO = ? AND ESTATUS_VIGENCIA = 'ACTIVO'
                    ORDER BY ID_RECARGA DESC
                """
                df_v = pd.read_sql(query, conn, params=(hoy_sql, hoy_sql, nombre_v))
                
                if df_v.empty:
                    st.info(f"ℹ️ **{nombre_v}** no tiene una recarga ACTIVA en este momento.")
                else:
                    res = df_v.iloc[0]
                    c1, c2, c3 = st.columns(3)
                    
                    # Usamos el cálculo en vivo en lugar del estático
                    dias_restantes = int(res['DIAS_REALES']) if pd.notna(res['DIAS_REALES']) else 0
                    color_dias = "#ef4444" if dias_restantes <= 3 else "#22c55e"
                    
                    with c1:
                        st.markdown(f"<h3 style='color: {color_dias} !important; margin-bottom: 0;'>{dias_restantes}</h3>", unsafe_allow_html=True)
                        st.caption("Días restantes")
                    with c2:
                        fecha_vinc = pd.to_datetime(res['VIGENCIA']).strftime('%d/%m/%Y') if pd.notna(res['VIGENCIA']) else "N/A"
                        st.markdown(f"<h3 style='margin-bottom: 0;'>{fecha_vinc}</h3>", unsafe_allow_html=True)
                        st.caption("Fecha de vencimiento")
                    with c3:
                        monto = float(res['MONTO_RECARGA']) if pd.notna(res['MONTO_RECARGA']) else 0.0
                        st.markdown(f"<h3 style='margin-bottom: 0;'>${monto:,.2f}</h3>", unsafe_allow_html=True)
                        st.caption("Último monto aprobado")
                        
                    st.divider()
                    
                    fecha_app = pd.to_datetime(res['FECHA']).strftime('%d/%m/%Y') if pd.notna(res['FECHA']) else "N/A"
                    st.markdown(f"""
                    **Detalles de la línea:**
                    * 📱 **Número:** {res['NUMERO_TELEFONICO']}
                    * 🏢 **Compañía:** {res['COMPAÑIA']}
                    * 🗓️ **Fecha de aplicación:** {fecha_app}
                    """)
                    
                    if dias_restantes <= 3:
                        st.warning("⚠️ Esta recarga está por vencer. Ya puedes ir preparando la nueva solicitud.")
                        
            except Exception as e:
                st.error(f"❌ Error al consultar vigencia: {e}")
            finally:
                if 'conn' in locals(): conn.close()

    # ==================================
    # DESPLIEGUE EN PESTAÑAS
    # ==================================
    with tab_captura:
        render_interfaz_captura(es_modo_fds=es_fin_de_semana)

    with tab_carga_masiva:
        render_carga_masiva()
        
    with tab_recargas:
        render_solicitud_recargas()

    # ==============================================================
    # 💡 PESTAÑA: BANDEJA DE APROBACIONES (GERENTES/DIRECTORES)
    # ==============================================================
    if tab_aprobacion:
        with tab_aprobacion:
            st.subheader("⏳ Bandeja de Aprobaciones Pendientes")
            if 'aprob_msg_alerta' not in st.session_state: st.session_state.aprob_msg_alerta = None
            if 'aprob_tipo_alerta' not in st.session_state: st.session_state.aprob_tipo_alerta = None
            
            if st.session_state.aprob_msg_alerta:
                if st.session_state.aprob_tipo_alerta == 'success':
                    st.success(st.session_state.aprob_msg_alerta)
                elif st.session_state.aprob_tipo_alerta == 'warning':
                    st.warning(st.session_state.aprob_msg_alerta)
                else:
                    st.error(st.session_state.aprob_msg_alerta)
                st.session_state.aprob_msg_alerta = None
                st.session_state.aprob_tipo_alerta = None
            
            if st.button("🔄 Refrescar Bandeja", use_container_width=True):
                st.rerun()
            st.write("<br>", unsafe_allow_html=True)
            
            try:
                conn = pyodbc.connect(conn_str)
                
                if st.session_state.rol == 'GERENTE':
                    usuario_upper = st.session_state.usuario_actual.upper()
                    es_gerente_especial = ("JUAN" in usuario_upper and "OSORIO" in usuario_upper) or ("ARMANDO" in usuario_upper and "HUERTA" in usuario_upper)
                    
                    if es_gerente_especial:
                        query_pre = """
                            SELECT * FROM VIATICOS_PRE_AUTORIZADOS 
                            WHERE (AUTORIZA = 'REQUIERE VOBO DE GERENTE' OR (AUTORIZA IS NULL AND TOTAL > 500 AND TOTAL <= 2000))
                        """
                        df_pre = pd.read_sql(query_pre, conn)
                    else:
                        ger_filtro = formatear_gerente(st.session_state.usuario_actual)
                        query_pre = """
                            SELECT * FROM VIATICOS_PRE_AUTORIZADOS 
                            WHERE GERENTE = ? AND (AUTORIZA = 'REQUIERE VOBO DE GERENTE' OR (AUTORIZA IS NULL AND TOTAL > 500 AND TOTAL <= 2000))
                        """
                        df_pre = pd.read_sql(query_pre, conn, params=(ger_filtro,))
                else: 
                    query_pre = """
                        SELECT * FROM VIATICOS_PRE_AUTORIZADOS 
                        WHERE AUTORIZA = 'REQUIERE VOBO DE DIRECTOR' OR (AUTORIZA IS NULL AND TOTAL > 2000)
                    """
                    df_pre = pd.read_sql(query_pre, conn)
                
                if df_pre.empty:
                    st.info("🎉 ¡Al día! No hay solicitudes pendientes de autorización en tu bandeja.")
                else:
                    st.write("Verifica los montos individuales y elige APROBAR o RECHAZAR.")
                    
                    df_pre.insert(0, 'ACCION', 'PENDIENTE')
                    df_editado = st.data_editor(
                        df_pre,
                        column_config={
                            "ACCION": st.column_config.SelectboxColumn("Evaluar", options=["PENDIENTE", "APROBAR", "RECHAZAR"], required=True),
                            "TOTAL": st.column_config.NumberColumn("TOTAL $", format="$%.2f")
                        },
                        disabled=[c for c in df_pre.columns if c != 'ACCION'],
                        use_container_width=True,
                        hide_index=True,
                        key="editor_aprobaciones"
                    )
                    
                    if st.button("⚙️ PROCESAR SELECCIONADOS", type="primary"):
                        cursor = conn.cursor()
                        procesados = 0
                        
                        for _, row_pre in df_editado.iterrows():
                            accion = row_pre['ACCION']
                            f_unico = row_pre['FOLIO_UNICO']
                            
                            if accion in ['APROBAR', 'RECHAZAR']:
                                row_sql = row_pre.drop('ACCION').copy()
                                
                                if accion == 'APROBAR':
                                    row_sql['AUTORIZA'] = st.session_state.usuario_actual 
                                elif accion == 'RECHAZAR':
                                    row_sql['AUTORIZA'] = f"RECHAZADO ({st.session_state.usuario_actual})"
                                    
                                row_db = row_sql.replace({pd.NA: None, float('nan'): None})
                                
                                cols_insert = ", ".join(row_sql.index)
                                placeholders = ", ".join(["?"] * len(row_sql))
                                
                                sql_insert_ss = f"INSERT INTO SOLICITUD_SERVICIOS_SUPERVISORES ({cols_insert}) VALUES ({placeholders})"
                                cursor.execute(sql_insert_ss, tuple(None if pd.isna(v) else v for v in row_db.values))
                                
                                cursor.execute("DELETE FROM VIATICOS_PRE_AUTORIZADOS WHERE FOLIO_UNICO = ?", f_unico)
                                
                                for t in ['SOLICITUD_SERVICIOS_ATENDIDOS','SOLICITUD_SERVICIOS_PENDIENTES','SOLICITUD_SERVICIOS_CANCELADOS']:
                                    cursor.execute(f"DELETE FROM {t} WHERE FOLIO_UNICO = ?", f_unico)
                                    
                                procesados += 1
                                
                        if procesados > 0:
                            conn.commit()
                            st.session_state.aprob_msg_alerta = f"✅ Se procesaron {procesados} solicitudes. Finanzas ya puede verlas en su auditoría."
                            st.session_state.aprob_tipo_alerta = "success"
                            st.rerun()
                        else:
                            st.warning("⚠️ No cambiaste el estado de ninguna solicitud.")
            
            except Exception as e:
                if 'conn' in locals() and conn:
                    try: conn.rollback()
                    except: pass
                st.error(f"Error cargando aprobaciones: {e}")
            finally:
                if 'conn' in locals(): conn.close()

    # ==============================================================
    # 💡 PESTAÑA: HISTÓRICO DE VIÁTICOS
    # ==============================================================
    if tab_historico:
        with tab_historico:
            st.subheader("📅 Descarga de Histórico de Viáticos (Global)")
            st.write("Selecciona un rango de fechas para extraer los viáticos procesados y pagados por Finanzas a nivel nacional.")
            
            with st.form("form_historico_gerente"):
                col_i, col_f, col_btn_h = st.columns([1, 1, 1])
                fecha_inicio_hist = col_i.date_input("Fecha Inicio:", value=ahora_mexico().date() - timedelta(days=7))
                fecha_fin_hist = col_f.date_input("Fecha Fin:", value=ahora_mexico().date())
                btn_historico = col_btn_h.form_submit_button("📊 Generar Histórico")
                
            if btn_historico:
                try:
                    conn = pyodbc.connect(conn_str)
                    query_hist = "SELECT * FROM VIATICOS_FINAL WHERE FECHA >= ? AND FECHA <= ?"
                    df_hist = pd.read_sql(query_hist, conn, params=(fecha_inicio_hist.strftime('%Y-%m-%d'), fecha_fin_hist.strftime('%Y-%m-%d')))
                    
                    if df_hist.empty:
                        st.warning("⚠️ No se encontraron viáticos finalizados en ese rango de fechas.")
                    else:
                        salida_h = io.BytesIO()
                        with pd.ExcelWriter(salida_h, engine='openpyxl') as writer:
                            df_hist.to_excel(writer, index=False, sheet_name='Historico_Global')

                        st.success("✅ Histórico generado con éxito.")
                        st.download_button(
                            label="📥 DESCARGAR HISTÓRICO (EXCEL)",
                            data=salida_h.getvalue(),
                            file_name=f"Historico_Viaticos_Global_{fecha_inicio_hist.strftime('%Y%m%d')}_al_{fecha_fin_hist.strftime('%Y%m%d')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            type="primary",
                            use_container_width=True
                        )
                except Exception as e:
                    st.error(f"❌ Error al consultar histórico: {e}")
                finally:
                    if 'conn' in locals(): conn.close()

    # ==============================================================
    # 💡 PESTAÑA PERMANENTE: CONSULTA PENDIENTES
    # ==============================================================
    with tab_consulta:
        st.subheader("📊 Consulta de ODTs Pendientes")
        st.write("Rastrea rápidamente los folios que se encuentran en estatus Pendiente en la base de datos de origen.")
        
        with st.form("form_consulta_operativa"):
            col_c1, col_c2, col_c3, col_c4 = st.columns([1.5, 1.5, 1, 1.5])
            
            c_folio = col_c1.text_input("Buscar por ODT (Opcional):", placeholder="Ej. 123456")
            lista_plazas = sorted(list(set(tecnicos_por_plaza.keys())))
            c_plazas = col_c2.multiselect("Filtrar por Plaza(s) (Opcional):", options=lista_plazas)
            
            st.info("🔒 La vista está filtrada exclusivamente a ODTs Pendientes.")
            c_estatus = col_c3.multiselect("Estatus / Tabla:", options=["PENDIENTE"], default=["PENDIENTE"])
            c_proceso = col_c4.multiselect("Filtrar por Proceso:", options=["BIMBO", "MEXIPAY", "KUSHKY", "TELEPERFORMANCE", "INGENICO"])
            
            st.write("<br>", unsafe_allow_html=True)
            btn_consultar = st.form_submit_button("🔍 Ejecutar Consulta")
            
        if btn_consultar:
            if not c_estatus:
                st.warning("⚠️ El filtro de PENDIENTES es obligatorio, no lo deselecciones.")
            else:
                try:
                    conn = pyodbc.connect(conn_str)
                    mapa_tablas = {"PENDIENTE": "SOLICITUD_SERVICIOS_PENDIENTES"}
                    queries = []
                    params = []
                    
                    for est in c_estatus:
                        tabla = mapa_tablas[est]
                        q = f"SELECT FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, PROCESO, VISITA, '{est}' AS TABLA_ORIGEN FROM {tabla} WHERE 1=1"
                        
                        if c_folio:
                            base_f = re.sub(r'-\d{1,2}$', '', c_folio.strip())
                            q += " AND (FOLIO_UNICO LIKE ? OR CASO LIKE ?)"
                            params.extend([f"%{base_f}%", f"%{base_f}%"])
                            
                        if c_plazas:
                            placeholders = ",".join(["?"] * len(c_plazas))
                            q += f" AND PLAZA_DEL_SERVICIO IN ({placeholders})"
                            params.extend(c_plazas)
                            
                        if c_proceso:
                            placeholders_p = ",".join(["?"] * len(c_proceso))
                            q += f" AND PROCESO IN ({placeholders_p})"
                            params.extend(c_proceso)
                            
                        queries.append(q)
                        
                    final_query = " UNION ALL ".join(queries)
                    
                    if not c_folio and not c_plazas and not c_proceso:
                        final_query = f"SELECT TOP 500 * FROM ({final_query}) AS T ORDER BY FOLIO_UNICO DESC"
                    else:
                        final_query = f"SELECT * FROM ({final_query}) AS T ORDER BY FOLIO_UNICO DESC"
                    
                    df_consulta = pd.read_sql(final_query, conn, params=tuple(params))
                    
                    if df_consulta.empty:
                        st.info("No se encontraron registros con los filtros seleccionados.")
                    else:
                        st.success(f"✅ Se encontraron {len(df_consulta)} registro(s).")
                        if not c_folio and not c_plazas and not c_proceso and len(df_consulta) == 500:
                            st.warning("⚠️ Estás viendo los últimos 500 registros de la base. Te recomendamos usar los filtros para ser más específico.")
                        
                        st.dataframe(df_consulta, use_container_width=True, hide_index=True)
                        
                except Exception as e:
                    st.error(f"❌ Error al ejecutar la consulta: {e}")
                finally:
                    if 'conn' in locals(): conn.close()

    # ==============================================================
    # 💡 PESTAÑA: ESTATUS DE MIS VIÁTICOS Y RECARGAS (SUPERVISORES)
    # ==============================================================
    if tab_mis_viaticos:
        with tab_mis_viaticos:
            st.subheader("📋 Rastreo de Viáticos y Recargas Solicitadas")
            
            # Selector principal
            vista_sel = st.radio("¿Qué deseas consultar?", ["Ver Viáticos", "Ver Recargas"], horizontal=True)
            
            if vista_sel == "Ver Viáticos":
                st.write("Consulta en qué etapa del proceso se encuentran las ODTs que has mandado a viaticar y su desglose financiero.")
                
                with st.form("form_mis_viaticos"):
                    c_i, c_f, c_btn = st.columns([1, 1, 1])
                    fecha_in_v = c_i.date_input("Desde:", value=ahora_mexico().date() - timedelta(days=7), key='fv_ini')
                    fecha_fin_v = c_f.date_input("Hasta:", value=ahora_mexico().date(), key='fv_fin')
                    
                    st.write("<br>", unsafe_allow_html=True)
                    btn_buscar_v = c_btn.form_submit_button("🔍 Buscar Mis Solicitudes")
                    
                if btn_buscar_v:
                    try:
                        conn = pyodbc.connect(conn_str)
                        
                        filtro_sql = "SUPERVISOR = ?"
                        param_filtro = st.session_state.usuario_actual
                        
                        q_pre = f"""
                            SELECT 
                            UPPER(ISNULL(AUTORIZA, 'REQUIERE VOBO')) AS [ESTATUS DEL VIATICO],
                            FOLIO_UNICO, FECHA AS [FECHA SOLICITUD], TECNICO, COMERCIO, 
                            GASOLINA, CASETAS, COMIDA, HOSPEDAJE, CAMION, TAXI, RENTA_AUTOMOVIL, TOTAL,
                            '' AS [COMENTARIO FINANZAS]
                            FROM VIATICOS_PRE_AUTORIZADOS 
                            WHERE {filtro_sql} AND FECHA >= ? AND FECHA <= ?
                            AND FOLIO_UNICO NOT IN (SELECT FOLIO_UNICO FROM SOLICITUD_SERVICIOS_SUPERVISORES)
                            AND FOLIO_UNICO NOT IN (SELECT FOLIO_UNICO FROM VIATICOS_FINAL)
                        """
                        
                        q_sup = f"""
                            SELECT 
                            CASE 
                                WHEN AUTORIZA LIKE 'RECHAZADO%%' THEN UPPER(AUTORIZA)
                                WHEN AUTORIZA IS NOT NULL AND TOTAL > 2000 THEN 'APROBADO POR DIRECTOR (ESPERANDO APROBACIÓN DE FINANZAS)'
                                WHEN AUTORIZA IS NOT NULL AND TOTAL <= 2000 THEN 'APROBADO POR GERENTE (ESPERANDO APROBACIÓN DE FINANZAS)'
                                ELSE 'ESPERANDO AUTORIZACION DE FINANZAS'
                            END AS [ESTATUS DEL VIATICO],
                            FOLIO_UNICO, FECHA AS [FECHA SOLICITUD], TECNICO, COMERCIO, 
                            GASOLINA, CASETAS, COMIDA, HOSPEDAJE, CAMION, TAXI, RENTA_AUTOMOVIL, TOTAL,
                            '' AS [COMENTARIO FINANZAS]
                            FROM SOLICITUD_SERVICIOS_SUPERVISORES 
                            WHERE {filtro_sql} AND FECHA >= ? AND FECHA <= ?
                            AND FOLIO_UNICO NOT IN (SELECT FOLIO_UNICO FROM VIATICOS_FINAL)
                        """
                        
                        q_fin = f"""
                            SELECT 
                            CASE 
                                WHEN ESTATUS_DEL_VIATICO = 'APROBADO' THEN 'VIATICO APROBADO PARA SU DISPERSION'
                                ELSE 'VIATICO RECHAZADO POR FINANZAS'
                            END AS [ESTATUS DEL VIATICO],
                            FOLIO_UNICO, FECHA AS [FECHA SOLICITUD], TECNICO, COMERCIO, 
                            GASOLINA, CASETAS, COMIDA, HOSPEDAJE, CAMION, TAXI, RENTA_AUTOMOVIL, TOTAL,
                            ISNULL(COMENTARIO_FINANZAS, '') AS [COMENTARIO FINANZAS]
                            FROM VIATICOS_FINAL 
                            WHERE {filtro_sql} AND FECHA >= ? AND FECHA <= ?
                        """
                        
                        f_ini_str = fecha_in_v.strftime('%Y-%m-%d')
                        f_fin_str = fecha_fin_v.strftime('%Y-%m-%d')
                        params = (param_filtro, f_ini_str, f_fin_str, param_filtro, f_ini_str, f_fin_str, param_filtro, f_ini_str, f_fin_str)

                        query_estatus = f"{q_pre} UNION ALL {q_sup} UNION ALL {q_fin} ORDER BY [FECHA SOLICITUD] DESC, FOLIO_UNICO DESC"
                        
                        df_mis_v = pd.read_sql(query_estatus, conn, params=params)
                        
                        if df_mis_v.empty:
                            st.info("No se encontraron solicitudes de viáticos enviadas en este rango de fechas.")
                        else:
                            st.success(f"✅ Se encontraron {len(df_mis_v)} solicitudes. (Mostrando el desglose financiero exacto).")
                            
                            def color_estatus_row(row):
                                val = str(row['ESTATUS DEL VIATICO']).upper()
                                if 'RECHAZADO' in val: color = 'background-color: #fee2e2; color: #991b1b;'
                                elif 'APROBADO PARA SU DISPERSION' in val: color = 'background-color: #dcfce7; color: #166534;'
                                elif 'ESPERANDO' in val or 'APROBADO POR' in val: color = 'background-color: #e0f2fe; color: #1e40af;'
                                elif 'REQUIERE' in val or 'VOBO' in val: color = 'background-color: #fef9c3; color: #9a3412;'
                                else: color = ''
                                return [color] * len(row)

                            st.dataframe(
                                df_mis_v.style.apply(color_estatus_row, axis=1),
                                use_container_width=True,
                                hide_index=True,
                                column_config={
                                    "GASOLINA": st.column_config.NumberColumn("GASOLINA", format="$%.2f"),
                                    "CASETAS": st.column_config.NumberColumn("CASETAS", format="$%.2f"),
                                    "COMIDA": st.column_config.NumberColumn("COMIDA", format="$%.2f"),
                                    "HOSPEDAJE": st.column_config.NumberColumn("HOSPEDAJE", format="$%.2f"),
                                    "CAMION": st.column_config.NumberColumn("CAMIÓN", format="$%.2f"),
                                    "TAXI": st.column_config.NumberColumn("TAXI", format="$%.2f"),
                                    "RENTA_AUTOMOVIL": st.column_config.NumberColumn("RENTA AUTO", format="$%.2f"),
                                    "TOTAL": st.column_config.NumberColumn("TOTAL", format="$%.2f"),
                                    "FECHA SOLICITUD": st.column_config.DateColumn("FECHA SOLICITUD", format="DD/MM/YYYY"),
                                    "COMENTARIO FINANZAS": st.column_config.TextColumn("COMENTARIO FINANZAS")
                                }
                            )
                    except Exception as e:
                        st.error(f"❌ Error al consultar estatus de viáticos: {e}")
                    finally:
                        if 'conn' in locals(): conn.close()
            
            else:  # Ver Recargas
                st.write("Consulta el estatus de tus solicitudes de recarga telefónica enviadas a Finanzas.")
                
                with st.form("form_mis_recargas"):
                    c_i, c_f, c_btn = st.columns([1, 1, 1])
                    fecha_in_r = c_i.date_input("Desde:", value=ahora_mexico().date() - timedelta(days=7), key='fr_ini')
                    fecha_fin_r = c_f.date_input("Hasta:", value=ahora_mexico().date(), key='fr_fin')
                    
                    st.write("<br>", unsafe_allow_html=True)
                    btn_buscar_r = c_btn.form_submit_button("🔍 Buscar Mis Recargas")
                    
                if btn_buscar_r:
                    try:
                        conn = pyodbc.connect(conn_str)
                        
                        query_rec = """
                            SELECT 
                                FECHA,
                                NUMERO_TELEFONICO,
                                TECNICO,
                                COMPAÑIA,
                                MONTO_RECARGA,
                                ESTATUS_RECARGA,
                                ESTATUS_VIGENCIA,
                                COMENTARIO,
                                COMENTARIO_FINANZAS,
                                PERIODO,
                                DIAS,
                                VIGENCIA
                            FROM RECARGAS 
                            WHERE SOLICITANTE = ? AND FECHA >= ? AND FECHA <= ?
                            ORDER BY FECHA DESC, ID_RECARGA DESC
                        """
                        
                        f_ini_str = fecha_in_r.strftime('%Y-%m-%d')
                        f_fin_str = fecha_fin_r.strftime('%Y-%m-%d')
                        
                        df_mis_r = pd.read_sql(query_rec, conn, params=(st.session_state.usuario_actual, f_ini_str, f_fin_str))
                        
                        if df_mis_r.empty:
                            st.info("No se encontraron solicitudes de recargas en este rango de fechas.")
                        else:
                            st.success(f"✅ Se encontraron {len(df_mis_r)} solicitudes de recarga.")
                            
                            def color_recargas_row(row):
                                est = str(row['ESTATUS_RECARGA']).upper()
                                if est == 'APROBADO': 
                                    return ['background-color: #dcfce7; color: #166534;'] * len(row)
                                elif est == 'RECHAZADO': 
                                    return ['background-color: #fee2e2; color: #991b1b;'] * len(row)
                                elif est == 'PENDIENTE': 
                                    return ['background-color: #fef9c3; color: #9a3412;'] * len(row)
                                return [''] * len(row)

                            st.dataframe(
                                df_mis_r.style.apply(color_recargas_row, axis=1),
                                use_container_width=True,
                                hide_index=True,
                                column_config={
                                    "FECHA": st.column_config.DateColumn("Fecha Solicitud", format="DD/MM/YYYY"),
                                    "MONTO_RECARGA": st.column_config.NumberColumn("Monto $", format="$%.2f"),
                                    "VIGENCIA": st.column_config.DateColumn("Vigencia", format="DD/MM/YYYY"),
                                    "COMENTARIO": st.column_config.TextColumn("Comentario Solicitante"),
                                    "COMENTARIO_FINANZAS": st.column_config.TextColumn("Comentario Finanzas")
                                }
                            )
                    except Exception as e:
                        st.error(f"❌ Error al consultar recargas: {e}")
                    finally:
                        if 'conn' in locals(): conn.close()

    # 💡 SE RENDERIZA LA ÚLTIMA PESTAÑA: VIGENCIA DE RECARGAS
    with tab_vigencia:
        render_vigencia_recargas()