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

st.set_page_config(page_title="OMER - ETL Produccion", page_icon="⚙️", layout="wide")

TZ_MEX = timezone(timedelta(hours=-6))

def ahora_mexico():
    return datetime.now(TZ_MEX).replace(tzinfo=None)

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
        [data-testid="stMetricValue"] {{ color: #FFFFFF !important; }}
        [data-testid="stMetricLabel"] {{ color: #e5e7eb !important; }}
        [data-testid="stMetricDelta"] {{ color: #e5e7eb !important; }}
        [data-testid="stSpinner"] {{ color: #e5e7eb !important; }}
        [data-testid="stText"] {{ color: #e5e7eb !important; }}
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

def limpiar_texto(texto):
    if pd.isna(texto): return ""
    return ''.join(c for c in unicodedata.normalize('NFD', str(texto).upper().strip()) if unicodedata.category(c) != 'Mn')

def normalizar_folio_brutal(folio):
    if not folio or pd.isna(folio):
        return None
    f = str(folio).strip().upper()
    f = re.sub(r'\.0$', '', f)
    f = re.sub(r'\s+', '', f)
    f = re.sub(r'[^\w\-]', '', f)
    if not f or f in ('NAN','NONE','NAT','NULL',''):
        return None
    return f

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

def ejecutar_sp_limpieza_cruzada(conn):
    try:
        cursor = conn.cursor()
        cursor.execute("EXEC SP_LIMPIEZA_CRUZADA_FOLIOS")
        row = cursor.fetchone()
        conn.commit()
        cursor.close()
        if row:
            return True, row
        return True, (0, 0, 0, 0)
    except Exception as e:
        return False, str(e)

# ==============================================================
# MOTOR BRUTAL: DELETE + INSERT (REEMPLAZO TOTAL)
# ==============================================================
def fuerza_bruta_sql(df_final, nombre_tabla, stats, auditoria_nombres, lista_mov, lista_omi, lista_hist, conn, fuente):
    if df_final.empty:
        return

    cursor = conn.cursor()

    df_final['COMERCIO'] = df_final.get('COMERCIO', pd.Series(['SIN DATO']*len(df_final))).fillna('SIN DATO').astype(str).str[:150]
    df_final['POBLACION'] = df_final.get('POBLACION', pd.Series(['']*len(df_final))).fillna('').astype(str).str[:100]
    df_final['TECNICO'] = df_final.get('TECNICO', pd.Series(['SIN ASIGNAR']*len(df_final))).fillna('SIN ASIGNAR').astype(str).str[:100]
    df_final['PLAZA_DEL_SERVICIO'] = df_final.get('PLAZA_DEL_SERVICIO', pd.Series(['']*len(df_final))).fillna('').astype(str).str[:100]
    df_final['CP'] = df_final.get('CP', pd.Series(['']*len(df_final))).fillna('').astype(str).str[:10]
    df_final['PROCESO'] = df_final.get('PROCESO', pd.Series(['']*len(df_final))).fillna('').astype(str).str[:50]

    df_final['FOLIO_LIMPIO'] = df_final['FOLIO_UNICO'].apply(normalizar_folio_brutal)
    df_final = df_final[df_final['FOLIO_LIMPIO'].notna()].copy()

    if df_final.empty:
        st.warning(f"⚠️ {nombre_tabla}: Todos los folios quedaron invalidos tras normalizar.")
        return

    col_fecha = None
    for posible in ['FECHA DE CREACION', 'FECHA_CAPTURA_DE_DATOS', 'FECHA CAPTURA DE DATOS', df_final.columns[0]]:
        if posible in df_final.columns:
            col_fecha = posible
            break

    if col_fecha:
        df_final['FECHA_SORT'] = pd.to_datetime(df_final[col_fecha], errors='coerce')
        df_final = df_final.sort_values('FECHA_SORT', ascending=False)
    else:
        df_final = df_final.sort_index(ascending=False)

    duplicados_antes = len(df_final)
    df_final = df_final.drop_duplicates(subset=['FOLIO_LIMPIO'], keep='first')
    stats['duplicados_omitidos'] += (duplicados_antes - len(df_final))

    if 'FECHA_SORT' in df_final.columns:
        df_final = df_final.drop(columns=['FECHA_SORT'])

    if 'TECNICO_ORIGINAL' in df_final.columns:
        for _, r in df_final.iterrows():
            if str(r.get('TECNICO_ORIGINAL','')).strip() not in ['', 'NAN', 'NONE'] and str(r.get('TECNICO_ORIGINAL','')).strip() != str(r.get('TECNICO','')).strip():
                auditoria_nombres.append({
                    'TABLA': nombre_tabla.replace('SOLICITUD_SERVICIOS_', ''), 
                    'PASADO': str(r['TECNICO_ORIGINAL']).strip(), 
                    'NUEVO': str(r['TECNICO']).strip()
                })

    for col in ['ODT_FOLIO','TECNICO','COMERCIO','POBLACION','PLAZA_DEL_SERVICIO','CP','VISITA','PROCESO']:
        if col not in df_final.columns:
            df_final[col] = ''
    if 'VISITA' in df_final.columns and pd.api.types.is_datetime64_any_dtype(df_final['VISITA']):
        df_final['VISITA'] = df_final['VISITA'].dt.day
    df_final['VISITA'] = pd.to_numeric(df_final['VISITA'], errors='coerce').fillna(1).astype(int)

    # --- DETECTAR CAMBIOS DE ESTATUS (MOVIMIENTOS ENTRE TABLAS) ---
    tablas_map = {
        "SOLICITUD_SERVICIOS_ATENDIDOS": "ATENDIDO",
        "SOLICITUD_SERVICIOS_PENDIENTES": "PENDIENTE",
        "SOLICITUD_SERVICIOS_CANCELADOS": "CANCELADO"
    }
    estatus_nuevo = tablas_map.get(nombre_tabla, nombre_tabla)
    folios_set = set(df_final['FOLIO_LIMPIO'].dropna().astype(str).tolist())
    folios_origen = {}
    
    if folios_set and lista_mov is not None:
        folios_list = list(folios_set)
        for tabla_chk, estatus_ant in tablas_map.items():
            if tabla_chk == nombre_tabla:
                continue
            for i in range(0, len(folios_list), 1000):
                lote = folios_list[i:i+1000]
                ph = ','.join('?' * len(lote))
                sql_chk = f"SELECT FOLIO_UNICO FROM {tabla_chk} WHERE REPLACE(LTRIM(RTRIM(UPPER(FOLIO_UNICO))), '.0', '') IN ({ph})"
                try:
                    cursor.execute(sql_chk, lote)
                    for row in cursor.fetchall():
                        f = normalizar_folio_brutal(row[0])
                        if f and f not in folios_origen:
                            folios_origen[f] = estatus_ant
                except Exception:
                    pass
    # --------------------------------------------------------------

    sql_delete = f"DELETE FROM {nombre_tabla} WHERE REPLACE(LTRIM(RTRIM(UPPER(FOLIO_UNICO))), '.0', '') = ?"
    sql_insert = f"""
        INSERT INTO {nombre_tabla} 
        (FOLIO_UNICO, ODT_FOLIO, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP, VISITA, PROCESO)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    total = len(df_final)
    progress = st.empty()
    progress.text(f"🔥 {nombre_tabla}: Iniciando carga brutal de {total} registros...")

    lote_size = 100
    exitosos = 0
    fallidos = 0

    try:
        conn.autocommit = False

        for idx, (_, r) in enumerate(df_final.iterrows()):
            folio = r['FOLIO_LIMPIO']

            if idx % 50 == 0:
                progress.text(f"⚙️ {nombre_tabla}: Procesando {idx}/{total} | ✅ {exitosos} | ❌ {fallidos}")

            # Registrar movimiento de estatus si aplica
            if folio in folios_origen and lista_mov is not None:
                lista_mov.append({
                    'FOLIO_UNICO': folio,
                    'ESTATUS_ANTERIOR': folios_origen[folio],
                    'ESTATUS_NUEVO': estatus_nuevo,
                    'MOTIVO': 'Cambio de estatus por carga Ingenico'
                })

            try:
                cursor.execute(sql_delete, (folio,))

                params = (
                    folio, str(r['ODT_FOLIO']), str(r['TECNICO']), str(r['COMERCIO']),
                    str(r['POBLACION']), str(r['PLAZA_DEL_SERVICIO']), str(r['CP']),
                    int(r['VISITA']), str(r['PROCESO'])
                )

                cursor.execute(sql_insert, params)
                exitosos += 1

                stats['insertados'] += 1
                if 'ATENDIDOS' in nombre_tabla: stats['ins_at'] += 1
                elif 'PENDIENTES' in nombre_tabla: stats['ins_pe'] += 1
                else: stats['ins_ca'] += 1

                if exitosos % lote_size == 0:
                    conn.commit()

            except Exception as e:
                fallidos += 1
                error_msg = str(e)[:200]
                lista_omi.append({
                    'FOLIO_UNICO': folio,
                    'ESTATUS_ORIGINAL': nombre_tabla.replace('SOLICITUD_SERVICIOS_', ''),
                    'MOTIVO': f'Error DELETE+INSERT: {error_msg}'
                })
                if fallidos % lote_size == 0:
                    conn.rollback()

        conn.commit()
        progress.empty()

        if fallidos > 0:
            st.warning(f"⚠️ {nombre_tabla}: {fallidos} de {total} fallaron. Revisa 'Omitidos'.")
        else:
            st.success(f"✅ {nombre_tabla}: {exitosos} registros insertados/reemplazados con exito.")

    except Exception as e:
        conn.rollback()
        progress.empty()
        raise RuntimeError(f"💥 Fallo total en {nombre_tabla}: {e}")
    finally:
        cursor.close()
        conn.autocommit = True


# ==============================================================
# CLASIFICADOR BRUTAL: TODO va a algún lado, desconocido = CANCELADOS
# ==============================================================
def clasificar_y_procesar_ingenico(df_citronella, conn_sql, stats, auditoria, lista_mov, lista_omi, lista_hist):
    df_citronella.columns = [limpiar_texto(col) for col in df_citronella.columns]

    df_citronella = df_citronella.rename(columns={
        'NUMERO DE VISITAS': 'VISITA', 'NUMERO VISITAS': 'VISITA', 'VISITAS': 'VISITA',
        'ODT': 'FOLIO_UNICO', 'ESTATUS DEL TICKET': 'ESTATUS',
        'CODIGO POSTAL': 'CP', 'POBLACION NEGOCIO': 'POBLACION', 'ZONA': 'PLAZA_DEL_SERVICIO'
    })

    validar_esquema(df_citronella, ['FOLIO_UNICO', 'TECNICO', 'ESTATUS'], "INGENICO")

    for col in ['FOLIO_UNICO','TECNICO','ESTATUS','COMERCIO']:
        if col not in df_citronella.columns:
            df_citronella[col] = ''

    for col in ['FOLIO_UNICO','TECNICO','ESTATUS','COMERCIO','POBLACION','PLAZA_DEL_SERVICIO','CP']:
        if col in df_citronella.columns:
            df_citronella[col] = df_citronella[col].apply(limpiar_texto)

    df_citronella['TECNICO_ORIGINAL'] = df_citronella['TECNICO']
    df_citronella['TECNICO'] = df_citronella['TECNICO'].apply(corregir_nombre_fuzzy)

    if 'CP' in df_citronella.columns:
        df_citronella['CP'] = df_citronella['CP'].astype(str).replace(r'\.0$', '', regex=True).str.strip().str[:10]

    df_citronella['COMERCIO'] = df_citronella['COMERCIO'].replace(r'N\s*\.\s*N', 'N.N', regex=True)
    df_citronella['COMERCIO'] = df_citronella['COMERCIO'].replace(['', 'NAN', 'NONE', '<NA>', 'N.N', 'N/A', 'NULL', 'NAT'], 'SIN DATO')
    df_citronella['COMERCIO'] = df_citronella['COMERCIO'].fillna('SIN DATO')

    if 'VISITA' in df_citronella.columns and pd.api.types.is_datetime64_any_dtype(df_citronella['VISITA']):
        df_citronella['VISITA'] = df_citronella['VISITA'].dt.day
    df_citronella['VISITA'] = pd.to_numeric(df_citronella.get('VISITA', 1), errors='coerce').fillna(1).astype(int)

    df_citronella['ODT_FOLIO'] = df_citronella['FOLIO_UNICO']
    df_citronella['PROCESO'] = 'INGENICO'

    stats['total_excel'] = len(df_citronella)

    estatus_atendidos = ["HISTORICO - EXITO", "HISTORICO - RECHAZO", "CERRADO", "CERRADO CON RECHAZO"]
    estatus_pendientes = ["ASIGNADO Y CONFIRMADO", "EN PROCESO", "EN TRASLADO", "PENDIENTE POR ASIGNAR", 
                          "PENDIENTE POR CONFIRMACION", "SITUACION ANORMAL"]
    estatus_cancelados = ["CANCELADO"]

    df_at = df_citronella[df_citronella['ESTATUS'].isin(estatus_atendidos)].copy()
    df_pe = df_citronella[df_citronella['ESTATUS'].isin(estatus_pendientes)].copy()
    df_ca = df_citronella[~df_citronella['ESTATUS'].isin(estatus_atendidos + estatus_pendientes)].copy()

    desconocidos = len(df_ca[~df_citronella['ESTATUS'].isin(estatus_cancelados)])
    if desconocidos > 0:
        st.info(f"📌 {desconocidos} registros con estatus desconocido fueron forzados a CANCELADOS")
        for _, row in df_ca[~df_citronella['ESTATUS'].isin(estatus_cancelados)].iterrows():
            lista_omi.append({
                'FOLIO_UNICO': row['FOLIO_UNICO'],
                'ESTATUS_ORIGINAL': row.get('ESTATUS', 'DESCONOCIDO'),
                'MOTIVO': 'Estatus desconocido -> Forzado a CANCELADOS'
            })

    fuerza_bruta_sql(df_at, "SOLICITUD_SERVICIOS_ATENDIDOS", stats, auditoria, lista_mov, lista_omi, lista_hist, conn_sql, 'INGENICO')
    fuerza_bruta_sql(df_pe, "SOLICITUD_SERVICIOS_PENDIENTES", stats, auditoria, lista_mov, lista_omi, lista_hist, conn_sql, 'INGENICO')
    fuerza_bruta_sql(df_ca, "SOLICITUD_SERVICIOS_CANCELADOS", stats, auditoria, lista_mov, lista_omi, lista_hist, conn_sql, 'INGENICO')


# ==============================================================
# FUNCION: ACTUALIZAR REGISTROS (PARCHADO AUTOMATICO)
# ==============================================================
def ejecutar_actualizacion_automatica(df, conn_sql):
    cursor = conn_sql.cursor()
    filas_actualizadas_sup = 0
    filas_actualizadas_viat = 0
    registros_actualizados = []  # NUEVO: tracking de folios actualizados
    
    try:
        df.columns = [limpiar_texto(col) for col in df.columns]
        
        df = df.rename(columns={
            'NUMERO DE VISITAS': 'VISITA',
            'NUMERO VISITAS': 'VISITA',
            'VISITAS': 'VISITA',
            'POBLACION NEGOCIO': 'POBLACION',
            'ZONA': 'PLAZA_DEL_SERVICIO',
            'CODIGO POSTAL': 'CP',
            'ESTATUS DEL TICKET': 'ESTATUS_DEL_SERVICIO'
        })
        
        df['FOLIO_UNICO'] = df['ODT'].astype(str).str.replace(r'\.0$', '', regex=True).str.strip()
        
        if 'VISITA' in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df['VISITA']):
                df['VISITA'] = df['VISITA'].dt.day
            df['VISITA'] = pd.to_numeric(df['VISITA'], errors='coerce').fillna(1).astype(int)
        else:
            df['VISITA'] = 1

        def mapear_estatus_ingenico(estatus):
            e = limpiar_texto(str(estatus))
            atendidos = ["HISTORICO - EXITO", "HISTORICO - RECHAZO", "CERRADO", "CERRADO CON RECHAZO"]
            pendientes = ["ASIGNADO Y CONFIRMADO", "EN PROCESO", "EN TRASLADO", "PENDIENTE POR ASIGNAR", 
                          "PENDIENTE POR CONFIRMACION", "SITUACION ANORMAL"]
            cancelados = ["CANCELADO"]
            if e in atendidos:
                return "ATENDIDO"
            elif e in pendientes:
                return "PENDIENTE"
            elif e in cancelados:
                return "CANCELADO"
            else:
                return "CANCELADO"
        
        df['ESTATUS_DEL_SERVICIO'] = df['ESTATUS_DEL_SERVICIO'].apply(mapear_estatus_ingenico)

        col_fecha = 'FECHA DE CREACION' if 'FECHA DE CREACION' in df.columns else None
        if col_fecha:
            df['FECHA_SORT'] = pd.to_datetime(df[col_fecha], errors='coerce')
        else:
            df['FECHA_SORT'] = pd.NaT

        def prioridad_desempate_ingenico(estatus):
            if estatus == "ATENDIDO":
                return 1
            else:
                return 2
        
        df['PRIORIDAD_ESTATUS'] = df['ESTATUS_DEL_SERVICIO'].apply(prioridad_desempate_ingenico)
        df = df.sort_values(
            by=['FOLIO_UNICO', 'PRIORIDAD_ESTATUS', 'FECHA_SORT'], 
            ascending=[True, True, False]
        )
        df = df.drop_duplicates(subset=['FOLIO_UNICO'], keep='first')

        if 'CP' in df.columns:
            df['CP'] = df['CP'].astype(str).replace(r'\.0$', '', regex=True).str.strip().str[:10]
        else: 
            df['CP'] = ''

        if 'COMERCIO' in df.columns:
            df['COMERCIO'] = df['COMERCIO'].astype(str).str.replace(r'N\s*\.\s*N', 'N.N', regex=True)
            valores_vacios = ['', 'NAN', 'NONE', '<NA>', 'N.N', 'N/A', 'NULL', 'NAT']
            df['COMERCIO'] = df['COMERCIO'].replace(valores_vacios, 'SIN DATO')
            df['COMERCIO'] = df['COMERCIO'].fillna('SIN DATO')
        else:
            df['COMERCIO'] = 'SIN DATO'
            
        columnas_requeridas = ['COMERCIO', 'POBLACION', 'PLAZA_DEL_SERVICIO', 'CP', 'VISITA', 'ESTATUS_DEL_SERVICIO']
        for col in columnas_requeridas:
            if col not in df.columns:
                df[col] = ''
                
        sql_update_sup_exacto = """
            UPDATE SOLICITUD_SERVICIOS_SUPERVISORES 
            SET COMERCIO=?, POBLACION=?, PLAZA_DEL_SERVICIO=?, CP=?, VISITA=?, ESTATUS_DEL_SERVICIO=?
            WHERE FOLIO_UNICO=?
        """
        
        sql_update_viat_exacto = """
            UPDATE VIATICOS_FINAL 
            SET COMERCIO=?, POBLACION=?, PLAZA_DEL_SERVICIO=?, CP=?, VISITA=?, ESTATUS_DEL_SERVICIO=?
            WHERE FOLIO_UNICO=?
        """
        
        sql_update_sup_sufijo = """
            UPDATE SOLICITUD_SERVICIOS_SUPERVISORES 
            SET COMERCIO=?, POBLACION=?, PLAZA_DEL_SERVICIO=?, CP=?, VISITA=?, ESTATUS_DEL_SERVICIO=?
            WHERE FOLIO_UNICO LIKE ? AND FOLIO_UNICO != ?
        """
        
        sql_update_viat_sufijo = """
            UPDATE VIATICOS_FINAL 
            SET COMERCIO=?, POBLACION=?, PLAZA_DEL_SERVICIO=?, CP=?, VISITA=?, ESTATUS_DEL_SERVICIO=?
            WHERE FOLIO_UNICO LIKE ? AND FOLIO_UNICO != ?
        """

        for index, row in df.iterrows():
            folio = row['FOLIO_UNICO']
            params = (
                str(row['COMERCIO'])[:255], 
                str(row['POBLACION'])[:255], 
                str(row['PLAZA_DEL_SERVICIO'])[:100], 
                str(row['CP'])[:10], 
                int(row['VISITA']) if row['VISITA'] != '' else 1, 
                str(row['ESTATUS_DEL_SERVICIO'])[:100]
            )
            
            # EXACTO - SUPERVISORES
            cursor.execute(sql_update_sup_exacto, params + (folio,))
            if cursor.rowcount > 0:
                filas_actualizadas_sup += cursor.rowcount
                registros_actualizados.append({
                    'FOLIO_UNICO': folio,
                    'TABLA': 'SUPERVISORES',
                    'TIPO_MATCH': 'EXACTO',
                    'ESTATUS_NUEVO': row['ESTATUS_DEL_SERVICIO']
                })
                
            # EXACTO - VIATICOS
            cursor.execute(sql_update_viat_exacto, params + (folio,))
            if cursor.rowcount > 0:
                filas_actualizadas_viat += cursor.rowcount
                registros_actualizados.append({
                    'FOLIO_UNICO': folio,
                    'TABLA': 'VIATICOS_FINAL',
                    'TIPO_MATCH': 'EXACTO',
                    'ESTATUS_NUEVO': row['ESTATUS_DEL_SERVICIO']
                })
            
            patron_sufijo = f"{folio}-%"
            
            # SUFIJO - SUPERVISORES
            cursor.execute(sql_update_sup_sufijo, params + (patron_sufijo, folio))
            if cursor.rowcount > 0:
                filas_actualizadas_sup += cursor.rowcount
                registros_actualizados.append({
                    'FOLIO_UNICO': folio,
                    'TABLA': 'SUPERVISORES',
                    'TIPO_MATCH': 'SUFIJO',
                    'ESTATUS_NUEVO': row['ESTATUS_DEL_SERVICIO']
                })
                
            # SUFIJO - VIATICOS
            cursor.execute(sql_update_viat_sufijo, params + (patron_sufijo, folio))
            if cursor.rowcount > 0:
                filas_actualizadas_viat += cursor.rowcount
                registros_actualizados.append({
                    'FOLIO_UNICO': folio,
                    'TABLA': 'VIATICOS_FINAL',
                    'TIPO_MATCH': 'SUFIJO',
                    'ESTATUS_NUEVO': row['ESTATUS_DEL_SERVICIO']
                })

        conn_sql.commit()
        
        return filas_actualizadas_sup, filas_actualizadas_viat, df['ESTATUS_DEL_SERVICIO'].value_counts().to_dict(), registros_actualizados
        
    except Exception as e:
        conn_sql.rollback()
        raise e
    finally:
        cursor.close()


# ==============================================================
# TABS DE LA APLICACION
# ==============================================================
tab_ingenico = st.tabs(["📊 INGENICO (Excel)"])[0]

with tab_ingenico:
    st.subheader("Carga de Archivo Citronella (Ingenico)")
    archivo_ingenico = st.file_uploader("📂 Selecciona el archivo Excel (.xlsx)", type=['xlsx', 'xls'], key="up_ingenico")

    if archivo_ingenico is not None:
        for key in ['excel_mov_ing', 'excel_omi_ing']:
            if key in st.session_state:
                del st.session_state[key]

        if st.button("🔥 PROCESAR INGENICO (MODO BRUTAL)", type="primary", use_container_width=True, key="btn_ing"):
            with st.spinner('🔥 Eliminando e insertando todo de nuevo...'):
                lista_mov_ing, auditoria_nombres_ing, lista_hist_ing, lista_omitidos_ing = [], [], [], []
                estadisticas = {k: 0 for k in ['insertados', 'actualizados', 'movidos', 'ignorados', 'ins_at', 'ins_pe', 'ins_ca', 'total_excel', 'duplicados_omitidos', 'estatus_desconocido', 'folios_fantasma']}
                conn_sql = pyodbc.connect(conn_str_sql)

                try:
                    df_citronella = pd.read_excel(archivo_ingenico)

                    ok_sp_ing = False
                    resultado_sp_ing = None

                    clasificar_y_procesar_ingenico(df_citronella, conn_sql, estadisticas, auditoria_nombres_ing, lista_mov_ing, lista_omitidos_ing, lista_hist_ing)

                    with st.spinner('🧹 Ejecutando limpieza cruzada de folios...'):
                        ok_sp_ing, resultado_sp_ing = ejecutar_sp_limpieza_cruzada(conn_sql)
                        if ok_sp_ing:
                            st.success("🧹 Limpieza cruzada ejecutada: Supervisores > Atendidos > Pendientes > Cancelados.")
                        else:
                            st.warning(f"⚠️ El SP de limpieza cruzada falló: {resultado_sp_ing}")

                    # ============================================================
                    # ACTUALIZACION AUTOMATICA DE REGISTROS EXISTENTES
                    # ============================================================
                    with st.spinner('🔄 Actualizando registros existentes en Supervisores y Viaticos...'):
                        try:
                            df_update = pd.read_excel(archivo_ingenico)
                            sup_upd, viat_upd, dist_estatus, lista_reg_upd = ejecutar_actualizacion_automatica(
                                df_update, conn_sql
                            )
                            st.success(f"✅ Actualizacion automatica completada: {sup_upd} en Supervisores, {viat_upd} en Viaticos.")
                            if dist_estatus:
                                cols_upd = st.columns(len(dist_estatus))
                                emoji = {"ATENDIDO":"🟢", "PENDIENTE":"🟠", "CANCELADO":"🔴"}
                                for idx, (est, cnt) in enumerate(dist_estatus.items()):
                                    cols_upd[idx].metric(f"{emoji.get(est,'⚪')} {est}", f"{cnt:,}")
                            
                            # Guardar el Excel con los registros actualizados de SUP/VIAT
                            if lista_reg_upd:
                                out_m = io.BytesIO()
                                pd.DataFrame(lista_reg_upd).to_excel(out_m, index=False)
                                st.session_state['excel_mov_ing'] = out_m.getvalue()
                        except Exception as e_upd:
                            st.warning(f"⚠️ La actualizacion automatica tuvo un problema: {e_upd}")

                    st.balloons()
                    st.success("🔥 INGENICO: Base reemplazada completamente. Todo lo del Excel esta en SQL.")

                    if st.session_state.rol_backend == "METRICAS":
                        st.write("<br>", unsafe_allow_html=True)
                        st.markdown("### 📊 Radiografia de la Carga (Interno)")

                        c1, c2, c3 = st.columns(3)
                        c1.metric("Filas en el Archivo", f"{estadisticas['total_excel']:,}")
                        c2.metric("Duplicados Limpiados", f"-{estadisticas.get('duplicados_omitidos', 0):,}")
                        c3.metric("Estatus Desconocido -> Cancelados", f"-{estadisticas['estatus_desconocido']:,}")

                        st.markdown("#### 📥 Inserciones Reales (DELETE + INSERT)")
                        c4, c5, c6, c7 = st.columns(4)
                        c4.metric("Nuevos Atendidos", f"+{estadisticas['ins_at']:,}")
                        c5.metric("Nuevos Pendientes", f"+{estadisticas['ins_pe']:,}")
                        c6.metric("Nuevos Cancelados", f"+{estadisticas['ins_ca']:,}")
                        c7.metric("Total Insertados (Reales)", f"+{estadisticas['insertados']:,}")

                        c8, c9, c10 = st.columns(3)
                        c8.metric("Registros Actualizados", f"{estadisticas['actualizados']:,}")
                        c9.metric("Movidos de Estatus", f"{estadisticas['movidos']:,}")
                        c10.metric("Ignorados", f"{estadisticas['ignorados']:,}")

                        if lista_omitidos_ing:
                            out_o = io.BytesIO(); pd.DataFrame(lista_omitidos_ing).to_excel(out_o, index=False); st.session_state['excel_omi_ing'] = out_o.getvalue()

                except Exception as e: 
                    st.error(f"❌ Error critico Pipeline Ingenico: {e}")
                    import traceback
                    st.code(traceback.format_exc())
                finally: 
                    conn_sql.close()

        st.write("<br>", unsafe_allow_html=True)
        col_dl_1, col_dl_2 = st.columns(2)
        with col_dl_1:
            if 'excel_mov_ing' in st.session_state:
                st.download_button("📝 Descargar Registros Actualizados (Sup/Viat)", data=st.session_state['excel_mov_ing'], file_name="Registros_Actualizados_Supervisores_Viaticos.xlsx", type="secondary", use_container_width=True, key="dl_mov_ing")
        with col_dl_2:
            if 'excel_omi_ing' in st.session_state and st.session_state.rol_backend == "METRICAS":
                st.download_button("🚨 Descargar Omitidos y Motivos", data=st.session_state['excel_omi_ing'], file_name="Omitidos_y_Motivos_Ingenico.xlsx", type="primary", use_container_width=True, key="dl_omi_ing")