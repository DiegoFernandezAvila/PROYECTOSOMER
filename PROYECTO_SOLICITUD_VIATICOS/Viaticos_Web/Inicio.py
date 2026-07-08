import streamlit as st
import base64
import os

# Configuración de la pestaña en el navegador
st.set_page_config(page_title="Portal OMER", page_icon="🏢", layout="centered")

# --- BLOQUE DE ESTILO PARA LA BARRA LATERAL ---
st.markdown("""
    <style>
        /* Fondo de la barra lateral */
        [data-testid="stSidebar"] {
            background-color: #FFFFFF !important;
        }

        /* Color de los nombres de las páginas (Links) */
        [data-testid="stSidebarNav"] span {
            color: #000000 !important;
            font-weight: 500;
        }

        /* Color de los iconos al lado de los nombres */
        [data-testid="stSidebarNav"] svg {
            fill: #000000 !important;
        }
        
        /* Ajuste para que el texto no cambie al pasar el mouse */
        [data-testid="stSidebarNav"] a:hover span {
            color: #000000 !important;
        }
    </style>
""", unsafe_allow_html=True)
# ----------------------------------------------

# 💡 Ruta de tu logo
ruta_logo = "assets/logo_omer_desarrollo_finanzas.jpg"

try:
    with open(ruta_logo, "rb") as img_file:
        logo_b64 = base64.b64encode(img_file.read()).decode()
    st.markdown(f'<div style="text-align: center;"><img src="data:image/jpeg;base64,{logo_b64}" width="300" style="border-radius: 10px;"></div>', unsafe_allow_html=True)
except Exception:
    st.warning("⚠️ No se encontró el logo en la carpeta 'assets'.")

st.write("<br>", unsafe_allow_html=True)
st.title("🏢 Portal Interno VIATICOS OMER")
st.markdown("### Bienvenido al Sistema Centralizado")
st.info("👈 Por favor, **abre el menú lateral izquierdo** y selecciona el módulo al que deseas ingresar.")

st.divider()

st.markdown("""
### 📋 Módulos Disponibles:

* **🚐 1. Operación (Viáticos):** Para captura de ODTs y solicitudes por parte de los Supervisores. Bandeja de aprobación para Gerentes y Directores.

* **💰 2. Auditoría Finanzas:** Acceso exclusivo para Tesorería. Revisión, estatus difuso, aprobación final y generación de reportes de pago.

* **⚙️ 3. Consola Backend:** Administración de bases de datos. Cruce y carga de archivos Excel (Ingenico) y Access (T Conecta) para actualizar la nube.
""")