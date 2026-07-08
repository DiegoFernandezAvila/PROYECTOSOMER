# ==========================================
# ARCHIVO: 4_Auditoria.py (MÓDULO DE REZAGOS)
# ==========================================
import pyodbc
import pandas as pd
from datetime import datetime, timedelta, timezone
import streamlit as st
import base64
import os
from dotenv import load_dotenv

# ==========================================
# 1. CONFIGURACIÓN Y CONEXIÓN (AZURE)
# ==========================================
st.set_page_config(page_title="Auditoría Rezagos - OMER", page_icon="🔎", layout="wide")

# FORZAR ZONA HORARIA DE MÉXICO (UTC-6)
TZ_MEX = timezone(timedelta(hours=-6))

def ahora_mexico():
    return datetime.now(TZ_MEX).replace(tzinfo=None)

# --- ESTILO CORPORATIVO DE LA BARRA LATERAL ---
st.markdown("""
    <style>
        [data-testid="stSidebar"] { background-color: #FFFFFF !important; }
        [data-testid="stSidebarNav"] span { color: #000000 !important; font-weight: bold; }
        [data-testid="stSidebarNav"] svg { fill: #000000 !important; }
        [data-testid="stSidebarNav"] a[aria-current="page"] { background-color: #E63946 !important; }
        [data-testid="stSidebarNav"] a[aria-current="page"] span { color: #FFFFFF !important; }
    </style>
""", unsafe_allow_html=True)

# Variables de entorno
load_dotenv("CONTRASEÑAS.env", override=True)

server = os.getenv("SQL_SERVER_1")
database = os.getenv("SQL_DATABASE_1")
username = os.getenv("SQL_USER_1")
password = os.getenv("SQL_PASSWORD_1")

# 🔒 Credenciales seguras extraídas del .env
usuario_auditoria_env = os.getenv("AUDITORIA_USER", "FINANZAS")
pass_auditoria_env = os.getenv("AUDITORIA_PASS")

driver = "{ODBC Driver 17 for SQL Server}"  
conn_str = f"DRIVER={driver};SERVER=tcp:{server},1433;DATABASE={database};UID={username};PWD={password};Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"

# Cargar el Logo de OMER para el fondo
ruta_logo = "assets/LOGO_OMER.png" 

def obtener_base64_imagen(ruta):
    try:
        with open(ruta, "rb") as img_file: return base64.b64encode(img_file.read()).decode()
    except Exception: return ""

logo_b64 = obtener_base64_imagen(ruta_logo)

# ==========================================
# 2. DISEÑO CSS
# ==========================================
estilo_html = f"""
<style>
header[data-testid="stHeader"] {{ display: none !important; visibility: hidden !important; }}
.stApp {{
    background-image: linear-gradient(rgba(10,15,30,0.85), rgba(10,15,30,0.85)), url("data:image/jpeg;base64,{logo_b64}");
    background-size: cover; background-position: center; background-attachment: fixed;
}}
.block-container {{ background: rgba(20,25,45,0.75) !important; padding: 2rem; padding-top: 1.5rem !important; border-radius: 12px; }}
h1, h2, h3, h4, h5, h6 {{ color: white !important; }}
p, label, span {{ color: #e5e7eb !important; }}
input, textarea, select {{ background-color: rgba(255,255,255,0.95) !important; color: black !important; border-radius: 8px !important; }}
div[data-testid="stFormSubmitButton"] > button, div[data-testid="stButton"] > button {{
    background-color: #e11d48 !important; color: white !important; font-weight: bold !important; transition: 0.2s ease; border-radius: 8px !important; border: none !important;
}}
div[data-testid="stFormSubmitButton"] > button:hover, div[data-testid="stButton"] > button:hover {{ background-color: #be123c !important; }}
div[data-testid="stFormSubmitButton"] > button:active, div[data-testid="stButton"] > button:active {{ background-color: #16a34a !important; color: white !important; }}
.firma-desarrollador {{ position: fixed; bottom: 12px; right: 18px; font-size: 12px; color: #f1f5f9; font-family: 'Courier New', monospace; font-weight: bold; background-color: rgba(0,0,0,0.6); padding: 6px 12px; border-radius: 6px; z-index: 999; }}
</style>
<div class='firma-desarrollador'>Desarrollado por: Ing. Jose Diego Fernandez Avila</div>
"""
st.markdown(estilo_html, unsafe_allow_html=True)

# ==========================================
# 3. CONTROL DE SESIÓN Y LOGIN
# ==========================================
if 'auditoria_logged_in' not in st.session_state:
    st.session_state.auditoria_logged_in = False

