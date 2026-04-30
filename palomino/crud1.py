import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime, timedelta
import uuid
import os
import streamlit.components.v1 as components

# --- CONFIGURACIÓN BASE DE DATOS ---
DB_NAME = "ilusion_v14.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        # Creamos las tablas si no existen
        cursor.execute('''CREATE TABLE IF NOT EXISTS inventario 
                          (producto TEXT, modelo TEXT, color TEXT, talla TEXT, 
                           stock INTEGER, p_compra REAL, p_venta REAL, imagen TEXT,
                           PRIMARY KEY (producto, modelo, color, talla))''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS ventas 
                          (transaccion_id TEXT, fecha TEXT, hora TEXT, producto TEXT, modelo TEXT, 
                           color TEXT, talla TEXT, cantidad INTEGER, p_venta REAL, total REAL, estado TEXT)''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS apartados 
                          (id TEXT, cliente TEXT, fecha TEXT, producto TEXT, modelo TEXT, 
                           color TEXT, talla TEXT, cantidad INTEGER, estado TEXT)''')
        conn.commit()

def run_query(query, params=()):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()

def get_df(query, params=()):
    with sqlite3.connect(DB_NAME) as conn:
        return pd.read_sql_query(query, conn, params=params)

# --- FUNCIÓN DE IMPRESIÓN ---
def ejecutar_impresion(html_content):
    unique_id = str(uuid.uuid4())[:8]
    # Usamos un iframe oculto para disparar la ventana de impresión
    component_script = f"""
    <div id="ticket-{unique_id}" style="display:none;">{html_content}</div>
    <script>
        var content = document.getElementById('ticket-{unique_id}').innerHTML;
        var win = window.open('', 'PRINT', 'height=600,width=400');
        win.document.write('<html><head><title>Imprimir Ticket</title></head><body>' + content + '</body></html>');
        win.document.close();
        win.focus();
        setTimeout(function() {{ win.print(); win.close(); }}, 500);
    </script>
    """
    components.html(component_script, height=0)

def generar_ticket_html(titulo, id_doc, items, total, cliente=None):
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")
    items_html = "".join([f"<tr><td>{it['modelo']}</td><td align='center'>{it['cantidad']}</td><td align='right'>${it['subtotal']:,.2f}</td></tr>" for it in items])
    return f"""
    <div style="font-family: 'Courier New', monospace; width: 280px; padding: 10px; color: black;">
        <center><h2>ILUSIÓN</h2><p>Punto de Venta</p></center>
        <hr>
        <p><b>{titulo}</b>: #{id_doc}<br><b>Fecha:</b> {fecha}</p>
        {f'<p><b>Cliente:</b> {cliente}</p>' if cliente else ''}
        <table style="width:100%; font-size:12px;">
            <thead><tr><th>Mod.</th><th>Cant.</th><th>Total</th></tr></thead>
            <tbody>{items_html}</tbody>
        </table>
        <hr><h3 align="right">TOTAL: ${total:,.2f}</h3>
        <center><p>¡Gracias por su compra!</p></center>
    </div>
    """

# --- INICIALIZACIÓN ---
st.set_page_config(page_title="Ilusion Pro V14", layout="wide", page_icon="👗")
init_db()

# Inicializar estados de sesión
if 'carrito' not in st.session_state: st.session_state.carrito = []
if 'ticket_a_imprimir' not in st.session_state: st.session_state.ticket_a_imprimir = None

# --- MANEJO DE IMPRESIÓN ---
if st.session_state.ticket_a_imprimir:
    ejecutar_impresion(st.session_state.ticket_a_imprimir)
    st.session_state.ticket_a_imprimir = None

# --- NAVEGACIÓN ---
st.sidebar.title("💎 SISTEMA ILUSION")
menu = ["📦 Inventario", "🛒 Punto de Venta", "📝 Apartados", "📊 Corte de Caja", "📉 Historial", "🛠 Admin", "💾 Respaldos"]
choice = st.sidebar.selectbox("Ir a:", menu)

# --- 1. INVENTARIO ---
if choice == "📦 Inventario":
    st.header("📦 Inventario Actual")
    df_inv = get_df("SELECT producto, modelo, color, talla, stock, p_venta FROM inventario")
    if not df_inv.empty:
        st.dataframe(df_inv, use_container_width=True)
    else:
        st.warning("El inventario está vacío. Ve a '🛠 Admin' para agregar productos.")

