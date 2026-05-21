import streamlit as st
import folium
from streamlit_folium import st_folium
import requests
import pandas as pd

st.set_page_config(page_title="Streamlit Maps & Navigation", layout="wide", page_icon="📍")

st.title("📍 Streamlit Maps Pro (Navegación y Rutas)")
st.write("Calcula tu ruta, obtén indicaciones paso a paso y simula tu viaje en tiempo real.")

# --- COORDENADAS POR DEFECTO (CDMX de ejemplo) ---
# Origen: Ángel de la Independencia | Destino: Palacio de Bellas Artes
if 'origen_lat' not in st.session_state: st.session_state.origen_lat = 19.4270
if 'origen_lon' not in st.session_state: st.session_state.origen_lon = -99.1677
if 'dest_lat' not in st.session_state: st.session_state.dest_lat = 19.4352
if 'dest_lon' not in st.session_state: st.session_state.dest_lon = -99.1412
if 'viaje_iniciado' not in st.session_state: st.session_state.viaje_iniciado = False
if 'paso_actual' not in st.session_state: st.session_state.paso_actual = 0

# --- FUNCIÓN PARA OBTENER RUTA E INDICACIONES (OSRM API) ---
@st.cache_data(show_spinner="Calculando mejor ruta...")
def obtener_ruta_osrm(o_lat, o_lon, d_lat, d_lon):
    url = f"http://router.project-osrm.org/route/v1/driving/{o_lon},{o_lat};{d_lon},{d_lat}?overview=full&geometries=geojson&steps=true&language=es"
    try:
        response = requests.get(url).json()
        if response['code'] == 'Ok':
            ruta = response['routes'][0]
            coordenadas = ruta['geometry']['coordinates']
            # OSRM devuelve [lon, lat], folium necesita [lat, lon]
            puntos_ruta = [[p[1], p[0]] for p in coordenadas]
            
            # Extraer las instrucciones paso a paso
            indicaciones = []
            pasos = ruta['legs'][0]['steps']
            for p in pasos:
                maniobra = p['maneuver']['instruction']
                distancia = p['distance']
                if distancia > 0:
                    indicaciones.append(f"{maniobra} ({distancia:.0f} metros)")
                    
            return puntos_ruta, indicaciones, ruta['distance'], ruta['duration']
    except Exception as e:
        st.error(f"Error al conectar con el servidor de rutas: {e}")
    return None, None, None, None

# --- PANEL DE CONTROL LATERAL ---
st.sidebar.header("🗺️ Configuración del Viaje")

# Inputs para coordenadas
st.sidebar.subheader("📍 Punto de Origen")
o_lat = st.sidebar.number_input("Latitud Origen", value=st.session_state.origen_lat, format="%.4f")
o_lon = st.sidebar.number_input("Longitud Origen", value=st.session_state.origen_lon, format="%.4f")

st.sidebar.subheader("🏁 Punto de Destino")
d_lat = st.sidebar.number_input("Latitud Destino", value=st.session_state.dest_lat, format="%.4f")
d_lon = st.sidebar.number_input("Longitud Destino", value=st.session_state.dest_lon, format="%.4f")

# Botón para calcular
puntos, instrucciones, distancia_total, duracion_total = obtener_ruta_osrm(o_lat, o_lon, d_lat, d_lon)

# --- CONTROLES DE NAVEGACIÓN EN TIEMPO REAL ---
st.sidebar.divider()
st.sidebar.subheader("🚀 Modo Navegación")

if puntos:
    if not st.session_state.viaje_iniciado:
        if st.sidebar.button("🏁 Iniciar Viaje", type="primary", use_container_width=True):
            st.session_state.viaje_iniciado = True
            st.session_state.paso_actual = 0
            st.rerun()
    else:
        st.sidebar.success("¡Viaje en curso!")
        # Simular avance del GPS
        col_nav1, col_nav2 = st.sidebar.columns(2)
        if col_nav1.button("➡️ Siguiente Paso", use_container_width=True):
            if st.session_state.paso_actual < len(instrucciones) - 1:
                st.session_state.paso_actual += 1
                st.rerun()
            else:
                st.balloons()
                st.sidebar.success("¡Has llegado a tu destino!")
                
        if col_nav2.button("🛑 Cancelar", type="secondary", use_container_width=True):
            st.session_state.viaje_iniciado = False
            st.rerun()

# --- DISEÑO PRINCIPAL (MAPA E INDICACIONES) ---
col_mapa, col_info = st.columns([2, 1])

with col_mapa:
    st.subheader("Mapa Interactivo")
    
    # Crear el mapa base centrado en el origen
    m = folium.Map(location=[o_lat, o_lon], zoom_start=14, control_scale=True)
    
    # Marcador de Origen (Verde)
    folium.Marker([o_lat, o_lon], popup="Origen", icon=folium.Icon(color="green", icon="play")).add_to(m)
    
    # Marcador de Destino (Rojo)
    folium.Marker([d_lat, d_lon], popup="Destino", icon=folium.Icon(color="red", icon="stop")).add_to(m)
    
    # Dibujar la línea de la ruta si existe
    if puntos:
        folium.PolyLine(puntos, color="#3887BE", weight=6, opacity=0.8).add_to(m)
        
        # Si el viaje inició, dibujamos el "GPS" (marcador azul) moviéndose en la ruta
        if st.session_state.viaje_iniciado:
            # Asociamos de forma aproximada el paso actual con los puntos geométricos
            indice_punto = int((st.session_state.paso_actual / len(instrucciones)) * len(puntos))
            indice_punto = min(indice_punto, len(puntos) - 1)
            posicion_gps = puntos[indice_punto]
            
            folium.Marker(
                posicion_gps, 
                popup="Tu ubicación", 
                icon=folium.Icon(color="blue", icon="location-arrow", prefix="fa")
            ).add_to(m)
            
            # Recentrar el mapa en la posición actual del coche simulado
            m.location = posicion_gps
            
    # Renderizar mapa en Streamlit
    st_folium(m, width="100%", height=500, key="mapa_gps")

with col_info:
    st.subheader("📋 Resumen y Guía de Ruta")
    
    if puntos:
        km = distancia_total / 1000
        minutos = duracion_total / 60
        
        st.metric("Distancia Estimada", f"{km:.2f} km")
        st.metric("Tiempo Estimado", f"{minutos:.0f} min")
        
        st.divider()
        
        # Mostrar el HUD de navegación si el viaje está iniciado
        if st.session_state.viaje_iniciado:
            st.info(f"📢 **Indicación Actual:**\n\n{instrucciones[st.session_state.paso_actual]}")
            st.caption(f"Paso {st.session_state.paso_actual + 1} de {len(instrucciones)}")
        
        # Acordeón desplegable para ver todas las indicaciones completas sin iniciar el viaje
        with st.expander("🔍 Ver todas las indicaciones detalladas", expanded=not st.session_state.viaje_iniciado):
            for idx, paso in enumerate(instrucciones):
                if st.session_state.viaje_iniciado and idx == st.session_state.paso_actual:
                    st.write(f"**{idx + 1}. 🔵 {paso}**")  # Resalta el paso actual
                else:
                    st.write(f"{idx + 1}. {paso}")
    else:
        st.warning("Introduce coordenadas válidas para trazar una ruta.")