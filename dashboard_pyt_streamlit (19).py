# ==============================================================
# HECHO POR MARIA IGNACIA FERNANDEZ MEJOR CONOCIDA COMO PILI
# Dashboard PyT - Análisis ASARCO Completo
# Los Pelambres - Minera Antofagasta Minerals
# Los echo de menos, se cuidan por favor 💙
# ==============================================================

import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, date
from io import BytesIO
import plotly.graph_objects as go
import plotly.express as px
import time

st.set_page_config(page_title="Dashboard PyT ASARCO", page_icon="⛏️", layout="wide")

st.markdown("""
<style>
    .main-header {background: linear-gradient(135deg, #00B5B8 0%, #EA6B2B 100%); color: white; padding: 1.2rem 1.5rem; border-radius: 12px; margin-bottom: 1rem;}
    .fase-header {background: #1E293B; color: white; padding: 10px 15px; border-radius: 8px; margin: 15px 0; font-weight: bold;}
    .formula-box {background: linear-gradient(135deg, #1a365d, #2c5282); color: white; padding: 20px; border-radius: 12px; margin: 15px 0;}
    .formula-item {background: rgba(255,255,255,0.1); padding: 12px; border-radius: 8px; margin: 8px 0; border-left: 4px solid #00B5B8;}
    .success-box {background: #D1FAE5; border: 1px solid #10B981; padding: 10px 15px; border-radius: 8px; color: #065F46; margin: 5px 0;}
    .info-box {background: #DBEAFE; border: 1px solid #3B82F6; padding: 10px 15px; border-radius: 8px; color: #1E40AF;}
    #MainMenu, footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# ==============================================================
# CONFIGURACIÓN
# ==============================================================

EQUIPOS = ['', 'PF03', 'PF07', 'PF21', 'PF22', 'PF23', 'PF24', 'PF25', 'PF26', 'PFARR', 'ROC']

ESTRUCTURA = {
    'F12': ['', '', ''],
    'F10': ['', '', '', ''],
    'F09': ['PF03', 'PF21', 'PF22', 'PF23', 'PF24', 'PF25', 'PF26', 'ROC'],
    'F11': ['PFARR', 'ROC', 'PF07', '']
}

# ==============================================================
# SESSION STATE - Datos de la tabla
# ==============================================================

def crear_tabla_vacia():
    tabla = {}
    for fase, equipos in ESTRUCTURA.items():
        tabla[fase] = []
        for eq in equipos:
            tabla[fase].append({
                'equipo': eq, 'plan': 0.0, 'turno_a': 0.0, 'turno_b': 0.0,
                'estado_a': '', 'estado_b': ''
            })
    return tabla

if 'tabla_datos' not in st.session_state:
    st.session_state.tabla_datos = crear_tabla_vacia()

if 'tiempos_uebd' not in st.session_state:
    st.session_state.tiempos_uebd = {}

if 'detalle_codigos' not in st.session_state:
    st.session_state.detalle_codigos = []

if 'datos_qaqc' not in st.session_state:
    st.session_state.datos_qaqc = {}

if 'datos_aplicativo' not in st.session_state:
    st.session_state.datos_aplicativo = {}

if 'comentario_ta' not in st.session_state:
    st.session_state.comentario_ta = ''

if 'comentario_tb' not in st.session_state:
    st.session_state.comentario_tb = ''

if 'datos_calculados' not in st.session_state:
    st.session_state.datos_calculados = False

if 'counter' not in st.session_state:
    st.session_state.counter = 0

# ==============================================================
# FUNCIONES
# ==============================================================

def procesar_uebd(df):
    tiempos = {}
    detalle = []
    
    for idx, row in df.iterrows():
        try:
            rig = str(row.get('RigName', '')).strip().replace('PF-', 'PF')
            if not rig or rig == 'PF03':
                continue
            
            dt = pd.to_datetime(row.get('Time')) if pd.notna(row.get('Time')) else None
            if not dt:
                continue
            
            hora = dt.hour
            if hora >= 19:
                turno = 'A'
                fecha = (dt + pd.Timedelta(days=1)).strftime('%Y-%m-%d')
            elif hora < 7:
                turno = 'A'
                fecha = dt.strftime('%Y-%m-%d')
            else:
                turno = 'B'
                fecha = dt.strftime('%Y-%m-%d')
            
            key = f"{rig}_{fecha}_{turno}"
            duracion_hrs = float(row.get('Duration', 0)) / 3600 if pd.notna(row.get('Duration')) else 0
            estado = str(row.get('ShortCode', '')).strip() if pd.notna(row.get('ShortCode')) else ''
            codigo = str(row.get('CodeName', '')).strip() if pd.notna(row.get('CodeName')) else ''
            planificado = str(row.get('PlannedCodeName', '')).strip() if pd.notna(row.get('PlannedCodeName')) else ''
            
            if key not in tiempos:
                tiempos[key] = {'efectivo': 0.0, 'perforando': 0.0, 'demora_prog': 0.0,
                               'demora_no_prog': 0.0, 'mant_prog': 0.0, 'mant_no_prog': 0.0, 'reserva': 0.0}
            
            categoria = ''
            if estado == 'Efectivo':
                tiempos[key]['efectivo'] += duracion_hrs
                categoria = 'Efectivo'
                if '106_Efectivo_Perforando' in codigo:
                    tiempos[key]['perforando'] += duracion_hrs
            elif estado == 'Demora':
                if planificado == 'Programada':
                    tiempos[key]['demora_prog'] += duracion_hrs
                    categoria = 'Demora Programada'
                else:
                    tiempos[key]['demora_no_prog'] += duracion_hrs
                    categoria = 'Demora No Programada'
            elif estado == 'Mantencion':
                if planificado == 'Programada':
                    tiempos[key]['mant_prog'] += duracion_hrs
                    categoria = 'Mantención Programada'
                else:
                    tiempos[key]['mant_no_prog'] += duracion_hrs
                    categoria = 'Mantención No Programada'
            elif estado == 'Reserva':
                tiempos[key]['reserva'] += duracion_hrs
                categoria = 'Reserva'
            
            if duracion_hrs > 0 and categoria:
                detalle.append({'Equipo': rig, 'Fecha': fecha, 'Turno': turno,
                               'Categoria': categoria, 'Codigo': codigo, 'Horas': round(duracion_hrs, 3)})
        except:
            continue
    
    return tiempos, detalle


def procesar_qaqc(df):
    datos = {}
    for idx, row in df.iterrows():
        try:
            equipo = str(row.get('RigName', '')).strip().replace('PF-', 'PF')
            if not equipo or equipo == 'PF03':
                continue
            
            metros = float(row.get('RealLength', 0)) if pd.notna(row.get('RealLength')) else 0
            if metros <= 0 or metros > 50:
                continue
            
            start_time = pd.to_datetime(row.get('StartTime')) if pd.notna(row.get('StartTime')) else None
            if not start_time:
                continue
            
            hora = start_time.hour
            if hora >= 19:
                turno = 'A'
                fecha = (start_time + pd.Timedelta(days=1)).strftime('%Y-%m-%d')
            elif hora < 7:
                turno = 'A'
                fecha = start_time.strftime('%Y-%m-%d')
            else:
                turno = 'B'
                fecha = start_time.strftime('%Y-%m-%d')
            
            key = f"{equipo}_{fecha}_{turno}"
            if key not in datos:
                datos[key] = {'metros': 0, 'pozos': 0}
            datos[key]['metros'] += metros
            datos[key]['pozos'] += 1
        except:
            continue
    return datos


def procesar_aplicativo_pf03(df):
    datos = {}
    meses = {'ENE': '01', 'FEB': '02', 'MAR': '03', 'ABR': '04', 'MAY': '05', 'JUN': '06',
             'JUL': '07', 'AGO': '08', 'SEP': '09', 'OCT': '10', 'NOV': '11', 'DIC': '12'}
    
    for idx, row in df.iterrows():
        try:
            turno_str = str(row.get('FullShiftName', '')).strip()
            if not turno_str or 'nan' in turno_str.lower():
                continue
            
            equipo = str(row.get('Equipo', '')).strip().replace('PF-', 'PF')
            if equipo != 'PF03':
                continue
            
            partes = turno_str.split(' ')
            dia, mes, anio = partes[0].split('-')
            fecha = f"{anio}-{meses.get(mes.upper(), '01')}-{dia.zfill(2)}"
            turno = partes[1] if len(partes) > 1 else 'A'
            
            metros = float(str(row.get('Metros', '0')).replace(',', ''))
            key = f"PF03_{fecha}_{turno}"
            datos[key] = {'metros': metros}
        except:
            continue
    return datos


def cargar_excel_anterior(uploaded_file):
    try:
        xls = pd.ExcelFile(uploaded_file)
        
        if 'Metros' not in xls.sheet_names:
            return False, "No se encontró la hoja 'Metros'"
        
        df = pd.read_excel(xls, sheet_name='Metros')
        registros = 0
        
        # Reiniciar tabla
        st.session_state.tabla_datos = crear_tabla_vacia()
        
        for _, row in df.iterrows():
            fase = str(row.get('Fase', '')).strip() if pd.notna(row.get('Fase')) else ''
            equipo = str(row.get('Equipo', '')).strip() if pd.notna(row.get('Equipo')) else ''
            
            if not fase or not equipo or fase not in st.session_state.tabla_datos:
                continue
            
            # Buscar el equipo en la fase
            for i, fila in enumerate(st.session_state.tabla_datos[fase]):
                if fila['equipo'] == equipo:
                    st.session_state.tabla_datos[fase][i]['plan'] = float(row.get('Plan', 0)) if pd.notna(row.get('Plan')) else 0.0
                    st.session_state.tabla_datos[fase][i]['turno_a'] = float(row.get('Real_TA', 0)) if pd.notna(row.get('Real_TA')) else 0.0
                    st.session_state.tabla_datos[fase][i]['turno_b'] = float(row.get('Real_TB', 0)) if pd.notna(row.get('Real_TB')) else 0.0
                    registros += 1
                    break
        
        # Cargar comentarios
        if 'Comentarios' in xls.sheet_names:
            df_com = pd.read_excel(xls, sheet_name='Comentarios')
            if len(df_com) > 0:
                st.session_state.comentario_ta = str(df_com.iloc[0].get('turno_a', '')) if pd.notna(df_com.iloc[0].get('turno_a')) else ''
                st.session_state.comentario_tb = str(df_com.iloc[0].get('turno_b', '')) if pd.notna(df_com.iloc[0].get('turno_b')) else ''
        
        # Incrementar counter para forzar recreación de widgets
        st.session_state.counter += 1
        
        return True, registros
    except Exception as e:
        return False, str(e)


def calcular_indicadores_asarco(t, metros=0):
    efectivo = t.get('efectivo', 0)
    perforando = t.get('perforando', 0)
    demora_prog = t.get('demora_prog', 0)
    demora_no_prog = t.get('demora_no_prog', 0)
    mant_prog = t.get('mant_prog', 0)
    mant_no_prog = t.get('mant_no_prog', 0)
    reserva = t.get('reserva', 0)
    
    operativo = efectivo + reserva + demora_prog + demora_no_prog
    total_horas = operativo + mant_prog + mant_no_prog
    
    disponibilidad = (operativo / total_horas * 100) if total_horas > 0 else 0
    uebd = (efectivo / operativo * 100) if operativo > 0 else 0
    rend_efectivo = (metros / perforando) if perforando > 0 else 0
    rend_asarco = (metros / efectivo) if efectivo > 0 else 0
    
    return {'operativo': operativo, 'total_horas': total_horas, 'disponibilidad': disponibilidad, 
            'uebd': uebd, 'rend_efectivo': rend_efectivo, 'rend_asarco': rend_asarco}


def generar_excel(fecha):
    output = BytesIO()
    tabla = st.session_state.tabla_datos
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # HOJA METROS
        filas = []
        for fase in ['F12', 'F10', 'F09', 'F11']:
            for row in tabla[fase]:
                if row['equipo']:
                    total_real = row['turno_a'] + row['turno_b']
                    cump = (total_real / row['plan'] * 100) if row['plan'] > 0 else 0
                    filas.append({
                        'Fase': fase, 'Equipo': row['equipo'], 'Plan': row['plan'],
                        'Real_TA': row['turno_a'], 'Real_TB': row['turno_b'], 'Real_Total': total_real,
                        'Cumplimiento_%': round(cump, 1)
                    })
        pd.DataFrame(filas).to_excel(writer, sheet_name='Metros', index=False)
        
        # HOJA TIEMPOS
        if st.session_state.tiempos_uebd:
            filas_t = []
            for key, t in st.session_state.tiempos_uebd.items():
                partes = key.split('_')
                if len(partes) >= 3:
                    metros = st.session_state.datos_qaqc.get(key, {}).get('metros', 0)
                    ind = calcular_indicadores_asarco(t, metros)
                    filas_t.append({
                        'Equipo': partes[0], 'Fecha': partes[1], 'Turno': partes[2],
                        'Efectivo_h': round(t['efectivo'], 2), 'Perforando_h': round(t['perforando'], 2),
                        'Demora_Prog_h': round(t['demora_prog'], 2), 'Demora_NoProg_h': round(t['demora_no_prog'], 2),
                        'Mant_Prog_h': round(t['mant_prog'], 2), 'Mant_NoProg_h': round(t['mant_no_prog'], 2),
                        'Reserva_h': round(t['reserva'], 2), 'Disponibilidad_%': round(ind['disponibilidad'], 1),
                        'UEBD_%': round(ind['uebd'], 1), 'Metros': round(metros, 0), 'Rend_ASARCO': round(ind['rend_asarco'], 1)
                    })
            if filas_t:
                pd.DataFrame(filas_t).to_excel(writer, sheet_name='Tiempos_ASARCO', index=False)
        
        # HOJA CÓDIGOS
        if st.session_state.detalle_codigos:
            df_det = pd.DataFrame(st.session_state.detalle_codigos)
            df_agrup = df_det.groupby(['Equipo', 'Fecha', 'Turno', 'Categoria', 'Codigo']).agg({'Horas': 'sum'}).reset_index()
            df_agrup['Horas'] = df_agrup['Horas'].round(2)
            df_agrup.to_excel(writer, sheet_name='Detalle_Codigos', index=False)
        
        # HOJA COMENTARIOS
        pd.DataFrame([{'turno_a': st.session_state.comentario_ta, 'turno_b': st.session_state.comentario_tb}]).to_excel(writer, sheet_name='Comentarios', index=False)
    
    return output.getvalue()


# ==============================================================
# INTERFAZ
# ==============================================================

st.markdown('<div class="main-header"><h2 style="margin:0;">⛏️ Dashboard PyT - Análisis ASARCO</h2><p style="margin:5px 0 0 0;">Perforación y Tronadura · Los Pelambres</p></div>', unsafe_allow_html=True)

# SIDEBAR
with st.sidebar:
    st.header("📁 Cargar Archivos")
    
    # Excel Anterior
    st.subheader("📄 Excel Turno Anterior")
    file_ant = st.file_uploader("Seleccionar archivo", type=['xlsx'], key='file_ant')
    if st.button("📤 CARGAR DATOS", use_container_width=True, disabled=(file_ant is None), type="primary"):
        if file_ant:
            with st.spinner('⏳ Cargando...'):
                exito, resultado = cargar_excel_anterior(file_ant)
                if exito:
                    st.success(f"✅ {resultado} equipos cargados")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(f"❌ {resultado}")
    
    st.divider()
    
    # UEBD
    st.subheader("⏱️ UEBD (Tiempos)")
    file_uebd = st.file_uploader("Excel UEBD", type=['xlsx', 'xls'], key='file_uebd')
    if file_uebd:
        with st.spinner('⏳ Procesando...'):
            try:
                df_uebd = pd.read_excel(file_uebd, header=0)
                st.session_state.tiempos_uebd, st.session_state.detalle_codigos = procesar_uebd(df_uebd)
                st.success(f"✅ {len(st.session_state.tiempos_uebd)} equipos")
            except Exception as e:
                st.error(f"❌ {e}")
    
    st.divider()
    
    # QAQC
    st.subheader("📏 QAQC (Metros)")
    file_qaqc = st.file_uploader("Excel QAQC", type=['xlsx', 'xls'], key='file_qaqc')
    if file_qaqc:
        with st.spinner('⏳ Procesando...'):
            try:
                df_qaqc = pd.read_excel(file_qaqc, header=0)
                st.session_state.datos_qaqc = procesar_qaqc(df_qaqc)
                total_m = sum(v['metros'] for v in st.session_state.datos_qaqc.values())
                st.success(f"✅ {total_m:.0f} m")
            except Exception as e:
                st.error(f"❌ {e}")
    
    st.divider()
    
    # Aplicativo PF03
    st.subheader("📊 Aplicativo PF03")
    file_app = st.file_uploader("CSV Aplicativo", type=['csv'], key='file_app')
    if file_app:
        with st.spinner('⏳ Procesando...'):
            try:
                df_app = pd.read_csv(file_app, skiprows=3, encoding='utf-8-sig')
                st.session_state.datos_aplicativo = procesar_aplicativo_pf03(df_app)
                st.success(f"✅ {len(st.session_state.datos_aplicativo)} registros")
            except Exception as e:
                st.error(f"❌ {e}")

# Controles
col1, col2, col3 = st.columns([1.5, 1, 2.5])
with col1:
    fecha_sel = st.date_input("📅 Fecha", value=date.today())
with col2:
    turno_sel = st.radio("Turno", ["A", "B"], horizontal=True)

st.markdown("---")

# Botones de acción
col_a1, col_a2, col_a3, col_a4 = st.columns(4)

with col_a1:
    if st.button("🔄 Limpiar", use_container_width=True):
        st.session_state.tabla_datos = crear_tabla_vacia()
        st.session_state.counter += 1
        st.rerun()

with col_a2:
    if st.session_state.datos_qaqc:
        if st.button("📏 QAQC → Real", use_container_width=True):
            contador = 0
            for fase in st.session_state.tabla_datos:
                for i, row in enumerate(st.session_state.tabla_datos[fase]):
                    if row['equipo'] and row['equipo'] != 'PF03':
                        key = f"{row['equipo']}_{fecha_sel}_{turno_sel}"
                        if key in st.session_state.datos_qaqc:
                            m = st.session_state.datos_qaqc[key]['metros']
                            if turno_sel == 'A':
                                st.session_state.tabla_datos[fase][i]['turno_a'] = m
                            else:
                                st.session_state.tabla_datos[fase][i]['turno_b'] = m
                            contador += 1
            st.session_state.counter += 1
            st.success(f"✅ {contador} equipos")
            time.sleep(0.3)
            st.rerun()

with col_a3:
    if st.button("🔢 CALCULAR", use_container_width=True, type="primary"):
        st.session_state.datos_calculados = True
        st.rerun()

with col_a4:
    nombre = f"{fecha_sel.strftime('%Y%m%d')}_Turno{turno_sel}_ASARCO.xlsx"
    excel = generar_excel(fecha_sel)
    st.download_button("📥 Descargar", excel, nombre, use_container_width=True)

st.markdown("---")

# ==============================================================
# TABS
# ==============================================================

tab_metros, tab_pf03, tab_tiempos, tab_codigos, tab_formulas = st.tabs([
    "📝 Metros", "📊 Aplicativo PF03", "⏱️ Tiempos ASARCO", "🔍 Códigos", "📐 Fórmulas"
])

# TAB METROS
with tab_metros:
    gran_total_a = gran_total_b = gran_total_plan = 0
    c = st.session_state.counter  # Para forzar recreación de widgets
    
    for fase in ['F12', 'F10', 'F09', 'F11']:
        st.markdown(f'<div class="fase-header">📍 {fase}</div>', unsafe_allow_html=True)
        
        # Headers
        cols_h = st.columns([1.5, 1.2, 1.2, 1.2, 1, 1])
        for j, h in enumerate(["Equipo", "Plan", "Real TA", "Real TB", "Total", "Cump%"]):
            cols_h[j].markdown(f"**{h}**")
        
        total_f_a = total_f_b = total_f_plan = 0
        
        for i, row in enumerate(st.session_state.tabla_datos[fase]):
            cols = st.columns([1.5, 1.2, 1.2, 1.2, 1, 1])
            
            with cols[0]:
                eq_actual = row['equipo']
                eq_idx = EQUIPOS.index(eq_actual) if eq_actual in EQUIPOS else 0
                new_eq = st.selectbox("eq", EQUIPOS, index=eq_idx, key=f"eq_{fase}_{i}_{c}", label_visibility="collapsed")
                st.session_state.tabla_datos[fase][i]['equipo'] = new_eq
            
            with cols[1]:
                new_plan = st.number_input("pl", value=float(row['plan']), step=10.0, key=f"plan_{fase}_{i}_{c}", label_visibility="collapsed")
                st.session_state.tabla_datos[fase][i]['plan'] = new_plan
            
            with cols[2]:
                new_ta = st.number_input("ta", value=float(row['turno_a']), step=10.0, key=f"ta_{fase}_{i}_{c}", label_visibility="collapsed")
                st.session_state.tabla_datos[fase][i]['turno_a'] = new_ta
            
            with cols[3]:
                new_tb = st.number_input("tb", value=float(row['turno_b']), step=10.0, key=f"tb_{fase}_{i}_{c}", label_visibility="collapsed")
                st.session_state.tabla_datos[fase][i]['turno_b'] = new_tb
            
            total = new_ta + new_tb
            cump = (total / new_plan * 100) if new_plan > 0 else 0
            
            with cols[4]:
                st.markdown(f"**{total:.0f}**")
            with cols[5]:
                color = "#10B981" if cump >= 100 else "#F59E0B" if cump >= 80 else "#EF4444" if cump > 0 else "#9CA3AF"
                st.markdown(f"<span style='color:{color};font-weight:bold;'>{cump:.0f}%</span>", unsafe_allow_html=True)
            
            total_f_a += new_ta
            total_f_b += new_tb
            total_f_plan += new_plan
        
        # Total fase
        total_fase = total_f_a + total_f_b
        cump_fase = (total_fase / total_f_plan * 100) if total_f_plan > 0 else 0
        color_f = "#10B981" if cump_fase >= 100 else "#F59E0B" if cump_fase >= 80 else "#EF4444"
        
        st.markdown(f"""
        <div style="background:#E2E8F0; padding:10px 15px; border-radius:6px; margin:5px 0 15px 0;">
            <b>TOTAL {fase}:</b> TA: <b>{total_f_a:,.0f}</b> | TB: <b>{total_f_b:,.0f}</b> | 
            Total: <b>{total_fase:,.0f}</b> | Plan: <b>{total_f_plan:,.0f}</b> | 
            <span style="color:{color_f};">Cump: <b>{cump_fase:.1f}%</b></span>
        </div>
        """, unsafe_allow_html=True)
        
        gran_total_a += total_f_a
        gran_total_b += total_f_b
        gran_total_plan += total_f_plan
    
    # Total general
    gt = gran_total_a + gran_total_b
    gc = (gt / gran_total_plan * 100) if gran_total_plan > 0 else 0
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #00B5B8 0%, #EA6B2B 100%); color:white; padding:25px; border-radius:12px; margin-top:20px;">
        <h3 style="margin:0 0 15px 0;">📊 RESUMEN TOTAL</h3>
        <div style="display:flex; justify-content:space-around; flex-wrap:wrap; gap:15px;">
            <div style="text-align:center;"><div style="opacity:0.8;">Turno A</div><div style="font-size:1.8rem;font-weight:bold;">{gran_total_a:,.0f}</div></div>
            <div style="text-align:center;"><div style="opacity:0.8;">Turno B</div><div style="font-size:1.8rem;font-weight:bold;">{gran_total_b:,.0f}</div></div>
            <div style="text-align:center;"><div style="opacity:0.8;">Total</div><div style="font-size:1.8rem;font-weight:bold;">{gt:,.0f}</div></div>
            <div style="text-align:center;"><div style="opacity:0.8;">Plan</div><div style="font-size:1.8rem;font-weight:bold;">{gran_total_plan:,.0f}</div></div>
            <div style="text-align:center; background:rgba(255,255,255,0.2); padding:10px 20px; border-radius:8px;"><div style="opacity:0.8;">Cumplimiento</div><div style="font-size:1.8rem;font-weight:bold;">{gc:.1f}%</div></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# TAB APLICATIVO PF03
with tab_pf03:
    st.subheader("📊 Comparación PF03: Real vs Aplicativo")
    
    # Buscar PF03
    metros_real_a = metros_real_b = 0
    for row in st.session_state.tabla_datos['F09']:
        if row['equipo'] == 'PF03':
            metros_real_a = row['turno_a']
            metros_real_b = row['turno_b']
            break
    
    key_a = f"PF03_{fecha_sel}_A"
    key_b = f"PF03_{fecha_sel}_B"
    metros_app_a = st.session_state.datos_aplicativo.get(key_a, {}).get('metros', 0)
    metros_app_b = st.session_state.datos_aplicativo.get(key_b, {}).get('metros', 0)
    
    brecha_a = metros_real_a - metros_app_a
    brecha_b = metros_real_b - metros_app_b
    brecha_t = (metros_real_a + metros_real_b) - (metros_app_a + metros_app_b)
    
    # Tabla comparación
    col1, col2, col3, col4 = st.columns(4)
    col1.markdown("**Concepto**"); col2.markdown("**Turno A**"); col3.markdown("**Turno B**"); col4.markdown("**Total**")
    
    col1, col2, col3, col4 = st.columns(4)
    col1.write("Real"); col2.write(f"{metros_real_a:,.0f}"); col3.write(f"{metros_real_b:,.0f}"); col4.write(f"**{metros_real_a+metros_real_b:,.0f}**")
    
    col1, col2, col3, col4 = st.columns(4)
    col1.write("Aplicativo"); col2.write(f"{metros_app_a:,.0f}"); col3.write(f"{metros_app_b:,.0f}"); col4.write(f"**{metros_app_a+metros_app_b:,.0f}**")
    
    col1, col2, col3, col4 = st.columns(4)
    col1.write("**Brecha**")
    col2.markdown(f"<span style='color:{'#10B981' if brecha_a>=0 else '#EF4444'};font-weight:bold;'>{brecha_a:+,.0f}</span>", unsafe_allow_html=True)
    col3.markdown(f"<span style='color:{'#10B981' if brecha_b>=0 else '#EF4444'};font-weight:bold;'>{brecha_b:+,.0f}</span>", unsafe_allow_html=True)
    col4.markdown(f"<span style='color:{'#10B981' if brecha_t>=0 else '#EF4444'};font-weight:bold;font-size:1.2em;'>{brecha_t:+,.0f}</span>", unsafe_allow_html=True)
    
    if metros_real_a > 0 or metros_app_a > 0:
        fig = go.Figure()
        fig.add_trace(go.Bar(name='Real', x=['Turno A', 'Turno B'], y=[metros_real_a, metros_real_b], marker_color='#00B5B8'))
        fig.add_trace(go.Bar(name='Aplicativo', x=['Turno A', 'Turno B'], y=[metros_app_a, metros_app_b], marker_color='#EA6B2B'))
        fig.update_layout(barmode='group', height=350)
        st.plotly_chart(fig, use_container_width=True)

# TAB TIEMPOS
with tab_tiempos:
    if st.session_state.tiempos_uebd and st.session_state.datos_calculados:
        fecha_str = str(fecha_sel)
        datos = {k: v for k, v in st.session_state.tiempos_uebd.items() if fecha_str in k}
        
        if datos:
            filas = []
            for key, t in datos.items():
                partes = key.split('_')
                metros = st.session_state.datos_qaqc.get(key, {}).get('metros', 0)
                ind = calcular_indicadores_asarco(t, metros)
                filas.append({
                    'Equipo': partes[0], 'Turno': partes[2],
                    'Efectivo': round(t['efectivo'], 2), 'Dem.NoProg': round(t['demora_no_prog'], 2),
                    'Mant.NoProg': round(t['mant_no_prog'], 2), 'Disp%': round(ind['disponibilidad'], 1),
                    'UEBD%': round(ind['uebd'], 1), 'Metros': round(metros, 0), 'R.ASARCO': round(ind['rend_asarco'], 1)
                })
            st.dataframe(pd.DataFrame(filas).sort_values(['Equipo', 'Turno']), use_container_width=True, hide_index=True)
    elif st.session_state.tiempos_uebd:
        st.info("ℹ️ Presiona CALCULAR")
    else:
        st.info("📁 Carga UEBD")

# TAB CÓDIGOS
with tab_codigos:
    if st.session_state.detalle_codigos and st.session_state.datos_calculados:
        df_det = pd.DataFrame(st.session_state.detalle_codigos)
        df_fecha = df_det[df_det['Fecha'] == str(fecha_sel)]
        if len(df_fecha) > 0:
            resumen = df_fecha.groupby(['Categoria', 'Codigo']).agg({'Horas': 'sum'}).reset_index()
            resumen = resumen.sort_values('Horas', ascending=False)
            resumen['Horas'] = resumen['Horas'].round(2)
            st.dataframe(resumen, use_container_width=True, hide_index=True)
    elif st.session_state.detalle_codigos:
        st.info("ℹ️ Presiona CALCULAR")
    else:
        st.info("📁 Carga UEBD")

# TAB FÓRMULAS
with tab_formulas:
    st.markdown("""
    <div class="formula-box">
        <h3>📐 Fórmulas ASARCO</h3>
        <div class="formula-item"><strong>Operativo</strong><br><code>Efectivo + Reserva + Demora Prog + Demora No Prog</code></div>
        <div class="formula-item"><strong>Disponibilidad</strong><br><code>(Operativo / Total Horas) × 100</code></div>
        <div class="formula-item"><strong>UEBD</strong><br><code>(Efectivo / Operativo) × 100</code></div>
        <div class="formula-item"><strong>Rend. ASARCO</strong><br><code>Metros / Horas Efectivas</code></div>
    </div>
    """, unsafe_allow_html=True)

# Comentarios
st.markdown("---")
st.subheader("💬 Comentarios")
col1, col2 = st.columns(2)
with col1:
    st.session_state.comentario_ta = st.text_area("Turno A", value=st.session_state.comentario_ta, height=80)
with col2:
    st.session_state.comentario_tb = st.text_area("Turno B", value=st.session_state.comentario_tb, height=80)

# Footer
st.markdown("---")
st.markdown("""<div style="text-align:center; color:#64748B; padding:15px;">
<b style="color:#00B5B8;">HECHO POR MARIA IGNACIA FERNANDEZ - PILI 💙</b><br>
Dashboard PyT ASARCO v5.4 - Los Pelambres</div>""", unsafe_allow_html=True)
