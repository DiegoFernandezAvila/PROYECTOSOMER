import pyodbc
import pandas as pd
import numpy as np
import warnings
import re
import unicodedata
import os
import io
from datetime import datetime, timedelta, timezone
import streamlit as st
import base64
from thefuzz import process, fuzz 
from dotenv import load_dotenv

warnings.filterwarnings('ignore', category=UserWarning)
warnings.filterwarnings('ignore', category=FutureWarning)

# ==========================================
# 1. CONFIGURACION DE CONEXIONES Y TIEMPO
# ==========================================
st.set_page_config(page_title="OMER - ETL Produccion", page_icon="⚙️", layout="wide")

TZ_MEX = timezone(timedelta(hours=-6))

def ahora_mexico():
    return datetime.now(TZ_MEX).replace(tzinfo=None)

# ==========================================
# 2. DISENO CSS Y LOGO CORPORATIVO
# ==========================================
ruta_logo = "assets/logo_omer_desarrollo_finanzas.jpg" 

def obtener_base64_imagen(ruta):
    try:
        with open(ruta, "rb") as img_file: return base64.b64encode(img_file.read()).decode()
    except Exception: return ""

logo_b64 = obtener_base64_imagen(ruta_logo)

st.markdown(f"""
    <style>
        [data-testid="stSidebar"] {{ background-color: #FFFFFF !important; }}
        [data-testid="stSidebarNav"] span {{ color: #000000 !important; font-weight: bold; }}
        [data-testid="stSidebarNav"] svg {{ fill: #000000 !important; }}
        [data-testid="stSidebarNav"] a[aria-current="page"] {{ background-color: #E63946 !important; }}
        [data-testid="stSidebarNav"] a[aria-current="page"] span {{ color: #FFFFFF !important; }}
        header[data-testid="stHeader"] {{ display: none !important; visibility: hidden !important; }}
        .stApp {{
            background-image: linear-gradient(rgba(10,15,30,0.85), rgba(10,15,30,0.85)), url("data:image/jpeg;base64,{logo_b64}");
            background-size: cover; background-position: center; background-repeat: no-repeat; background-attachment: fixed;
        }}
        .block-container {{ background: rgba(20,25,45,0.75) !important; padding: 2rem; padding-top: 1.5rem !important; border-radius: 12px; }}
        h1, h2, h3, h4, h5, h6 {{ color: white !important; }}
        p, label, span {{ color: #e5e7eb !important; }}
        input, textarea, select, [data-testid="stFileUploadDropzone"] {{ background-color: rgba(255,255,255,0.95) !important; color: black !important; border-radius: 8px !important; }}
        .stButton > button, div[data-testid="stFormSubmitButton"] > button {{ background-color: #e11d48 !important; color: white !important; border-radius: 8px !important; border: none !important; font-weight: bold !important; transition: 0.2s ease; }}
        .stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {{ background-color: #be123c !important; }}
    </style>
""", unsafe_allow_html=True)

load_dotenv("CONTRASEÑAS.env", override=True)

try:
    server_sql = os.environ["SQL_SERVER_1"]
    database_sql = os.environ["SQL_DATABASE_1"]
    user_sql = os.environ["SQL_USER_1"]
    pass_sql = os.environ["SQL_PASSWORD_1"]
    pass_super = os.environ["PASS_SUPERVISOR"]
    pass_metri = os.environ["PASS_METRICAS"]
except KeyError as e:
    st.error(f"❌ Error critico de configuracion: Falta la variable de entorno {e}")
    st.stop()

driver_sql = "{ODBC Driver 17 for SQL Server}"  
conn_str_sql = f"DRIVER={driver_sql};SERVER=tcp:{server_sql},1433;DATABASE={database_sql};UID={user_sql};PWD={pass_sql};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"

# ==========================================
# 3. CONTROL DE SESION Y LOGIN
# ==========================================
if 'backend_logged_in' not in st.session_state:
    st.session_state.backend_logged_in = False
    st.session_state.rol_backend = ""