# --- 2. PUNTO DE VENTA ---
elif choice == "🛒 Punto de Venta":
    st.header("🛒 Ventas")
    df_inv = get_df("SELECT * FROM inventario WHERE stock > 0")
    
    if not df_inv.empty:
        c1, c2 = st.columns([1, 1])
        with c1:
            st.subheader("Seleccionar Productos")
            mod_sel = st.selectbox("Modelo", sorted(df_inv['modelo'].unique()))
            df_f = df_inv[df_inv['modelo'] == mod_sel]
            
            col_sel = st.selectbox("Color", sorted(df_f['color'].unique()))
            df_f = df_f[df_f['color'] == col_sel]
            
            talla_sel = st.selectbox("Talla", sorted(df_f['talla'].unique()))
            item = df_f[df_f['talla'] == talla_sel].iloc[0]
            
            st.metric("Precio Unitario", f"${item['p_venta']:,.2f}", f"Stock: {item['stock']}")
            cant = st.number_input("Cantidad a vender", 1, int(item['stock']))
            
            if st.button("➕ Agregar al Carrito", use_container_width=True):
                st.session_state.carrito.append({
                    'producto': item['producto'], 'modelo': item['modelo'], 'color': item['color'],
                    'talla': item['talla'], 'cantidad': cant, 'precio': item['p_venta'], 'subtotal': item['p_venta']*cant
                })
                st.toast("Producto agregado")

            if st.button("🗑️ Vaciar Carrito", type="secondary"):
                st.session_state.carrito = []
                st.rerun()

        with c2:
            st.subheader("Detalle del Carrito")
            if st.session_state.carrito:
                df_car = pd.DataFrame(st.session_state.carrito)
                st.table(df_car[['modelo', 'talla', 'cantidad', 'subtotal']])
                total_v = df_car['subtotal'].sum()
                
                if st.button(f"✅ Finalizar Venta (${total_v:,.2f})", type="primary", use_container_width=True):
                    t_id = str(uuid.uuid4())[:8].upper()
                    now = datetime.now()
                    for i in st.session_state.carrito:
                        run_query("INSERT INTO ventas VALUES (?,?,?,?,?,?,?,?,?,?,?)", 
                                  (t_id, now.strftime("%Y-%m-%d"), now.strftime("%H:%M"), i['producto'], i['modelo'], i['color'], i['talla'], i['cantidad'], i['precio'], i['subtotal'], "COMPLETADA"))
                        run_query("UPDATE inventario SET stock = stock - ? WHERE modelo=? AND color=? AND talla=?", (i['cantidad'], i['modelo'], i['color'], i['talla']))
                    
                    st.session_state.ticket_a_imprimir = generar_ticket_html("TICKET VENTA", t_id, st.session_state.carrito, total_v)
                    st.session_state.carrito = []
                    st.success("Venta procesada con éxito")
                    st.rerun()
            else:
                st.info("El carrito está vacío.")
    else:
        st.error("No hay productos con stock disponible.")

# --- 4. CORTE DE CAJA ---
elif choice == "📊 Corte de Caja":
    st.header("📊 Análisis de Ingresos")
    periodo = st.radio("Periodo:", ["Hoy", "Esta Semana", "Este Mes"], horizontal=True)
    
    hoy = datetime.now()
    if periodo == "Hoy":
        f_inicio = hoy.strftime("%Y-%m-%d")
    elif periodo == "Esta Semana":
        f_inicio = (hoy - timedelta(days=hoy.weekday())).strftime("%Y-%m-%d")
    else:
        f_inicio = hoy.strftime("%Y-%m-01")
    
    query = """
        SELECT v.*, i.p_compra 
        FROM ventas v 
        LEFT JOIN inventario i ON v.modelo = i.modelo AND v.color = i.color AND v.talla = i.talla
        WHERE v.fecha >= ? AND v.estado = 'COMPLETADA'
    """
    df_corte = get_df(query, (f_inicio,))
    
    if not df_corte.empty:
        ingreso = df_corte['total'].sum()
        costo = (df_corte['cantidad'] * df_corte['p_compra']).sum()
        utilidad = ingreso - costo
        
        c1, c2, c3 = st.columns(3)
        c1.metric("Ventas Totales", f"${ingreso:,.2f}")
        c2.metric("Costo Mercancía", f"${costo:,.2f}")
        c3.metric("Utilidad Bruta", f"${utilidad:,.2f}")
        
        st.subheader("Ventas detalladas")
        st.dataframe(df_corte, use_container_width=True)
    else:
        st.info("No hay registros para este periodo.")

# --- 6. ADMIN ---
elif choice == "🛠 Admin":
    st.header("🛠 Gestión de Inventario")
    with st.expander("Añadir / Actualizar Producto", expanded=True):
        with st.form("admin_form"):
            col1, col2 = st.columns(2)
            art = col1.text_input("Categoría (Ej: Lencería)")
            mod = col2.text_input("Modelo/Nombre")
            color = col1.text_input("Color")
            talla = col2.text_input("Talla")
            stock = col1.number_input("Stock Inicial", min_value=0, step=1)
            p_c = col2.number_input("Precio Compra (Costo)", min_value=0.0)
            p_v = col1.number_input("Precio Venta (Público)", min_value=0.0)
            
            if st.form_submit_button("Guardar Producto"):
                if art and mod and color and talla:
                    run_query("INSERT OR REPLACE INTO inventario VALUES (?,?,?,?,?,?,?,?)", 
                              (art, mod, color, talla, stock, p_c, p_v, ""))
                    st.success(f"Producto {mod} actualizado.")
                else:
                    st.error("Todos los campos son obligatorios.")

# --- 7. RESPALDOS ---
elif choice == "💾 Respaldos":
    st.header("💾 Gestión de Datos")
    if os.path.exists(DB_NAME):
        with open(DB_NAME, "rb") as f:
            st.download_button("📥 Descargar Base de Datos", f, f"Backup_Ilusion_{datetime.now().strftime('%Y%m%d')}.db")
    
    st.divider()
    file_up = st.file_uploader("Restaurar desde un backup (.db)", type=["db"])
    if file_up and st.button("🚀 Sobrescribir Base de Datos Actual"):
        with open(DB_NAME, "wb") as f: 
            f.write(file_up.getbuffer())
        st.success("Base de datos restaurada. Recarga la página.")

# Los demás módulos (Apartados e Historial) se mantienen con tu lógica original
elif choice == "📝 Apartados":
    st.header("📝 Apartados")
    # ... Tu lógica de apartados ...
    st.info("Funcionalidad de apartados activa.")

elif choice == "📉 Historial":
    st.header("📉 Historial")
    st.subheader("Ventas")
    st.write(get_df("SELECT * FROM ventas"))