# ==============================================================================
# ARCHIVO: 7_Corregir_viaticos.py (CORRECCIÓN EN SOLICITUD + PRE-AUTORIZADOS)
# ==============================================================================
import pyodbc
import pandas as pd
import streamlit as st
import base64
import os
import re
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

# =========================================
# 1. CONFIGURACIÓN Y CONEXIÓN
# =========================================
st.set_page_config(page_title="OMER - Corrección de Folios", page_icon="✏️", layout="wide")

TZ_MEX = timezone(timedelta(hours=-6))

def ahora_mexico():
    return datetime.now(TZ_MEX)

load_dotenv("CONTRASEÑAS.env", override=True)

server = os.getenv("SQL_SERVER_1")
database = os.getenv("SQL_DATABASE_1")
username = os.getenv("SQL_USER_1")
password = os.getenv("SQL_PASSWORD_1")
pass_finanzas = os.getenv("PASS_FINANZAS")

driver = "{ODBC Driver 17 for SQL Server}"
conn_str = f"DRIVER={driver};SERVER=tcp:{server},1433;DATABASE={database};UID={username};PWD={password};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"

# =========================================
# 2. DISEÑO CORPORATIVO
# =========================================
ruta_logo = "assets/logo_omer_desarrollo_finanzas.jpg"