if not st.session_state.backend_logged_in:
    st.write("<br><br><br>", unsafe_allow_html=True) 
    col_izq, col_centro, col_der = st.columns([1, 1.5, 1])
    with col_centro:
        st.markdown("<h1 style='text-align: center; color: #38bdf8 !important;'>⚙️ OMER ADMINISTRACION BD</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; font-size: 18px;'>Modulo de Actualizacion de Catalogos</p>", unsafe_allow_html=True)
        st.divider()

        usuario_input = st.selectbox("👤 Usuario:", ["", "SUPERVISOR A CARGO", "METRICAS"])
        pass_input = st.text_input("🔑 Contraseña:", type="password", placeholder="••••••••")

        st.write("<br>", unsafe_allow_html=True)
        if st.button("🚀 ENTRAR", type="primary", use_container_width=True):
            if usuario_input == "SUPERVISOR A CARGO" and pass_input == pass_super:
                st.session_state.backend_logged_in = True; st.session_state.rol_backend = "SUPERVISOR"; st.rerun()
            elif usuario_input == "METRICAS" and pass_input == pass_metri:
                st.session_state.backend_logged_in = True; st.session_state.rol_backend = "METRICAS"; st.rerun()
            else: st.error("❌ Credenciales incorrectas. Acceso denegado.")
    st.stop()

# ==========================================
# 4. MODULOS DE VALIDACION Y LIMPIEZA
# ==========================================
col_titulo, col_logout = st.columns([4, 1])
with col_titulo:
    st.title("⚙️ OMER Data Pipeline - Bulk Operations")
    st.caption(f"🛡️ Rol activo: **{st.session_state.rol_backend}** | Entorno: Produccion")
with col_logout:
    st.write("<br>", unsafe_allow_html=True)
    if st.button("🚪 Cerrar Sesion", use_container_width=True):
        st.session_state.backend_logged_in = False; st.session_state.rol_backend = ""; st.rerun()
st.divider()

@st.cache_data(ttl=300, show_spinner=False)
def obtener_nombres_oficiales_sql():
    try:
        with pyodbc.connect(conn_str_sql) as temp_conn:
            return [r[0] for r in temp_conn.cursor().execute("SELECT NOMBRE_TRABAJADOR FROM CATALOGO_PERSONAL_OPERATIVO").fetchall()]
    except Exception as e:
        st.warning(f"Advertencia: No se pudo cargar el catalogo de tecnicos. {e}")
        return []

nombres_oficiales = obtener_nombres_oficiales_sql()

def corregir_nombre_fuzzy(nombre_sucio):
    if not nombres_oficiales: return str(nombre_sucio).strip().upper() 
    if pd.isna(nombre_sucio) or str(nombre_sucio).strip() == '': return "SIN ASIGNAR"
    nl = str(nombre_sucio).strip().upper()
    res = process.extractOne(nl, nombres_oficiales, scorer=fuzz.token_sort_ratio)
    return res[0] if res and res[1] >= 85 else nl

def validar_esquema(df, columnas_requeridas, origen):
    faltantes = [col for col in columnas_requeridas if col not in df.columns]
    if faltantes:
        raise ValueError(f"Data Drift Detectado en {origen}: Faltan las columnas {faltantes}. El formato del Excel ha cambiado.")

def limpiar_texto(texto):
    if pd.isna(texto): return ""
    return ''.join(c for c in unicodedata.normalize('NFD', str(texto).upper().strip()) if unicodedata.category(c) != 'Mn')