if not st.session_state.auditoria_logged_in:
    st.write("<br><br><br>", unsafe_allow_html=True) 
    col_izq, col_centro, col_der = st.columns([1, 1.5, 1])
    
    with col_centro:
        st.markdown("<h1 style='text-align: center; color: #38bdf8 !important;'>🔎 OMER AUDITORÍA REZAGOS</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; font-size: 18px;'>Monitoreo de Servicios sin Atender</p>", unsafe_allow_html=True)
        st.divider()
        
        usuario_input = st.text_input("👤 Usuario:", value=usuario_auditoria_env, disabled=True)
        pass_input = st.text_input("🔑 Contraseña:", type="password", placeholder="••••••••")
        
        st.write("<br>", unsafe_allow_html=True)
        if st.button("🚀 INGRESAR AL SISTEMA", type="primary", use_container_width=True):
            if pass_input == pass_auditoria_env:
                st.session_state.auditoria_logged_in = True
                st.rerun()
            else:
                st.error("❌ Contraseña incorrecta. Acceso denegado.")

# ==========================================
# 4. PANTALLA PRINCIPAL
# ==========================================
else:
    col_titulo, col_logout = st.columns([4, 1])
    with col_titulo:
        st.title("🔎 Auditoría de Servicios Rezagados")
        st.write("Visibilidad en vivo de viáticos pagados cuyo estatus de servicio lleva **más de 7 días** atascado en PENDIENTE.")
    with col_logout:
        st.write("<br>", unsafe_allow_html=True)
        if st.button("🚪 Cerrar Sesión", use_container_width=True):
            st.session_state.auditoria_logged_in = False
            st.rerun()
            
    st.divider()
    
    if st.button("🔄 Actualizar Datos", use_container_width=False):
        st.rerun()
        
    st.write("<br>", unsafe_allow_html=True)

    try:
        conn = pyodbc.connect(conn_str)
        # Calculamos los días de rezago directo en SQL. Se omiten los que ya cambiaron a ATENDIDO, CANCELADO, etc.
        query = """
            SELECT 
                FOLIO_UNICO, 
                FECHA AS FECHA_SOLICITUD, 
                TECNICO, 
                SUPERVISOR,
                PLAZA_DEL_SERVICIO, 
                COMERCIO, 
                TOTAL, 
                ESTATUS_DEL_SERVICIO,
                DATEDIFF(day, FECHA, GETDATE()) AS DIAS_REZAGO
            FROM VIATICOS_FINAL
            WHERE ESTATUS_DEL_SERVICIO = 'PENDIENTE'
	      AND ESTATUS_DEL_VIATICO = 'APROBADO' 
              AND DATEDIFF(day, FECHA, GETDATE()) > 7
            ORDER BY DIAS_REZAGO DESC, FECHA ASC
        """
        df_rezagos = pd.read_sql(query, conn)
        
        if df_rezagos.empty:
            st.success("🎉 ¡Operación al 100%! No existen servicios PENDIENTES con más de 7 días de rezago en el histórico de Finanzas.")
        else:
            total_rezagos = len(df_rezagos)
            st.warning(f"🚨 **ALERTA ROJA:** Existen **{total_rezagos}** viáticos pagados que la operación no ha cerrado después de una semana.")
            
            # Formato de semáforo para el nivel de urgencia
            def color_rezago(val):
                if val >= 15: 
                    return 'background-color: #7f1d1d; color: white; font-weight: bold;' # Rojo Oscuro (Crítico)
                elif val >= 10: 
                    return 'background-color: #dc2626; color: white; font-weight: bold;' # Rojo (Alto)
                else: 
                    return 'background-color: #f97316; color: white; font-weight: bold;' # Naranja (Medio)
            
            config_cols = {
                "DIAS_REZAGO": st.column_config.NumberColumn("DÍAS DE REZAGO ⚠️", format="%d DÍAS"),
                "TOTAL": st.column_config.NumberColumn("MONTO PAGADO", format="$%.2f"),
                "FECHA_SOLICITUD": st.column_config.DateColumn("FECHA PAGO", format="DD/MM/YYYY")
            }
            
            df_styled = df_rezagos.style.map(color_rezago, subset=['DIAS_REZAGO'])
            
            st.dataframe(
                df_styled,
                use_container_width=True,
                hide_index=True,
                column_config=config_cols
            )
            
    except Exception as e:
        st.error(f"❌ Error al consultar la base de datos: {e}")
    finally:
        if 'conn' in locals(): conn.close()