def obtener_base64_imagen(ruta):
    try:
        with open(ruta, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode()
    except Exception:
        return ""

logo_b64 = obtener_base64_imagen(ruta_logo)

st.markdown(f"""
    <style>
        header[data-testid="stHeader"] {{ display: none !important; visibility: hidden !important; }}
        .stApp {{
            background-image: linear-gradient(rgba(10,15,30,0.88), rgba(10,15,30,0.88)), url("data:image/jpeg;base64,{logo_b64}");
            background-size: cover; background-position: center; background-repeat: no-repeat; background-attachment: fixed;
        }}
        .block-container {{ background: rgba(20,25,45,0.70) !important; padding: 2rem; padding-top: 1.5rem !important; border-radius: 12px; }}
        h1, h2, h3, h4, h5, h6 {{ color: white !important; }}
        p, label, span {{ color: #e5e7eb !important; }}
        input, textarea, select {{ background-color: rgba(255,255,255,0.95) !important; color: black !important; border-radius: 8px !important; }}
        .stButton > button, div[data-testid="stFormSubmitButton"] > button {{
            background-color: #e11d48 !important; color: white !important; border-radius: 8px !important; border: none !important; font-weight: bold !important; transition: 0.2s ease;
        }}
        .stButton > button:hover, div[data-testid="stFormSubmitButton"] > button:hover {{ background-color: #be123c !important; }}
        .stButton > button:active, div[data-testid="stFormSubmitButton"] > button:active {{ background-color: #16a34a !important; color: white !important; }}
        .firma-desarrollador {{ position: fixed; bottom: 12px; right: 18px; font-size: 12px; color: #f1f5f9; font-family: 'Courier New', monospace; font-weight: bold; background-color: rgba(0,0,0,0.6); padding: 6px 12px; border-radius: 6px; z-index: 999; }}
        .odt-card {{ background-color: rgba(30,35,55,0.60); border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; padding: 1rem; margin-bottom: 1rem; }}
    </style>
    <div class='firma-desarrollador'>Desarrollado por: Ing. Jose Diego Fernandez Avila</div>
""", unsafe_allow_html=True)

# =========================================
# 3. CATÁLOGOS
# =========================================
@st.cache_data(ttl=600)
def cargar_catalogos():
    tecnicos_por_plaza = {}
    todos_los_tecnicos = []
    usuarios_admin = {}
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
            if plaza and plaza != 'NONE' and tecnico and tecnico != 'NONE':
                if plaza not in tecnicos_por_plaza:
                    tecnicos_por_plaza[plaza] = []
                tecnicos_por_plaza[plaza].append(tecnico)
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
        if 'conn' in locals():
            conn.close()
    return tecnicos_por_plaza, todos_los_tecnicos, usuarios_admin

tecnicos_por_plaza, lista_global_tecnicos, usuarios_dict = cargar_catalogos()

def formatear_gerente(nombre):
    if not nombre:
        return nombre
    nombre_upper = str(nombre).upper()
    if "ARAUJO" in nombre_upper:
        return "CARLOS ARAUJO"
    if "SANCHEZ" in nombre_upper:
        return "LUIS SANCHEZ"
    return nombre_upper

# =========================================
# 4. LOGIN
# =========================================
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.write("<br><br>", unsafe_allow_html=True)
    st.markdown("<h1 style='text-align: center; color: #38bdf8 !important;'>🔐 OMER CORRECCIÓN DE VIÁTICOS</h1>", unsafe_allow_html=True)
    st.divider()

    with st.container():
        rol_sel = st.selectbox("Puesto:", ["", "SUPERVISOR", "GERENTE", "DIRECTOR", "FINANZAS"])
        if rol_sel:
            if rol_sel == "FINANZAS":
                st.text_input("Nombre:", value="FINANZAS", disabled=True)
                pwd = st.text_input("Contraseña:", type="password")
                if st.button("INGRESAR AL SISTEMA", type="primary", use_container_width=True):
                    if pwd == pass_finanzas:
                        st.session_state.logged_in = True
                        st.session_state.usuario_actual = "FINANZAS"
                        st.session_state.rol = "FINANZAS"
                        st.session_state.jefe = "N/A"
                        st.rerun()
                    else:
                        st.error("❌ Credenciales incorrectas.")
            else:
                lista = sorted([nom for nom, dat in usuarios_dict.items() if dat['rol'] == rol_sel or (rol_sel == 'SUPERVISOR' and dat.get('es_dual', False))])
                u_sel = st.selectbox("Nombre:", [""] + lista)
                pwd = st.text_input("Contraseña:", type="password")
                if st.button("INGRESAR AL SISTEMA", type="primary", use_container_width=True):
                    if u_sel and pwd == usuarios_dict[u_sel]['password']:
                        st.session_state.logged_in = True
                        st.session_state.usuario_actual = u_sel
                        if usuarios_dict[u_sel].get('es_dual', False):
                            st.session_state.rol = 'GERENTE'
                        else:
                            st.session_state.rol = usuarios_dict[u_sel]['rol']
                        st.session_state.jefe = usuarios_dict[u_sel]['jefe_inmediato']
                        st.rerun()
                    else:
                        st.error("❌ Credenciales incorrectas.")

# =========================================
# 5. PANTALLA PRINCIPAL
# =========================================
else:
    # ---------------------------------------------------------
    # 5.0 RESUMEN FLASH (se muestra una sola vez tras guardar)
    # ---------------------------------------------------------
    if 'resultados_guardado' in st.session_state:
        st.markdown("""
            <div style='background-color: rgba(22,163,74,0.15); border: 2px solid #16a34a; border-radius: 12px; padding: 20px; margin-bottom: 20px;'>
                <h3 style='color: #86efac !important; margin-top: 0;'>📋 RESUMEN DE LA ÚLTIMA OPERACIÓN</h3>
        """, unsafe_allow_html=True)
        
        exitosos = [r for r in st.session_state.resultados_guardado if r['status'] == 'success']
        errores_proc = [r for r in st.session_state.resultados_guardado if r['status'] == 'error']
        
        if exitosos:
            st.success(f"**✅ {len(exitosos)} ODT(s) guardada(s) correctamente:**")
            for r in exitosos:
                # Color según destino
                if "FINANZAS" in r['msg']:
                    st.info(f"• **{r['folio']}**: {r['msg']}")
                elif "GERENTE" in r['msg']:
                    st.warning(f"• **{r['folio']}**: {r['msg']}")
                elif "DIRECTOR" in r['msg']:
                    st.error(f"• **{r['folio']}**: {r['msg']}")
                else:
                    st.write(f"• **{r['folio']}**: {r['msg']}")
        
        if errores_proc:
            st.error(f"**❌ {len(errores_proc)} ODT(s) con errores (no se guardaron):**")
            for r in errores_proc:
                st.warning(f"• **{r['folio']}**: {r['msg']}")
        
        st.markdown("</div>", unsafe_allow_html=True)
        st.caption("🔄 Página refrescada. Puedes realizar una nueva búsqueda abajo.")
        st.divider()
        del st.session_state['resultados_guardado']

    # ---------------------------------------------------------
    # 5.1 HEADER
    # ---------------------------------------------------------
    col1, col2 = st.columns([4, 1])
    with col1:
        st.header("✏️ MÓDULO DE CORRECCIÓN DE VIÁTICOS")
        st.caption(f"🛡️ **Rol:** {st.session_state.rol} | 👤 **Usuario:** {st.session_state.usuario_actual}")
    with col2:
        st.write("<br>", unsafe_allow_html=True)
        if st.button("🚪 Cerrar Sesión", use_container_width=True):
            st.session_state.logged_in = False
            for k in ['corr_odts_validas', 'corr_errores', 'corr_odt_sel', 'resultados_guardado']:
                if k in st.session_state:
                    del st.session_state[k]
            st.rerun()

    st.divider()

    # ---------------------------------------------------------
    # 5.2 BÚSQUEDA MÚLTIPLE (SOLICITUD + PRE-AUTORIZADOS)
    # ---------------------------------------------------------
    st.subheader("🔎 BUSCAR ODTs PARA CORRECCIÓN")

    st.markdown("""
    <div style='background-color: rgba(225,29,72,0.15); border: 2px solid #e11d48; border-radius: 10px; padding: 15px; margin-bottom: 15px;'>
        <p style='color: #fca5a5 !important; font-size: 1.1rem; font-weight: bold; margin: 0;'>
            ⚠️ IMPORTANTE: SOLO SE MUESTRAN LAS ODTs QUE AÚN NO HAN SIDO AUDITADAS POR FINANZAS.<br>
            <span style='color: #fecaca !important; font-size: 0.95rem; font-weight: normal;'>
            UNA VEZ QUE FINANZAS AUDITA UN VIÁTICO, YA NO PUEDE SER CORREGIDO DESDE ESTE MÓDULO.
            </span>
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.caption("PEGA LOS FOLIOS SEPARADOS POR COMAS O SALTOS DE LÍNEA.")

    with st.form("form_busqueda_corr"):
        f_in = st.text_area("FOLIOS ÚNICOS:", height=100, placeholder="Ejemplo: 12052600137, 12052600138, 12052600139")
        c1, c2, c3 = st.columns([1, 1, 1])
        with c2:
            btn_buscar = st.form_submit_button("🔍 BUSCAR EN BASE DE DATOS", use_container_width=True, type="primary")

    if btn_buscar and f_in:
        folios_crudos = [f.strip() for f in re.split(r',|\n', f_in) if f.strip()]
        folios = list(dict.fromkeys(folios_crudos))
        odts_encontradas = []
        errores = []

        rol_user = st.session_state.rol
        user_name = st.session_state.usuario_actual

        try:
            conn = pyodbc.connect(conn_str)
            cursor = conn.cursor()

            for f_limpio in folios:
                folio_exacto = f_limpio

                cursor.execute("""
                    SELECT COUNT(*) FROM VIATICOS_FINAL 
                    WHERE FOLIO_UNICO = ?
                """, (folio_exacto,))
                
                if cursor.fetchone()[0] > 0:
                    errores.append(f"🛑 {folio_exacto}: YA FUE AUDITADO POR FINANZAS. NO SE PUEDE CORREGIR.")
                    continue

                # Buscar en SOLICITUD (con filtro de rol)
                q1 = f"""
                    SELECT FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP,
                           PROCESO, VISITA, ESTATUS_DEL_SERVICIO, CORTE, FECHA, CATEGORIA, TRANSPORTE, KM,
                           CAMION, TAXI, GASOLINA, CASETAS, COMIDA, HOSPEDAJE, RENTA_AUTOMOVIL,
                           TIEMPO_TRASLADO, COMENTARIOS, TOTAL, GERENTE, SOLICITUD_REALIZADA, SUPERVISOR,
                           NUMERO_DE_VECES_VIATICADO, AUTORIZA
                    FROM SOLICITUD_SERVICIOS_SUPERVISORES
                    WHERE FOLIO_UNICO = ?
                """
                p1 = [folio_exacto]
                
                if rol_user == 'SUPERVISOR':
                    q1 += " AND SUPERVISOR = ?"
                    p1.append(user_name)
                elif rol_user == 'GERENTE':
                    ger_filtro = formatear_gerente(user_name)
                    q1 += " AND GERENTE = ?"
                    p1.append(ger_filtro)

                cursor.execute(q1, p1)
                row = cursor.fetchone()
                if row:
                    cols = [desc[0] for desc in cursor.description]
                    odts_encontradas.append({
                        'base_folio': folio_exacto,
                        'data': dict(zip(cols, row)),
                        'tabla_origen': 'SOLICITUD_SERVICIOS_SUPERVISORES'
                    })
                    continue

                # Buscar en PRE-AUTORIZADOS (SIN filtro de rol)
                q2 = f"""
                    SELECT FOLIO_UNICO, CASO, BLMID, TECNICO, COMERCIO, POBLACION, PLAZA_DEL_SERVICIO, CP,
                           PROCESO, VISITA, ESTATUS_DEL_SERVICIO, CORTE, FECHA, CATEGORIA, TRANSPORTE, KM,
                           CAMION, TAXI, GASOLINA, CASETAS, COMIDA, HOSPEDAJE, RENTA_AUTOMOVIL,
                           TIEMPO_TRASLADO, COMENTARIOS, TOTAL, GERENTE, SOLICITUD_REALIZADA, SUPERVISOR,
                           NUMERO_DE_VECES_VIATICADO, AUTORIZA
                    FROM VIATICOS_PRE_AUTORIZADOS
                    WHERE FOLIO_UNICO = ?
                """
                p2 = [folio_exacto]

                cursor.execute(q2, p2)
                row = cursor.fetchone()
                if row:
                    cols = [desc[0] for desc in cursor.description]
                    odts_encontradas.append({
                        'base_folio': folio_exacto,
                        'data': dict(zip(cols, row)),
                        'tabla_origen': 'VIATICOS_PRE_AUTORIZADOS'
                    })
                    continue

                errores.append(f"❌ {folio_exacto}: NO ENCONTRADO O NO TIENES PERMISOS PARA EDITARLO.")

        except Exception as e:
            st.error(f"Error de conexión: {e}")
        finally:
            if 'conn' in locals():
                conn.close()

        st.session_state.corr_odts_validas = odts_encontradas
        st.session_state.corr_errores = errores
        st.session_state.corr_odt_sel = None

    if st.session_state.get('corr_errores'):
        for err in st.session_state.corr_errores:
            st.error(err)

    if st.session_state.get('corr_odts_validas'):
        validas = st.session_state.corr_odts_validas
        N = len(validas)

        n_solicitud = sum(1 for v in validas if v['tabla_origen'] == 'SOLICITUD_SERVICIOS_SUPERVISORES')
        n_pre = sum(1 for v in validas if v['tabla_origen'] == 'VIATICOS_PRE_AUTORIZADOS')

        st.success(f"✅ **{N} ODT(s)** DISPONIBLES PARA CORRECCIÓN.")
        
        if n_pre > 0:
            st.info(f"📋 {n_pre} EN BANDEJA DE PRE-AUTORIZACIÓN | {n_solicitud} EN SOLICITUD DIRECTA")

        df_resumen = pd.DataFrame([
            {
                'ODT': v['base_folio'],
                'UBICACIÓN': 'BANDEJA' if v['tabla_origen'] == 'VIATICOS_PRE_AUTORIZADOS' else 'SOLICITUD',
                'COMERCIO': str(v['data']['COMERCIO'])[:25],
                'TECNICO': v['data']['TECNICO'],
                'TOTAL': v['data']['TOTAL'],
                'PLAZA': v['data']['PLAZA_DEL_SERVICIO'],
                'CATEGORIA': v['data']['CATEGORIA'],
                'TRANSPORTE': v['data']['TRANSPORTE']
            } for v in validas
        ])

        def color_ubicacion(val):
            if val == 'BANDEJA':
                return 'background-color: #fef9c3; color: #9a3412;'
            return 'background-color: #dcfce7; color: #166534;'

        st.dataframe(
            df_resumen.style.map(color_ubicacion, subset=['UBICACIÓN']),
            use_container_width=True,
            hide_index=True,
            column_config={
                "TOTAL": st.column_config.NumberColumn("TOTAL", format="$%.2f"),
                "ODT": st.column_config.TextColumn("ODT", width="medium"),
                "COMERCIO": st.column_config.TextColumn("COMERCIO", width="large"),
            }
        )

        st.divider()

        # ---------------------------------------------------------
        # 5.3 EDICIÓN GLOBAL DE TODAS LAS ODTs
        # ---------------------------------------------------------
        st.subheader("🎯 EDICIÓN DE ODTs")

        for idx_item, item in enumerate(validas):
            folio_id = item['base_folio']
            row_data = item['data']
            tabla_origen = item['tabla_origen']
            es_bandaja = tabla_origen == 'VIATICOS_PRE_AUTORIZADOS'

            badge_color = "🟡" if es_bandaja else "🟢"
            ubicacion_label = "EN BANDEJA" if es_bandaja else "SOLICITUD"

            with st.container():
                st.markdown(f"""
                    <div class='odt-card'>
                        <h4 style='margin:0; color: #fbbf24 !important;'>{badge_color} {folio_id} | {ubicacion_label} | {row_data['COMERCIO']} | ${float(row_data['TOTAL'] or 0):,.2f}</h4>
                    </div>
                """, unsafe_allow_html=True)

                if es_bandaja:
                    st.warning(f"⚠️ **{folio_id}** está en **BANDEJA DE PRE-AUTORIZACIÓN**.")

                with st.expander("📋 Ver datos fijos del servicio", expanded=False):
                    st.caption(
                        f"**Caso:** {row_data['CASO']} | **BLMID:** {row_data['BLMID']} | **Plaza:** {row_data['PLAZA_DEL_SERVICIO']} | "
                        f"**Población:** {row_data['POBLACION']} | **CP:** {row_data['CP']} | **Proceso:** {row_data['PROCESO']} | "
                        f"**Visita:** {row_data['VISITA']} | **Estatus:** {row_data['ESTATUS_DEL_SERVICIO']} | **Corte:** {row_data['CORTE']} | "
                        f"**Fecha:** {row_data['FECHA']} | **Categoría:** {row_data['CATEGORIA']}"
                    )

                st.markdown("**🔧 CAMPOS EDITABLES**")

                c1, c2, c3 = st.columns(3)
                with c1:
                    opciones_tra = ["", "TRANSPORTE", "AUTOMOVIL", "MOTOCICLETA", "TRANSPORTE/AUTOMOVIL"]
                    tra_actual = str(row_data['TRANSPORTE']).strip() if row_data['TRANSPORTE'] else ""
                    tra_idx = opciones_tra.index(tra_actual) if tra_actual in opciones_tra else 0
                    st.selectbox("🚗 TRANSPORTE:", opciones_tra, index=tra_idx, key=f"tra_{folio_id}")

                with c2:
                    tec_actual = str(row_data['TECNICO']) if row_data['TECNICO'] else ""
                    tec_idx = lista_global_tecnicos.index(tec_actual) if tec_actual in lista_global_tecnicos else 0
                    st.selectbox("🧑‍🔧 TÉCNICO:", lista_global_tecnicos, index=tec_idx, key=f"tec_{folio_id}")

                with c3:
                    st.number_input("🛣️ KILOMETRAJE (KM):", value=float(row_data['KM'] or 0), step=0.5, format="%.2f", key=f"km_{folio_id}")

                st.markdown("**💵 CONCEPTOS DE VIÁTICO:**")

                # Leemos el transporte actual de session_state para saber qué conceptos mostrar
                tra_sel = st.session_state.get(f"tra_{folio_id}", "")

                if not tra_sel:
                    st.info("👆 Selecciona un transporte arriba para ver los conceptos permitidos.")
                else:
                    if tra_sel == "TRANSPORTE/AUTOMOVIL":
                        v_activos = ["CAMION", "TAXI", "GASOLINA", "CASETAS", "COMIDA", "HOSPEDAJE", "RENTA_AUTOMOVIL"]
                    elif tra_sel == "TRANSPORTE":
                        v_activos = ["CAMION", "TAXI", "COMIDA", "HOSPEDAJE", "RENTA_AUTOMOVIL"]
                    elif tra_sel in ["AUTOMOVIL", "MOTOCICLETA"]:
                        v_activos = ["GASOLINA", "CASETAS", "COMIDA", "HOSPEDAJE"]
                    else:
                        v_activos = []

                    cols_con = st.columns(3)
                    for i, v in enumerate(v_activos):
                        with cols_con[i % 3]:
                            st.checkbox(v, value=False, key=f"{folio_id}_chk_{v}")
                            st.number_input(f"$ {v}", min_value=0.0, step=50.0, value=0.0, key=f"{folio_id}_n_{v}", disabled=not st.session_state.get(f"{folio_id}_chk_{v}", False))

                st.divider()

        # ---------------------------------------------------------
        # 5.4 BOTÓN GLOBAL DE GUARDADO
        # ---------------------------------------------------------
        st.markdown("---")
        c_btn1, c_btn2, c_btn3 = st.columns([1, 2, 1])
        with c_btn2:
            if st.button("💾 GUARDAR TODOS LOS CAMBIOS", type="primary", use_container_width=True, key="btn_guardar_global"):
                resultados = []
                
                try:
                    conn = pyodbc.connect(conn_str)
                    cursor = conn.cursor()

                    for item in validas:
                        folio_id = item['base_folio']
                        row_data = item['data']
                        tabla_origen = item['tabla_origen']
                        es_bandaja = tabla_origen == 'VIATICOS_PRE_AUTORIZADOS'

                        # Leer valores actuales de session_state
                        n_tra = st.session_state.get(f"tra_{folio_id}", "")
                        n_tec = st.session_state.get(f"tec_{folio_id}", "")
                        n_km = st.session_state.get(f"km_{folio_id}", 0.0)

                        # Validación 1: Transporte
                        if not n_tra:
                            resultados.append({
                                "folio": folio_id,
                                "status": "error",
                                "msg": "🛑 NO SELECCIONASTE TRANSPORTE."
                            })
                            continue

                        # Determinar conceptos activos según transporte
                        if n_tra == "TRANSPORTE/AUTOMOVIL":
                            v_activos = ["CAMION", "TAXI", "GASOLINA", "CASETAS", "COMIDA", "HOSPEDAJE", "RENTA_AUTOMOVIL"]
                        elif n_tra == "TRANSPORTE":
                            v_activos = ["CAMION", "TAXI", "COMIDA", "HOSPEDAJE", "RENTA_AUTOMOVIL"]
                        elif n_tra in ["AUTOMOVIL", "MOTOCICLETA"]:
                            v_activos = ["GASOLINA", "CASETAS", "COMIDA", "HOSPEDAJE"]
                        else:
                            v_activos = []

                        # Recolectar montos
                        m_capturados = {}
                        err_cero = []
                        for v in v_activos:
                            act = st.session_state.get(f"{folio_id}_chk_{v}", False)
                            m_i = st.session_state.get(f"{folio_id}_n_{v}", 0.0)
                            if act:
                                if m_i <= 0:
                                    err_cero.append(v)
                                m_capturados[v] = m_i
                            else:
                                m_capturados[v] = 0.0

                        # Validación 2: Conceptos en $0
                        if err_cero:
                            resultados.append({
                                "folio": folio_id,
                                "status": "error",
                                "msg": f"🛑 DEJASTE EN $0.00 LOS CONCEPTOS: {', '.join(err_cero)}."
                            })
                            continue

                        nuevo_total = sum(m_capturados.values())

                        # Validación 3: Total
                        if nuevo_total <= 0:
                            resultados.append({
                                "folio": folio_id,
                                "status": "error",
                                "msg": "🛑 EL TOTAL DEL VIÁTICO NO PUEDE SER $0.00."
                            })
                            continue

                        # ============================================================
                        # LÓGICA DE JERARQUÍA + DESTINO
                        # ============================================================
                        rol_editor = st.session_state.rol
                        cat = str(row_data['CATEGORIA']).strip().upper()
                        es_ruta_extendida = cat in ["RUTA EXTENDIDA", "PROYECTO(BAU)"]

                        if es_ruta_extendida or nuevo_total <= 500:
                            tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                            if rol_editor in ['GERENTE', 'DIRECTOR', 'FINANZAS']:
                                autoriza_final = st.session_state.usuario_actual
                            else:
                                autoriza_final = "CORRECCION SUPERVISOR - PASE DIRECTO"
                            
                            if es_bandaja and nuevo_total <= 500:
                                msg_exito = "✅ PASÓ **DIRECTO A FINANZAS** (salió de la bandeja porque quedó ≤ $500)."
                            else:
                                msg_exito = "✅ **PASE DIRECTO A FINANZAS**."
                                
                        elif nuevo_total > 2000:
                            if rol_editor in ['DIRECTOR', 'FINANZAS']:
                                tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                                autoriza_final = st.session_state.usuario_actual
                                msg_exito = "✅ **APROBADO Y ENVIADO A FINANZAS**."
                            else:
                                tabla_destino = "VIATICOS_PRE_AUTORIZADOS"
                                autoriza_final = 'REQUIERE VOBO DE DIRECTOR'
                                msg_exito = "⏳ ENVIADO A **BANDEJA DEL DIRECTOR** (requiere VoBo)."
                        else:
                            # $500 < nuevo_total <= $2000
                            if rol_editor in ['GERENTE', 'DIRECTOR', 'FINANZAS']:
                                tabla_destino = "SOLICITUD_SERVICIOS_SUPERVISORES"
                                autoriza_final = st.session_state.usuario_actual
                                msg_exito = "✅ **APROBADO Y ENVIADO A FINANZAS**."
                            else:
                                tabla_destino = "VIATICOS_PRE_AUTORIZADOS"
                                autoriza_final = 'REQUIERE VOBO DE GERENTE'
                                msg_exito = "⏳ ENVIADO A **BANDEJA DEL GERENTE** (requiere VoBo)."

                        # ============================================================
                        # EJECUCIÓN SQL
                        # ============================================================
                        try:
                            if tabla_destino == tabla_origen:
                                cursor.execute(f"""
                                    UPDATE {tabla_origen}
                                    SET TECNICO=?, TRANSPORTE=?, KM=?, CAMION=?, TAXI=?, GASOLINA=?, CASETAS=?, COMIDA=?, HOSPEDAJE=?, RENTA_AUTOMOVIL=?, TOTAL=?, AUTORIZA=?
                                    WHERE FOLIO_UNICO=?
                                """, (
                                    n_tec, n_tra, n_km,
                                    m_capturados.get('CAMION', 0), m_capturados.get('TAXI', 0),
                                    m_capturados.get('GASOLINA', 0), m_capturados.get('CASETAS', 0),
                                    m_capturados.get('COMIDA', 0), m_capturados.get('HOSPEDAJE', 0),
                                    m_capturados.get('RENTA_AUTOMOVIL', 0),
                                    nuevo_total, autoriza_final, folio_id
                                ))

                            elif tabla_origen == 'VIATICOS_PRE_AUTORIZADOS' and tabla_destino == 'SOLICITUD_SERVICIOS_SUPERVISORES':
                                cursor.execute("SELECT * FROM VIATICOS_PRE_AUTORIZADOS WHERE FOLIO_UNICO = ?", (folio_id,))
                                cols = [desc[0] for desc in cursor.description]
                                vals = cursor.fetchone()
                                if vals:
                                    registro = dict(zip(cols, vals))
                                    registro['TECNICO'] = n_tec
                                    registro['TRANSPORTE'] = n_tra
                                    registro['KM'] = n_km
                                    registro['CAMION'] = m_capturados.get('CAMION', 0)
                                    registro['TAXI'] = m_capturados.get('TAXI', 0)
                                    registro['GASOLINA'] = m_capturados.get('GASOLINA', 0)
                                    registro['CASETAS'] = m_capturados.get('CASETAS', 0)
                                    registro['COMIDA'] = m_capturados.get('COMIDA', 0)
                                    registro['HOSPEDAJE'] = m_capturados.get('HOSPEDAJE', 0)
                                    registro['RENTA_AUTOMOVIL'] = m_capturados.get('RENTA_AUTOMOVIL', 0)
                                    registro['TOTAL'] = nuevo_total
                                    registro['AUTORIZA'] = autoriza_final
                                    if 'ID' in registro:
                                        del registro['ID']
                                    
                                    col_names = ", ".join(registro.keys())
                                    placeholders = ", ".join(["?"] * len(registro))
                                    cursor.execute(f"INSERT INTO SOLICITUD_SERVICIOS_SUPERVISORES ({col_names}) VALUES ({placeholders})", tuple(registro.values()))
                                    cursor.execute("DELETE FROM VIATICOS_PRE_AUTORIZADOS WHERE FOLIO_UNICO = ?", (folio_id,))

                            elif tabla_origen == 'SOLICITUD_SERVICIOS_SUPERVISORES' and tabla_destino == 'VIATICOS_PRE_AUTORIZADOS':
                                cursor.execute("SELECT * FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE FOLIO_UNICO = ?", (folio_id,))
                                cols = [desc[0] for desc in cursor.description]
                                vals = cursor.fetchone()
                                if vals:
                                    registro = dict(zip(cols, vals))
                                    registro['TECNICO'] = n_tec
                                    registro['TRANSPORTE'] = n_tra
                                    registro['KM'] = n_km
                                    registro['CAMION'] = m_capturados.get('CAMION', 0)
                                    registro['TAXI'] = m_capturados.get('TAXI', 0)
                                    registro['GASOLINA'] = m_capturados.get('GASOLINA', 0)
                                    registro['CASETAS'] = m_capturados.get('CASETAS', 0)
                                    registro['COMIDA'] = m_capturados.get('COMIDA', 0)
                                    registro['HOSPEDAJE'] = m_capturados.get('HOSPEDAJE', 0)
                                    registro['RENTA_AUTOMOVIL'] = m_capturados.get('RENTA_AUTOMOVIL', 0)
                                    registro['TOTAL'] = nuevo_total
                                    registro['AUTORIZA'] = autoriza_final
                                    if 'ID' in registro:
                                        del registro['ID']
                                    
                                    col_names = ", ".join(registro.keys())
                                    placeholders = ", ".join(["?"] * len(registro))
                                    cursor.execute(f"INSERT INTO VIATICOS_PRE_AUTORIZADOS ({col_names}) VALUES ({placeholders})", tuple(registro.values()))
                                    cursor.execute("DELETE FROM SOLICITUD_SERVICIOS_SUPERVISORES WHERE FOLIO_UNICO = ?", (folio_id,))

                            conn.commit()
                            resultados.append({
                                "folio": folio_id,
                                "status": "success",
                                "msg": msg_exito
                            })

                        except Exception as e_sql:
                            resultados.append({
                                "folio": folio_id,
                                "status": "error",
                                "msg": f"❌ ERROR EN BASE DE DATOS: {e_sql}"
                            })

                except Exception as e_conn:
                    st.error(f"❌ Error de conexión general: {e_conn}")
                finally:
                    if 'conn' in locals():
                        conn.close()

                # Guardar resultados, limpiar ODTs y refrescar
                st.session_state['resultados_guardado'] = resultados
                if 'corr_odts_validas' in st.session_state:
                    del st.session_state['corr_odts_validas']
                if 'corr_errores' in st.session_state:
                    del st.session_state['corr_errores']
                st.rerun()