# ==============================================================
# 5. MOTOR DE INSERCION MASIVA (CHUNKED IN-MEMORY DIFF)
# ==============================================================
def procesar_bulk_sql(df_final, nombre_tabla, stats, auditoria_nombres, lista_mov, lista_omi, lista_hist, conn, fuente):
    if df_final.empty: return
    cursor = conn.cursor()
    cursor.fast_executemany = True

    df_final['COMERCIO'] = df_final['COMERCIO'].astype(str).str[:150]
    df_final['POBLACION'] = df_final['POBLACION'].astype(str).str[:100]
    df_final['TECNICO'] = df_final['TECNICO'].astype(str).str[:100]

    map_estatus = {'SOLICITUD_SERVICIOS_ATENDIDOS': 'ATENDIDO', 'SOLICITUD_SERVICIOS_PENDIENTES': 'PENDIENTE', 'SOLICITUD_SERVICIOS_CANCELADOS': 'CANCELADO'}
    estatus_limpio = map_estatus.get(nombre_tabla, 'DESCONOCIDO')

    folios_a_buscar = df_final['FOLIO_UNICO'].unique().tolist()

    sup_base, at_db, pe_db, ca_db = set(), set(), set(), set()
    chunk_size = 1000
    for i in range(0, len(folios_a_buscar), chunk_size):
        chunk = folios_a_buscar[i:i+chunk_size]
        placeholders = ','.join(['?'] * len(chunk))

        bases_chunk = list({re.sub(r'-\d+$', '', f) for f in chunk})

        if bases_chunk:
            condiciones_sup = []
            params_sup = []
            for b in bases_chunk:
                condiciones_sup.append("(FOLIO_UNICO = ? OR FOLIO_UNICO LIKE ?)")
                params_sup.extend([b, f"{b}-%"])

            where_sup = " OR ".join(condiciones_sup)
            res = cursor.execute(f"SELECT FOLIO_UNICO FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE {where_sup}", params_sup).fetchall()
            sup_base.update([re.sub(r'-\d+$', '', r[0]) for r in res])

        at_db.update([r[0] for r in cursor.execute(f"SELECT FOLIO_UNICO FROM SOLICITUD_SERVICIOS_ATENDIDOS WHERE FOLIO_UNICO IN ({placeholders})", chunk).fetchall()])
        pe_db.update([r[0] for r in cursor.execute(f"SELECT FOLIO_UNICO FROM SOLICITUD_SERVICIOS_PENDIENTES WHERE FOLIO_UNICO IN ({placeholders})", chunk).fetchall()])
        ca_db.update([r[0] for r in cursor.execute(f"SELECT FOLIO_UNICO FROM SOLICITUD_SERVICIOS_CANCELADOS WHERE FOLIO_UNICO IN ({placeholders})", chunk).fetchall()])

    ins_params, upd_params, hist_params = [], [], []
    del_pe, del_ca, del_at = [], [], []

    for _, r in df_final.iterrows():
        folio = r['FOLIO_UNICO']
        base_f = re.sub(r'-\d+$', '', folio)

        if r['TECNICO'] != r['TECNICO_ORIGINAL'] and pd.notna(r['TECNICO_ORIGINAL']) and r['TECNICO_ORIGINAL'] not in ['NAN', 'NONE', '']:
            auditoria_nombres.append({'TABLA': nombre_tabla.replace('SOLICITUD_SERVICIOS_', ''), 'PASADO': r['TECNICO_ORIGINAL'], 'NUEVO': r['TECNICO']})

        estatus_origen = r.get('ESTATUS FOLIOS', r.get('ESTATUS DEL TICKET', 'DESCONOCIDO'))

        if base_f in sup_base:
            hist_params.append((estatus_limpio, folio, f"{folio}-%"))
            stats['actualizados'] += 1
            lista_hist.append({'FOLIO': folio, 'NUEVO_ESTATUS': estatus_limpio})
        else:
            if nombre_tabla in ('SOLICITUD_SERVICIOS_PENDIENTES', 'SOLICITUD_SERVICIOS_CANCELADOS') and folio in at_db:
                stats['ignorados'] += 1
                lista_omi.append({'FOLIO_UNICO': folio, 'ESTATUS_ORIGINAL': estatus_origen, 'MOTIVO': 'Ignorado en SQL: Ya existe como Atendido'})
            else:
                movido = 'NINGUNO'
                if nombre_tabla != 'SOLICITUD_SERVICIOS_PENDIENTES' and folio in pe_db:
                    del_pe.append((folio,)); movido = 'PENDIENTES'
                if nombre_tabla != 'SOLICITUD_SERVICIOS_CANCELADOS' and folio in ca_db:
                    del_ca.append((folio,)); movido = 'CANCELADOS' if movido == 'NINGUNO' else movido
                if nombre_tabla != 'SOLICITUD_SERVICIOS_ATENDIDOS' and folio in at_db:
                    del_at.append((folio,)); movido = 'ATENDIDOS' if movido == 'NINGUNO' else movido

                if movido != 'NINGUNO':
                    stats['movidos'] += 1
                    lista_mov.append({'FOLIO': folio, 'DE': movido, 'A': nombre_tabla.replace('SOLICITUD_SERVICIOS_', ''), 'FECHA': ahora_mexico()})

                target_db = at_db if 'ATENDIDOS' in nombre_tabla else (pe_db if 'PENDIENTES' in nombre_tabla else ca_db)

                if fuente == 'TCONECTA':
                    p_ins = (folio, r['CASO'], r['BLMID'], r['TECNICO'], r['COMERCIO'], r['POBLACION'], r['PLAZA_DEL_SERVICIO'], r['CP'], r['PROCESO'], r['VISITA'])
                    p_upd = (r['CASO'], r['BLMID'], r['TECNICO'], r['COMERCIO'], r['POBLACION'], r['PLAZA_DEL_SERVICIO'], r['CP'], r['PROCESO'], folio)
                else:
                    p_ins = (folio, r['ODT_FOLIO'], r['TECNICO'], r['COMERCIO'], r['POBLACION'], r['PLAZA_DEL_SERVICIO'], r['CP'], r['VISITA'], r['PROCESO'])
                    p_upd = (r['TECNICO'], r['COMERCIO'], r['POBLACION'], r['PLAZA_DEL_SERVICIO'], r['CP'], r['VISITA'], r['PROCESO'], folio)

                if folio in target_db:
                    upd_params.append(p_upd); stats['actualizados'] += 1
                else:
                    ins_params.append(p_ins); stats['insertados'] += 1
                    if 'ATENDIDOS' in nombre_tabla: stats['ins_at'] += 1
                    elif 'PENDIENTES' in nombre_tabla: stats['ins_pe'] += 1
                    else: stats['ins_ca'] += 1

    try:
        conn.autocommit = False
        if del_pe: cursor.executemany("DELETE FROM SOLICITUD_SERVICIOS_PENDIENTES WHERE FOLIO_UNICO=?", del_pe)
        if del_ca: cursor.executemany("DELETE FROM SOLICITUD_SERVICIOS_CANCELADOS WHERE FOLIO_UNICO=?", del_ca)
        if del_at: cursor.executemany("DELETE FROM SOLICITUD_SERVICIOS_ATENDIDOS WHERE FOLIO_UNICO=?", del_at)

        if hist_params:
            cursor.executemany("UPDATE SOLICITUD_SERVICIOS_SUPERVISORES SET ESTATUS_DEL_SERVICIO=? WHERE FOLIO_UNICO=? OR FOLIO_UNICO LIKE ?", hist_params)
            try: cursor.executemany("UPDATE VIATICOS_FINAL SET ESTATUS_DEL_SERVICIO=? WHERE FOLIO_UNICO=? OR FOLIO_UNICO LIKE ?", hist_params)
            except Exception as e: pass

        if upd_params:
            if fuente == 'TCONECTA': cursor.executemany(f"UPDATE {nombre_tabla} SET CASO=?, BLMID=?, TECNICO=?, COMERCIO=?, POBLACION=?, PLAZA_DEL_SERVICIO=?, CP=?, PROCESO=? WHERE FOLIO_UNICO=?", upd_params)
            else: cursor.executemany(f"UPDATE {nombre_tabla} SET TECNICO=?, COMERCIO=?, POBLACION=?, PLAZA_DEL_SERVICIO=?, CP=?, VISITA=?, PROCESO=? WHERE FOLIO_UNICO=?", upd_params)

        if ins_params:
            if fuente == 'TCONECTA': cursor.executemany(f"INSERT INTO {nombre_tabla} (FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, PROCESO, VISITA) VALUES (?,?,?,?,?,?,?,?,?,?)", ins_params)
            else: cursor.executemany(f"INSERT INTO {nombre_tabla} (FOLIO_UNICO, ODT_FOLIO, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, VISITA, PROCESO) VALUES (?,?,?,?,?,?,?,?,?)", ins_params)

        conn.commit()
    except Exception as e:
        conn.rollback()
        raise RuntimeError(f"Fallo en transaccion SQL. Cambios revertidos. Error: {e}")
    finally:
        cursor.close()
        conn.autocommit = True

