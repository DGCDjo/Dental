import streamlit as st
import sqlite3
import os
from PIL import Image
from datetime import datetime

# --- 1. CONFIGURACIÓN ---
st.set_page_config(page_title="Dental Pro", layout="wide")
DB_NAME = "clinica.db"
IMG_FOLDER = "radiografias"

if not os.path.exists(IMG_FOLDER):
    os.makedirs(IMG_FOLDER)

# --- 2. BASE DE DATOS (Creación de tablas segura) ---
def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS pacientes 
                         (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, cedula TEXT)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS fotos 
                         (id INTEGER PRIMARY KEY AUTOINCREMENT, paciente_id INTEGER, ruta TEXT, fecha TEXT)''')

init_db()

# --- 3. FUNCIONES DE LIMPIEZA ---
def eliminar_foto(foto_id, ruta_archivo):
    if os.path.exists(ruta_archivo):
        os.remove(ruta_archivo)
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("DELETE FROM fotos WHERE id = ?", (foto_id,))
    return True

# --- 4. INTERFAZ ---
st.sidebar.title("Menú Dental")
menu = st.sidebar.selectbox("Ir a:", ["Inicio", "Pacientes", "IA Clínica"])

if menu == "Inicio":
    st.title("🦷 Odonto-Brain Dashboard")
    st.write("Servidor local activo.")

elif menu == "Pacientes":
    st.header("👥 Gestión de Pacientes")
    
    busqueda = st.text_input("🔍 Buscar por nombre o cédula")

    with st.expander("➕ Registrar Nuevo Paciente"):
        c1, c2 = st.columns(2)
        n = c1.text_input("Nombre")
        c = c2.text_input("Cédula")
        if st.button("Registrar"):
            if n and c:
                with sqlite3.connect(DB_NAME) as conn:
                    conn.execute("INSERT INTO pacientes (nombre, cedula) VALUES (?, ?)", (n, c))
                st.success("Registrado.")
                st.rerun()

    st.divider()

    # Listado de Pacientes
    with sqlite3.connect(DB_NAME) as conn:
        query = "SELECT * FROM pacientes WHERE nombre LIKE ? OR cedula LIKE ?"
        pacientes = conn.execute(query, (f"%{busqueda}%", f"%{busqueda}%")).fetchall()

    for p in pacientes:
        id_p, nombre_p, cedula_p = p
        with st.expander(f"👤 {nombre_p} - {cedula_p}"):
            t1, t2 = st.tabs(["🖼️ Galería", "📤 Subir Foto"])

            with t2:
                # Usamos un formulario para que la subida sea un evento único
                with st.form(key=f"form_{id_p}", clear_on_submit=True):
                    archivo = st.file_uploader("Seleccione imagen", type=['jpg','png','jpeg'])
                    submit_button = st.form_submit_button(label='Guardar en Expediente')
                    
                    if submit_button and archivo:
                        # Protección 1: Nombre único basado en el archivo original
                        nombre_f = f"p{id_p}_{archivo.name}"
                        ruta = os.path.join(IMG_FOLDER, nombre_f)
                        
                        # Protección 2: Verificar en la DB si ya existe esa ruta para ese paciente
                        with sqlite3.connect(DB_NAME) as conn:
                            check = conn.execute("SELECT id FROM fotos WHERE ruta = ?", (ruta,)).fetchone()
                        
                        if check is None:
                            with open(ruta, "wb") as f:
                                f.write(archivo.getbuffer())
                            
                            with sqlite3.connect(DB_NAME) as conn:
                                fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
                                conn.execute("INSERT INTO fotos (paciente_id, ruta, fecha) VALUES (?, ?, ?)", 
                                             (id_p, ruta, fecha))
                            st.success("Imagen guardada.")
                            st.rerun()
                        else:
                            st.error("Esta imagen ya existe en el historial de este paciente.")

            with t1:
                with sqlite3.connect(DB_NAME) as conn:
                    fotos = conn.execute("SELECT id, ruta, fecha FROM fotos WHERE paciente_id = ? ORDER BY id DESC", (id_p,)).fetchall()
                
                if fotos:
                    st.write(f"Imágenes totales: {len(fotos)}")
                    cols = st.columns(4)
                    for i, f in enumerate(fotos):
                        id_foto, ruta_foto, fecha_foto = f
                        with cols[i % 4]:
                            if os.path.exists(ruta_foto):
                                st.image(Image.open(ruta_foto), caption=fecha_foto, width='stretch')
                                if st.button("🗑️ Borrar", key=f"del_{id_foto}"):
                                    if eliminar_foto(id_foto, ruta_foto):
                                        st.rerun()
                else:
                    st.info("Sin imágenes.")

elif menu == "IA Clínica":
    st.header("🧠 Cerebro IA")
    st.markdown('<a href="https://notebooklm.google.com/" target="_blank">Abrir NotebookLM</a>', unsafe_allow_html=True)