# ==============================================================
# PESTAÑA: T CONECTA (EXCEL EXPORTADO)
# ==============================================================
st.subheader("Carga de Archivo T Conecta (Exportado a Excel)")
c_i, c_f = st.columns(2)
fecha_in = c_i.date_input("Filtrar Desde:", value=ahora_mexico().date() - timedelta(days=30))
fecha_fin = c_f.date_input("Filtrar Hasta:", value=ahora_mexico().date())

archivo_access = st.file_uploader("🗄️ Selecciona el archivo Excel de T Conecta (.xlsx)", type=['xlsx', 'xls'], key="up_access")

if archivo_access is not None:
    for key in ['excel_mov_acc', 'excel_omi_acc']:
        if key in st.session_state:
            del st.session_state[key]

    if st.button("⚙️ Procesar e Insertar Masivamente", type="primary", use_container_width=True, key="btn_tcon"):
        with st.spinner('Aplicando Bulk Insert en SQL Server (Esto tardara solo unos segundos)...'):
            lista_mov_acc, auditoria_nombres_acc, lista_hist_acc, lista_omitidos_acc = [], [], [], []
            estadisticas_acc = {k: 0 for k in ['insertados', 'actualizados', 'movidos', 'ignorados', 'ins_at', 'ins_pe', 'ins_ca', 'total_excel', 'duplicados_omitidos', 'estatus_desconocido', 'atendidos_viejos']}
            conn_sql = pyodbc.connect(conn_str_sql)

            try:
                df_access = pd.read_excel(archivo_access)

                # 1. LIMPIAR CABECERAS
                df_access.columns = [limpiar_texto(col) for col in df_access.columns]
                validar_esquema(df_access, ['CASO NUEVO BIMBO', 'TECNICO', 'ESTATUS FOLIOS'], "T CONECTA")

                estadisticas_acc['total_excel'] = len(df_access)

                # 2. LIMPIEZA PROFUNDA DE CAMPOS A INSERTAR
                columnas_a_limpiar_acc = ['CASO NUEVO BIMBO', 'TECNICO', 'ESTATUS FOLIOS', 'NOMBRE NEGOCIO', 'CIUDAD', 'PLAZA OMER', 'BLMID', 'CP', 'ORDENADO']
                for col in columnas_a_limpiar_acc:
                    if col in df_access.columns:
                        df_access[col] = df_access[col].apply(limpiar_texto)

                # 3. PROCESAMIENTO
                df_access = df_access.rename(columns={'CASO NUEVO BIMBO': 'CASO', 'NOMBRE NEGOCIO': 'COMERCIO', 'CIUDAD': 'POBLACION', 'PLAZA OMER': 'PLAZA_DEL_SERVICIO'})

                df_access['TECNICO_ORIGINAL'] = df_access['TECNICO'].astype(str).str.strip().str.upper()
                df_access['TECNICO'] = df_access['TECNICO'].apply(corregir_nombre_fuzzy)

                df_access['CASO'] = df_access['CASO'].astype(str).replace(r'\.0$', '', regex=True).str.strip()
                if 'BLMID' in df_access.columns:
                    df_access['BLMID'] = df_access['BLMID'].astype(str).replace(r'\.0$', '', regex=True).str.strip()
                else:
                    df_access['BLMID'] = ''

                if 'CP' in df_access.columns:
                    df_access['CP'] = df_access['CP'].astype(str).replace(r'\.0$', '', regex=True).str.strip().str[:10]
                else: df_access['CP'] = ''

                if 'COMERCIO' in df_access.columns:
                    df_access['COMERCIO'] = df_access['COMERCIO'].str.replace(r'N\s*\.\s*N', 'N.N', regex=True)
                    valores_vacios = ['', 'NAN', 'NONE', '<NA>', 'N.N', 'N/A', 'NULL', 'NAT']
                    df_access['COMERCIO'] = df_access['COMERCIO'].replace(valores_vacios, 'SIN DATO')
                    df_access['COMERCIO'] = df_access['COMERCIO'].replace('', 'SIN DATO')
                else:
                    df_access['COMERCIO'] = 'SIN DATO'

                df_access['FOLIO_UNICO'] = df_access.apply(lambda x: f"{x['CASO']}-{x['BLMID']}" if x['BLMID'] != '' else x['CASO'], axis=1)
                df_access['FOLIO_LIMPIO'] = df_access['FOLIO_UNICO'] 

                col_fecha_acc = 'FECHA CAPTURA DE DATOS' if 'FECHA CAPTURA DE DATOS' in df_access.columns else df_access.columns[0]
                df_access[col_fecha_acc] = pd.to_datetime(df_access[col_fecha_acc], errors='coerce')

                df_access = df_access.sort_values(by=['FOLIO_LIMPIO', col_fecha_acc], ascending=[True, False])

                df_duplicados_acc = df_access[df_access.duplicated(subset=['FOLIO_LIMPIO'], keep='first')].copy()
                for _, row in df_duplicados_acc.iterrows():
                    lista_omitidos_acc.append({'FOLIO_UNICO': row['FOLIO_LIMPIO'], 'ESTATUS_ORIGINAL': row.get('ESTATUS FOLIOS', ''), 'MOTIVO': 'Descartado por ser Duplicado Antiguo'})

                len_antes_acc = len(df_access)
                df_access = df_access.drop_duplicates(subset=['FOLIO_LIMPIO'], keep='first')
                estadisticas_acc['duplicados_omitidos'] = len_antes_acc - len(df_access)

                def mapear_proceso(texto):
                    tl = limpiar_texto(texto)
                    if re.search(r'KUSHK[IY]', tl): return 'KUSHKY' 
                    if re.search(r'MEXI[\s-]?PAY|MEXY[\s-]?PAY', tl): return 'MEXIPAY' 
                    if re.search(r'TELEPER|TELEP|TELE\b', tl): return 'TELEPERFORMANCE'
                    return 'BIMBO' 

                if 'ORDENADO' not in df_access.columns: df_access['ORDENADO'] = ''
                df_access['PROCESO'] = df_access['ORDENADO'].apply(mapear_proceso)
                estatus_col = df_access['ESTATUS FOLIOS'] 

                dt_inicio = pd.to_datetime(fecha_in)
                dt_fin = pd.to_datetime(fecha_fin)

                condicion_atendido = (estatus_col == 'ATENDIDO')
                condicion_rango_ok = (df_access[col_fecha_acc] >= dt_inicio) & (df_access[col_fecha_acc] <= dt_fin)

                df_atendidos_viejos = df_access[condicion_atendido & ~condicion_rango_ok].copy()
                for _, row in df_atendidos_viejos.iterrows():
                    lista_omitidos_acc.append({'FOLIO_UNICO': row['FOLIO_LIMPIO'], 'ESTATUS_ORIGINAL': row.get('ESTATUS FOLIOS', ''), 'MOTIVO': 'Descartado por Atendido Viejo (Fuera de Rango)'})
                estadisticas_acc['atendidos_viejos'] = len(df_atendidos_viejos)

                estatus_validos = ['ATENDIDO', '1 PENDIENTE', '2 EN RUTA', '3 RUTA FORANEA', '4 SIN EQUIPO', '5 PROGRAMADO', '6 EN REVISION', '7 EQUIPO EN TRANSITO', '8 INCOMPLETO', 'CANCELADO', 'SIN COBERTURA']
                df_desconocidos_acc = df_access[~estatus_col.isin(estatus_validos)].copy()
                for _, row in df_desconocidos_acc.iterrows():
                    lista_omitidos_acc.append({'FOLIO_UNICO': row['FOLIO_LIMPIO'], 'ESTATUS_ORIGINAL': row.get('ESTATUS FOLIOS', ''), 'MOTIVO': 'Descartado por Estatus Desconocido (No mapeado)'})
                estadisticas_acc['estatus_desconocido'] = len(df_desconocidos_acc)

                df_atendidos = df_access[condicion_atendido & condicion_rango_ok].copy()
                df_pendientes = df_access[estatus_col.isin(['1 PENDIENTE', '2 EN RUTA', '3 RUTA FORANEA', '4 SIN EQUIPO', '5 PROGRAMADO', '6 EN REVISION', '7 EQUIPO EN TRANSITO', '8 INCOMPLETO'])].copy()
                df_cancelados = df_access[estatus_col.isin(['CANCELADO', 'SIN COBERTURA'])].copy()

                set_atendidos = set(df_atendidos['FOLIO_LIMPIO'])
                df_pendientes = df_pendientes[~df_pendientes['FOLIO_LIMPIO'].isin(set_atendidos)]
                df_cancelados = df_cancelados[~df_cancelados['FOLIO_LIMPIO'].isin(set_atendidos)]

                for df_target in (df_atendidos, df_pendientes, df_cancelados):
                    if not df_target.empty:
                        df_target['VISITA'] = df_target['FOLIO_UNICO'].map(df_target['FOLIO_UNICO'].value_counts())

                procesar_bulk_sql(df_atendidos, "SOLICITUD_SERVICIOS_ATENDIDOS", estadisticas_acc, auditoria_nombres_acc, lista_mov_acc, lista_omitidos_acc, lista_hist_acc, conn_sql, 'TCONECTA')
                procesar_bulk_sql(df_pendientes, "SOLICITUD_SERVICIOS_PENDIENTES", estadisticas_acc, auditoria_nombres_acc, lista_mov_acc, lista_omitidos_acc, lista_hist_acc, conn_sql, 'TCONECTA')
                procesar_bulk_sql(df_cancelados, "SOLICITUD_SERVICIOS_CANCELADOS", estadisticas_acc, auditoria_nombres_acc, lista_mov_acc, lista_omitidos_acc, lista_hist_acc, conn_sql, 'TCONECTA')

                st.success("⚡ Base de datos T CONECTA actualizada velozmente y sin errores transaccionales.")

                if st.session_state.rol_backend == "METRICAS":
                    st.write("<br>", unsafe_allow_html=True)
                    st.markdown("### 📊 Radiografia de la Carga (Interno)")

                    c1, c2, c3, c11 = st.columns(4)
                    c1.metric("Filas en el Archivo", f"{estadisticas_acc['total_excel']:,}")
                    c2.metric("Duplicados Limpiados", f"-{estadisticas_acc['duplicados_omitidos']:,}")
                    c11.metric("Atendidos Viejos", f"-{estadisticas_acc['atendidos_viejos']:,}")
                    c3.metric("Estatus Desconocido", f"-{estadisticas_acc['estatus_desconocido']:,}")

                    c4, c5, c6, c7 = st.columns(4)
                    c4.metric("Nuevos Atendidos", f"+{estadisticas_acc['ins_at']:,}")
                    c5.metric("Nuevos Pendientes", f"+{estadisticas_acc['ins_pe']:,}")
                    c6.metric("Nuevos Cancelados", f"+{estadisticas_acc['ins_ca']:,}")
                    c7.metric("Total Insertados", f"+{estadisticas_acc['insertados']:,}")

                    c8, c9, c10 = st.columns(3)
                    c8.metric("Registros Actualizados", f"{estadisticas_acc['actualizados']:,}")
                    c9.metric("Movidos de Estatus", f"{estadisticas_acc['movidos']:,}")
                    c10.metric("Ignorados (SQL)", f"{estadisticas_acc['ignorados']:,}")

                    if lista_mov_acc:
                        out_m = io.BytesIO(); pd.DataFrame(lista_mov_acc).to_excel(out_m, index=False); st.session_state['excel_mov_acc'] = out_m.getvalue()
                    if lista_omitidos_acc:
                        out_o = io.BytesIO(); pd.DataFrame(lista_omitidos_acc).to_excel(out_o, index=False); st.session_state['excel_omi_acc'] = out_o.getvalue()

            except Exception as e: st.error(f"❌ Error critico Pipeline T Conecta: {e}")
            finally: conn_sql.close()

    st.write("<br>", unsafe_allow_html=True)
    col_dl_3, col_dl_4 = st.columns(2)
    with col_dl_3:
        if 'excel_mov_acc' in st.session_state:
            st.download_button("📝 Descargar Bitacora de Movimientos", data=st.session_state['excel_mov_acc'], file_name="Bitacora_Movimientos_TConecta.xlsx", type="secondary", use_container_width=True, key="dl_mov_acc")
    with col_dl_4:
        if 'excel_omi_acc' in st.session_state and st.session_state.rol_backend == "METRICAS":
            st.download_button("🚨 Descargar Omitidos y Motivos", data=st.session_state['excel_omi_acc'], file_name="Omitidos_y_Motivos_TConecta.xlsx", type="primary", use_container_width=True, key="dl_omi_acc")