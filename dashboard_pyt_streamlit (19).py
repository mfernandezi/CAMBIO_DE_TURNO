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
import json

st.set_page_config(page_title="Dashboard PyT ASARCO", page_icon="⛏️", layout="wide")

st.markdown("""
<style>
    .main-header {background: linear-gradient(135deg, #00B5B8 0%, #EA6B2B 100%); color: white; padding: 1.2rem 1.5rem; border-radius: 12px; margin-bottom: 1rem;}
    .fase-header {background: #1E293B; color: white; padding: 10px 15px; border-radius: 8px; margin: 15px 0; font-weight: bold;}
    .formula-box {background: linear-gradient(135deg, #1a365d, #2c5282); color: white; padding: 20px; border-radius: 12px; margin: 15px 0;}
    .formula-item {background: rgba(255,255,255,0.1); padding: 12px; border-radius: 8px; margin: 8px 0; border-left: 4px solid #00B5B8;}
    .success-box {background: #D1FAE5; border: 1px solid #10B981; padding: 10px 15px; border-radius: 8px; color: #065F46; margin: 5px 0;}
    .info-box {background: #DBEAFE; border: 1px solid #3B82F6; padding: 10px 15px; border-radius: 8px; color: #1E40AF;}
    .turno-anterior-box {background: #FEF3C7; border: 2px solid #F59E0B; padding: 15px; border-radius: 10px; margin: 10px 0;}
    .comparacion-box {background: #F0FDF4; border: 2px solid #22C55E; padding: 15px; border-radius: 10px; margin: 10px 0;}
    .brecha-positiva {color: #16A34A; font-weight: bold;}
    .brecha-negativa {color: #DC2626; font-weight: bold;}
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

# Mapeo de equipos a fases
EQUIPO_FASE = {}
for fase, equipos in ESTRUCTURA.items():
    for eq in equipos:
        if eq:
            EQUIPO_FASE[eq] = fase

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

if 'datos_qaqc_detalle' not in st.session_state:
    st.session_state.datos_qaqc_detalle = []

if 'datos_aplicativo' not in st.session_state:
    st.session_state.datos_aplicativo = {}

if 'datos_disponibilidad_pf03' not in st.session_state:
    st.session_state.datos_disponibilidad_pf03 = {}

if 'comentario_ta' not in st.session_state:
    st.session_state.comentario_ta = ''

if 'comentario_tb' not in st.session_state:
    st.session_state.comentario_tb = ''

if 'datos_calculados' not in st.session_state:
    st.session_state.datos_calculados = False

if 'counter' not in st.session_state:
    st.session_state.counter = 0

# Datos del turno anterior
if 'datos_turno_anterior' not in st.session_state:
    st.session_state.datos_turno_anterior = None

if 'turno_anterior_info' not in st.session_state:
    st.session_state.turno_anterior_info = {}

# ==============================================================
# FUNCIONES
# ==============================================================

def procesar_uebd(df):
    """Procesa UEBD para TODOS los equipos EXCEPTO PF03"""
    tiempos = {}
    detalle = []
    
    for idx, row in df.iterrows():
        try:
            rig = str(row.get('RigName', '')).strip().replace('PF-', 'PF')
            # Excluir PF03 del procesamiento UEBD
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
    """Procesa QAQC para TODOS los equipos EXCEPTO PF03"""
    datos = {}
    detalle_pozos = []
    
    for idx, row in df.iterrows():
        try:
            equipo = str(row.get('RigName', '')).strip().replace('PF-', 'PF')
            # Excluir PF03 del procesamiento QAQC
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
            
            # Guardar detalle para el archivo de turno
            detalle_pozos.append({
                'Equipo': equipo,
                'Fecha': fecha,
                'Turno': turno,
                'Pozo': str(row.get('HoleName', '')),
                'Plan': str(row.get('DrillPlanName', '')),
                'Metros_Real': round(metros, 2),
                'Metros_Plan': float(row.get('PlannedLength', 0)) if pd.notna(row.get('PlannedLength')) else 0,
                'Duracion_seg': float(row.get('TotalHoleTimeInSeconds', 0)) if pd.notna(row.get('TotalHoleTimeInSeconds')) else 0,
                'Rendimiento_mh': float(row.get('EffectivePerformance_MetersPerHour', 0)) if pd.notna(row.get('EffectivePerformance_MetersPerHour')) else 0,
                'Dureza_MPa': float(row.get('AvgHardness_MPa', 0)) if pd.notna(row.get('AvgHardness_MPa')) else 0,
                'Operador': str(row.get('OperatorName', '')) if pd.notna(row.get('OperatorName')) else ''
            })
        except:
            continue
    return datos, detalle_pozos


def procesar_disponibilidad_pf03(df):
    """Procesa el Reporte de Disponibilidad SOLO para PF03"""
    datos = {}
    meses = {'ENE': '01', 'FEB': '02', 'MAR': '03', 'ABR': '04', 'MAY': '05', 'JUN': '06',
             'JUL': '07', 'AGO': '08', 'SEP': '09', 'OCT': '10', 'NOV': '11', 'DIC': '12'}
    
    for idx, row in df.iterrows():
        try:
            turno_str = str(row.get('FullShiftName', '')).strip()
            if not turno_str or 'nan' in turno_str.lower():
                continue
            
            equipo = str(row.get('Equipo', '')).strip().replace('PF-', 'PF')
            # SOLO procesar PF03
            if equipo != 'PF03':
                continue
            
            partes = turno_str.split(' ')
            dia, mes, anio = partes[0].split('-')
            fecha = f"{anio}-{meses.get(mes.upper(), '01')}-{dia.zfill(2)}"
            turno = partes[1] if len(partes) > 1 else 'A'
            
            def parse_num(val):
                if pd.isna(val):
                    return 0.0
                return float(str(val).replace(',', ''))
            
            metros = parse_num(row.get('Metros', 0))
            efectivo = parse_num(row.get('Tp__Efectivo', 0))
            demora_prog = parse_num(row.get('Demora_Prog', 0))
            demora_nprog = parse_num(row.get('Demora_Nprog', 0))
            reserva = parse_num(row.get('Reserva', 0))
            mant_prog = parse_num(row.get('Mant__Prog', 0))
            mant_nprog = parse_num(row.get('Mant__Nprog', 0))
            id_uebd = parse_num(row.get('ID_UEBD', 0))
            id_disp_fisica = parse_num(row.get('ID_Disp__Física', 0))
            id_disp_mecanica = parse_num(row.get('ID_Disp__Mecánica', 0))
            
            key = f"PF03_{fecha}_{turno}"
            datos[key] = {
                'metros': metros,
                'efectivo': efectivo,
                'demora_prog': demora_prog,
                'demora_nprog': demora_nprog,
                'reserva': reserva,
                'mant_prog': mant_prog,
                'mant_nprog': mant_nprog,
                'id_uebd': id_uebd,
                'id_disp_fisica': id_disp_fisica,
                'id_disp_mecanica': id_disp_mecanica
            }
        except:
            continue
    return datos


def procesar_aplicativo_pf03(df):
    """Procesa CSV Aplicativo SOLO para PF03 (backup si no hay Reporte Disponibilidad)"""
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


def cargar_archivo_turno_anterior(uploaded_file):
    """Carga el archivo completo del turno anterior"""
    try:
        xls = pd.ExcelFile(uploaded_file)
        datos_cargados = {}
        
        # Cargar información del turno
        if 'Info_Turno' in xls.sheet_names:
            df_info = pd.read_excel(xls, sheet_name='Info_Turno')
            if len(df_info) > 0:
                st.session_state.turno_anterior_info = df_info.iloc[0].to_dict()
        
        # Cargar Metros
        if 'Metros' in xls.sheet_names:
            df = pd.read_excel(xls, sheet_name='Metros')
            registros = 0
            st.session_state.tabla_datos = crear_tabla_vacia()
            
            for _, row in df.iterrows():
                fase = str(row.get('Fase', '')).strip() if pd.notna(row.get('Fase')) else ''
                equipo = str(row.get('Equipo', '')).strip() if pd.notna(row.get('Equipo')) else ''
                
                if not fase or not equipo or fase not in st.session_state.tabla_datos:
                    continue
                
                for i, fila in enumerate(st.session_state.tabla_datos[fase]):
                    if fila['equipo'] == equipo:
                        st.session_state.tabla_datos[fase][i]['plan'] = float(row.get('Plan', 0)) if pd.notna(row.get('Plan')) else 0.0
                        st.session_state.tabla_datos[fase][i]['turno_a'] = float(row.get('Real_TA', 0)) if pd.notna(row.get('Real_TA')) else 0.0
                        st.session_state.tabla_datos[fase][i]['turno_b'] = float(row.get('Real_TB', 0)) if pd.notna(row.get('Real_TB')) else 0.0
                        registros += 1
                        break
            datos_cargados['metros'] = registros
        
        # Cargar Tiempos ASARCO
        if 'Tiempos_ASARCO' in xls.sheet_names:
            df_t = pd.read_excel(xls, sheet_name='Tiempos_ASARCO')
            for _, row in df_t.iterrows():
                equipo = str(row.get('Equipo', '')).strip() if pd.notna(row.get('Equipo')) else ''
                fecha = str(row.get('Fecha', '')).strip() if pd.notna(row.get('Fecha')) else ''
                turno = str(row.get('Turno', '')).strip() if pd.notna(row.get('Turno')) else ''
                if equipo and fecha and turno:
                    key = f"{equipo}_{fecha}_{turno}"
                    st.session_state.tiempos_uebd[key] = {
                        'efectivo': float(row.get('Efectivo_h', 0)) if pd.notna(row.get('Efectivo_h')) else 0,
                        'perforando': float(row.get('Perforando_h', 0)) if pd.notna(row.get('Perforando_h')) else 0,
                        'demora_prog': float(row.get('Demora_Prog_h', 0)) if pd.notna(row.get('Demora_Prog_h')) else 0,
                        'demora_no_prog': float(row.get('Demora_NoProg_h', 0)) if pd.notna(row.get('Demora_NoProg_h')) else 0,
                        'mant_prog': float(row.get('Mant_Prog_h', 0)) if pd.notna(row.get('Mant_Prog_h')) else 0,
                        'mant_no_prog': float(row.get('Mant_NoProg_h', 0)) if pd.notna(row.get('Mant_NoProg_h')) else 0,
                        'reserva': float(row.get('Reserva_h', 0)) if pd.notna(row.get('Reserva_h')) else 0
                    }
            datos_cargados['tiempos'] = len(df_t)
        
        # Cargar datos QAQC
        if 'QAQC_Resumen' in xls.sheet_names:
            df_q = pd.read_excel(xls, sheet_name='QAQC_Resumen')
            for _, row in df_q.iterrows():
                equipo = str(row.get('Equipo', '')).strip() if pd.notna(row.get('Equipo')) else ''
                fecha = str(row.get('Fecha', '')).strip() if pd.notna(row.get('Fecha')) else ''
                turno = str(row.get('Turno', '')).strip() if pd.notna(row.get('Turno')) else ''
                if equipo and fecha and turno:
                    key = f"{equipo}_{fecha}_{turno}"
                    st.session_state.datos_qaqc[key] = {
                        'metros': float(row.get('Metros', 0)) if pd.notna(row.get('Metros')) else 0,
                        'pozos': int(row.get('Pozos', 0)) if pd.notna(row.get('Pozos')) else 0
                    }
            datos_cargados['qaqc'] = len(df_q)
        
        # Cargar datos PF03
        if 'PF03_Disponibilidad' in xls.sheet_names:
            df_pf03 = pd.read_excel(xls, sheet_name='PF03_Disponibilidad')
            for _, row in df_pf03.iterrows():
                fecha = str(row.get('Fecha', '')).strip() if pd.notna(row.get('Fecha')) else ''
                turno = str(row.get('Turno', '')).strip() if pd.notna(row.get('Turno')) else ''
                if fecha and turno:
                    key = f"PF03_{fecha}_{turno}"
                    st.session_state.datos_disponibilidad_pf03[key] = {
                        'metros': float(row.get('Metros', 0)) if pd.notna(row.get('Metros')) else 0,
                        'efectivo': float(row.get('Efectivo_h', 0)) if pd.notna(row.get('Efectivo_h')) else 0,
                        'demora_prog': float(row.get('Demora_Prog_h', 0)) if pd.notna(row.get('Demora_Prog_h')) else 0,
                        'demora_nprog': float(row.get('Demora_NoProg_h', 0)) if pd.notna(row.get('Demora_NoProg_h')) else 0,
                        'reserva': float(row.get('Reserva_h', 0)) if pd.notna(row.get('Reserva_h')) else 0,
                        'mant_prog': float(row.get('Mant_Prog_h', 0)) if pd.notna(row.get('Mant_Prog_h')) else 0,
                        'mant_nprog': float(row.get('Mant_NoProg_h', 0)) if pd.notna(row.get('Mant_NoProg_h')) else 0,
                        'id_uebd': float(row.get('ID_UEBD_%', 0)) if pd.notna(row.get('ID_UEBD_%')) else 0,
                        'id_disp_fisica': float(row.get('Disp_Fisica_%', 0)) if pd.notna(row.get('Disp_Fisica_%')) else 0
                    }
            datos_cargados['pf03'] = len(df_pf03)
        
        # Cargar comentarios
        if 'Comentarios' in xls.sheet_names:
            df_com = pd.read_excel(xls, sheet_name='Comentarios')
            if len(df_com) > 0:
                st.session_state.comentario_ta = str(df_com.iloc[0].get('turno_a', '')) if pd.notna(df_com.iloc[0].get('turno_a')) else ''
                st.session_state.comentario_tb = str(df_com.iloc[0].get('turno_b', '')) if pd.notna(df_com.iloc[0].get('turno_b')) else ''
        
        st.session_state.counter += 1
        st.session_state.datos_turno_anterior = datos_cargados
        
        return True, datos_cargados
    except Exception as e:
        return False, str(e)


def calcular_indicadores_asarco(t, metros=0):
    efectivo = t.get('efectivo', 0)
    perforando = t.get('perforando', 0)
    demora_prog = t.get('demora_prog', 0)
    demora_no_prog = t.get('demora_no_prog', t.get('demora_nprog', 0))
    mant_prog = t.get('mant_prog', 0)
    mant_no_prog = t.get('mant_no_prog', t.get('mant_nprog', 0))
    reserva = t.get('reserva', 0)
    
    operativo = efectivo + reserva + demora_prog + demora_no_prog
    total_horas = operativo + mant_prog + mant_no_prog
    
    disponibilidad = (operativo / total_horas * 100) if total_horas > 0 else 0
    uebd = (efectivo / operativo * 100) if operativo > 0 else 0
    rend_efectivo = (metros / perforando) if perforando > 0 else 0
    rend_asarco = (metros / efectivo) if efectivo > 0 else 0
    
    return {'operativo': operativo, 'total_horas': total_horas, 'disponibilidad': disponibilidad, 
            'uebd': uebd, 'rend_efectivo': rend_efectivo, 'rend_asarco': rend_asarco}


def obtener_metros_archivo(equipo, fecha, turno):
    """Obtiene los metros del archivo (QAQC o Disponibilidad según equipo)"""
    key = f"{equipo}_{fecha}_{turno}"
    if equipo == 'PF03':
        return st.session_state.datos_disponibilidad_pf03.get(key, {}).get('metros', 0)
    else:
        return st.session_state.datos_qaqc.get(key, {}).get('metros', 0)


def generar_archivo_turno_completo(fecha, turno):
    """Genera archivo Excel completo con todos los datos del turno para el siguiente turno"""
    output = BytesIO()
    tabla = st.session_state.tabla_datos
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # HOJA INFO TURNO
        info = [{
            'Fecha_Generacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'Fecha_Turno': str(fecha),
            'Turno': turno,
            'Version': '2.0'
        }]
        pd.DataFrame(info).to_excel(writer, sheet_name='Info_Turno', index=False)
        
        # HOJA METROS
        filas = []
        for fase in ['F12', 'F10', 'F09', 'F11']:
            for row in tabla[fase]:
                if row['equipo']:
                    total_real = row['turno_a'] + row['turno_b']
                    cump = (total_real / row['plan'] * 100) if row['plan'] > 0 else 0
                    filas.append({
                        'Fase': fase, 'Equipo': row['equipo'], 
                        'Real_TA': row['turno_a'], 'Real_TB': row['turno_b'], 
                        'Plan': row['plan'], 'Real_Total': total_real,
                        'Cumplimiento_%': round(cump, 1)
                    })
        pd.DataFrame(filas).to_excel(writer, sheet_name='Metros', index=False)
        
        # HOJA TIEMPOS ASARCO (todos los equipos excepto PF03)
        if st.session_state.tiempos_uebd:
            filas_t = []
            for key, t in st.session_state.tiempos_uebd.items():
                partes = key.split('_')
                if len(partes) >= 3:
                    metros = st.session_state.datos_qaqc.get(key, {}).get('metros', 0)
                    pozos = st.session_state.datos_qaqc.get(key, {}).get('pozos', 0)
                    ind = calcular_indicadores_asarco(t, metros)
                    filas_t.append({
                        'Equipo': partes[0], 'Fecha': partes[1], 'Turno': partes[2],
                        'Fase': EQUIPO_FASE.get(partes[0], ''),
                        'Efectivo_h': round(t['efectivo'], 2), 'Perforando_h': round(t['perforando'], 2),
                        'Demora_Prog_h': round(t['demora_prog'], 2), 'Demora_NoProg_h': round(t['demora_no_prog'], 2),
                        'Mant_Prog_h': round(t['mant_prog'], 2), 'Mant_NoProg_h': round(t['mant_no_prog'], 2),
                        'Reserva_h': round(t['reserva'], 2), 
                        'Operativo_h': round(ind['operativo'], 2),
                        'Total_Horas': round(ind['total_horas'], 2),
                        'Disponibilidad_%': round(ind['disponibilidad'], 1),
                        'UEBD_%': round(ind['uebd'], 1), 
                        'Metros': round(metros, 1), 
                        'Pozos': pozos,
                        'Rend_ASARCO': round(ind['rend_asarco'], 1),
                        'Rend_Efectivo': round(ind['rend_efectivo'], 1)
                    })
            if filas_t:
                pd.DataFrame(filas_t).to_excel(writer, sheet_name='Tiempos_ASARCO', index=False)
        
        # HOJA QAQC RESUMEN
        if st.session_state.datos_qaqc:
            filas_q = []
            for key, datos in st.session_state.datos_qaqc.items():
                partes = key.split('_')
                if len(partes) >= 3:
                    filas_q.append({
                        'Equipo': partes[0], 'Fecha': partes[1], 'Turno': partes[2],
                        'Metros': round(datos['metros'], 1), 'Pozos': datos['pozos']
                    })
            if filas_q:
                pd.DataFrame(filas_q).to_excel(writer, sheet_name='QAQC_Resumen', index=False)
        
        # HOJA QAQC DETALLE POZOS
        if st.session_state.datos_qaqc_detalle:
            pd.DataFrame(st.session_state.datos_qaqc_detalle).to_excel(writer, sheet_name='QAQC_Detalle_Pozos', index=False)
        
        # HOJA PF03 DISPONIBILIDAD (solo datos de PF03)
        if st.session_state.datos_disponibilidad_pf03:
            filas_pf03 = []
            for key, datos in st.session_state.datos_disponibilidad_pf03.items():
                partes = key.split('_')
                if len(partes) >= 3:
                    filas_pf03.append({
                        'Equipo': 'PF03', 'Fecha': partes[1], 'Turno': partes[2],
                        'Metros': round(datos['metros'], 1),
                        'Efectivo_h': round(datos['efectivo'], 2),
                        'Demora_Prog_h': round(datos['demora_prog'], 2),
                        'Demora_NoProg_h': round(datos['demora_nprog'], 2),
                        'Reserva_h': round(datos['reserva'], 2),
                        'Mant_Prog_h': round(datos['mant_prog'], 2),
                        'Mant_NoProg_h': round(datos['mant_nprog'], 2),
                        'ID_UEBD_%': round(datos['id_uebd'], 1),
                        'Disp_Fisica_%': round(datos['id_disp_fisica'], 1),
                        'Disp_Mecanica_%': round(datos.get('id_disp_mecanica', 0), 1)
                    })
            if filas_pf03:
                pd.DataFrame(filas_pf03).to_excel(writer, sheet_name='PF03_Disponibilidad', index=False)
        
        # HOJA CÓDIGOS DETALLE
        if st.session_state.detalle_codigos:
            df_det = pd.DataFrame(st.session_state.detalle_codigos)
            df_agrup = df_det.groupby(['Equipo', 'Fecha', 'Turno', 'Categoria', 'Codigo']).agg({'Horas': 'sum'}).reset_index()
            df_agrup['Horas'] = df_agrup['Horas'].round(2)
            df_agrup.to_excel(writer, sheet_name='Detalle_Codigos', index=False)
        
        # HOJA RESUMEN ESTADÍSTICAS
        resumen = []
        for eq in ['PF07', 'PF21', 'PF22', 'PF23', 'PF24', 'PF25', 'PF26', 'PF03']:
            for t_sel in ['A', 'B']:
                key = f"{eq}_{fecha}_{t_sel}"
                metros = 0
                pozos = 0
                efectivo = 0
                disp = 0
                uebd = 0
                
                if eq == 'PF03':
                    if key in st.session_state.datos_disponibilidad_pf03:
                        d = st.session_state.datos_disponibilidad_pf03[key]
                        metros = d['metros']
                        efectivo = d['efectivo']
                        uebd = d['id_uebd']
                        disp = d['id_disp_fisica']
                else:
                    if key in st.session_state.datos_qaqc:
                        metros = st.session_state.datos_qaqc[key]['metros']
                        pozos = st.session_state.datos_qaqc[key]['pozos']
                    if key in st.session_state.tiempos_uebd:
                        t_data = st.session_state.tiempos_uebd[key]
                        efectivo = t_data['efectivo']
                        ind = calcular_indicadores_asarco(t_data, metros)
                        disp = ind['disponibilidad']
                        uebd = ind['uebd']
                
                if metros > 0 or efectivo > 0:
                    rend = (metros / efectivo) if efectivo > 0 else 0
                    resumen.append({
                        'Equipo': eq, 'Turno': t_sel,
                        'Fase': EQUIPO_FASE.get(eq, ''),
                        'Metros': round(metros, 1), 'Pozos': pozos,
                        'Efectivo_h': round(efectivo, 2),
                        'Disp_%': round(disp, 1), 'UEBD_%': round(uebd, 1),
                        'Rend_mh': round(rend, 1)
                    })
        if resumen:
            pd.DataFrame(resumen).to_excel(writer, sheet_name='Resumen_Estadisticas', index=False)
        
        # HOJA COMENTARIOS
        pd.DataFrame([{'turno_a': st.session_state.comentario_ta, 'turno_b': st.session_state.comentario_tb}]).to_excel(writer, sheet_name='Comentarios', index=False)
    
    return output.getvalue()


def generar_excel_simple(fecha):
    """Genera Excel simple para compatibilidad"""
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
                        'Fase': fase, 'Equipo': row['equipo'], 
                        'Real_TA': row['turno_a'], 'Real_TB': row['turno_b'],
                        'Plan': row['plan'], 'Real_Total': total_real,
                        'Cumplimiento_%': round(cump, 1)
                    })
        pd.DataFrame(filas).to_excel(writer, sheet_name='Metros', index=False)
        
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
    
    # Archivo del Turno Anterior
    st.subheader("🔄 Archivo Turno Anterior")
    st.markdown("<small>Carga todos los datos del turno pasado</small>", unsafe_allow_html=True)
    file_turno_ant = st.file_uploader("Archivo Turno Completo", type=['xlsx'], key='file_turno_ant')
    if st.button("📤 CARGAR TURNO ANTERIOR", use_container_width=True, disabled=(file_turno_ant is None), type="primary"):
        if file_turno_ant:
            with st.spinner('⏳ Cargando datos del turno anterior...'):
                exito, resultado = cargar_archivo_turno_anterior(file_turno_ant)
                if exito:
                    st.success(f"✅ Datos cargados correctamente")
                    if isinstance(resultado, dict):
                        for k, v in resultado.items():
                            st.info(f"  • {k}: {v} registros")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(f"❌ {resultado}")
    
    st.divider()
    
    # UEBD (sin PF03)
    st.subheader("⏱️ UEBD (Tiempos)")
    st.markdown("<small>Equipos: PF07, PF21-26 (sin PF03)</small>", unsafe_allow_html=True)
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
    
    # QAQC (sin PF03)
    st.subheader("📏 QAQC (Metros)")
    st.markdown("<small>Equipos: PF07, PF21-26 (sin PF03)</small>", unsafe_allow_html=True)
    file_qaqc = st.file_uploader("Excel QAQC", type=['xlsx', 'xls'], key='file_qaqc')
    if file_qaqc:
        with st.spinner('⏳ Procesando...'):
            try:
                df_qaqc = pd.read_excel(file_qaqc, header=0)
                st.session_state.datos_qaqc, st.session_state.datos_qaqc_detalle = procesar_qaqc(df_qaqc)
                total_m = sum(v['metros'] for v in st.session_state.datos_qaqc.values())
                st.success(f"✅ {total_m:.0f} m")
            except Exception as e:
                st.error(f"❌ {e}")
    
    st.divider()
    
    # Reporte Disponibilidad PF03
    st.subheader("📊 Disponibilidad PF03")
    st.markdown("<small>Solo PF03 (Perforadora 3)</small>", unsafe_allow_html=True)
    file_disp = st.file_uploader("CSV Disponibilidad", type=['csv'], key='file_disp')
    if file_disp:
        with st.spinner('⏳ Procesando...'):
            try:
                df_disp = pd.read_csv(file_disp, skiprows=3, encoding='utf-8-sig')
                st.session_state.datos_disponibilidad_pf03 = procesar_disponibilidad_pf03(df_disp)
                st.session_state.datos_aplicativo = procesar_aplicativo_pf03(df_disp)
                st.success(f"✅ {len(st.session_state.datos_disponibilidad_pf03)} turnos PF03")
            except Exception as e:
                st.error(f"❌ {e}")

# Controles
col1, col2, col3 = st.columns([1.5, 1, 2.5])
with col1:
    fecha_sel = st.date_input("📅 Fecha", value=date.today())
with col2:
    turno_sel = st.radio("Turno", ["A", "B"], horizontal=True)

# Mostrar info del turno anterior si existe
if st.session_state.turno_anterior_info:
    info = st.session_state.turno_anterior_info
    st.markdown(f"""
    <div class="turno-anterior-box">
        <b>📋 Datos cargados del turno anterior:</b><br>
        Fecha: <b>{info.get('Fecha_Turno', 'N/A')}</b> | 
        Turno: <b>{info.get('Turno', 'N/A')}</b> |
        Generado: <b>{info.get('Fecha_Generacion', 'N/A')}</b>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# Botones de acción
col_a1, col_a2, col_a3, col_a4, col_a5 = st.columns(5)

with col_a1:
    if st.button("🔄 Limpiar", use_container_width=True):
        st.session_state.tabla_datos = crear_tabla_vacia()
        st.session_state.tiempos_uebd = {}
        st.session_state.datos_qaqc = {}
        st.session_state.datos_qaqc_detalle = []
        st.session_state.datos_disponibilidad_pf03 = {}
        st.session_state.turno_anterior_info = {}
        st.session_state.counter += 1
        st.rerun()

with col_a2:
    if st.session_state.datos_qaqc or st.session_state.datos_disponibilidad_pf03:
        if st.button("📏 QAQC → Real", use_container_width=True):
            contador = 0
            for fase in st.session_state.tabla_datos:
                for i, row in enumerate(st.session_state.tabla_datos[fase]):
                    if row['equipo']:
                        key = f"{row['equipo']}_{fecha_sel}_{turno_sel}"
                        metros = 0
                        
                        # Para PF03, usar datos de disponibilidad
                        if row['equipo'] == 'PF03':
                            if key in st.session_state.datos_disponibilidad_pf03:
                                metros = st.session_state.datos_disponibilidad_pf03[key]['metros']
                        else:
                            # Para otros equipos, usar QAQC
                            if key in st.session_state.datos_qaqc:
                                metros = st.session_state.datos_qaqc[key]['metros']
                        
                        if metros > 0:
                            if turno_sel == 'A':
                                st.session_state.tabla_datos[fase][i]['turno_a'] = metros
                            else:
                                st.session_state.tabla_datos[fase][i]['turno_b'] = metros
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
    nombre_simple = f"{fecha_sel.strftime('%Y%m%d')}_Turno{turno_sel}_Metros.xlsx"
    excel_simple = generar_excel_simple(fecha_sel)
    st.download_button("📥 Excel Simple", excel_simple, nombre_simple, use_container_width=True)

with col_a5:
    nombre_completo = f"{fecha_sel.strftime('%Y%m%d')}_Turno{turno_sel}_COMPLETO.xlsx"
    excel_completo = generar_archivo_turno_completo(fecha_sel, turno_sel)
    st.download_button("📥 TURNO COMPLETO", excel_completo, nombre_completo, use_container_width=True, type="primary")

st.markdown("---")

# ==============================================================
# TABS
# ==============================================================

tab_metros, tab_comparacion, tab_tiempos, tab_pf03, tab_codigos, tab_formulas = st.tabs([
    "📝 Metros", "📊 Comparación Real vs Archivo", "⏱️ Tiempos ASARCO", "📊 PF03", "🔍 Códigos", "📐 Fórmulas"
])

# TAB METROS - Columnas: Equipo, Turno A, Turno B, Plan
with tab_metros:
    gran_total_a = gran_total_b = gran_total_plan = 0
    c = st.session_state.counter
    
    for fase in ['F12', 'F10', 'F09', 'F11']:
        st.markdown(f'<div class="fase-header">📍 {fase}</div>', unsafe_allow_html=True)
        
        # Headers: Equipo, Turno A, Turno B, Plan, Total, Cump%
        cols_h = st.columns([1.5, 1.2, 1.2, 1.2, 1, 1])
        for j, h in enumerate(["Equipo", "Turno A", "Turno B", "Plan", "Total", "Cump%"]):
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
                new_ta = st.number_input("ta", value=float(row['turno_a']), step=10.0, key=f"ta_{fase}_{i}_{c}", label_visibility="collapsed")
                st.session_state.tabla_datos[fase][i]['turno_a'] = new_ta
            
            with cols[2]:
                new_tb = st.number_input("tb", value=float(row['turno_b']), step=10.0, key=f"tb_{fase}_{i}_{c}", label_visibility="collapsed")
                st.session_state.tabla_datos[fase][i]['turno_b'] = new_tb
            
            with cols[3]:
                new_plan = st.number_input("pl", value=float(row['plan']), step=10.0, key=f"plan_{fase}_{i}_{c}", label_visibility="collapsed")
                st.session_state.tabla_datos[fase][i]['plan'] = new_plan
            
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

# TAB COMPARACIÓN REAL VS ARCHIVO
with tab_comparacion:
    st.subheader("📊 Comparación: Metros Reales vs Datos de Archivos")
    st.info("📌 Compara los metros ingresados manualmente con los datos de QAQC (otros equipos) y Disponibilidad (PF03)")
    
    # Crear tabla de comparación
    comparacion_data = []
    
    for fase in ['F09', 'F11', 'F10', 'F12']:
        for row in st.session_state.tabla_datos[fase]:
            if row['equipo']:
                equipo = row['equipo']
                real_a = row['turno_a']
                real_b = row['turno_b']
                
                # Obtener datos del archivo
                archivo_a = obtener_metros_archivo(equipo, fecha_sel, 'A')
                archivo_b = obtener_metros_archivo(equipo, fecha_sel, 'B')
                
                brecha_a = real_a - archivo_a
                brecha_b = real_b - archivo_b
                
                if real_a > 0 or real_b > 0 or archivo_a > 0 or archivo_b > 0:
                    comparacion_data.append({
                        'Fase': fase,
                        'Equipo': equipo,
                        'Real_TA': real_a,
                        'Archivo_TA': archivo_a,
                        'Brecha_TA': brecha_a,
                        'Real_TB': real_b,
                        'Archivo_TB': archivo_b,
                        'Brecha_TB': brecha_b,
                        'Fuente': 'Disponibilidad' if equipo == 'PF03' else 'QAQC'
                    })
    
    if comparacion_data:
        df_comp = pd.DataFrame(comparacion_data)
        
        # Mostrar por fase
        for fase in ['F09', 'F11', 'F10', 'F12']:
            df_fase = df_comp[df_comp['Fase'] == fase]
            if len(df_fase) > 0:
                st.markdown(f'<div class="fase-header">📍 {fase}</div>', unsafe_allow_html=True)
                
                # Headers
                cols_h = st.columns([1.2, 1, 1, 1, 1, 1, 1, 1])
                headers = ["Equipo", "Real TA", "Archivo TA", "Brecha TA", "Real TB", "Archivo TB", "Brecha TB", "Fuente"]
                for j, h in enumerate(headers):
                    cols_h[j].markdown(f"**{h}**")
                
                for _, r in df_fase.iterrows():
                    cols = st.columns([1.2, 1, 1, 1, 1, 1, 1, 1])
                    cols[0].write(r['Equipo'])
                    cols[1].write(f"{r['Real_TA']:,.0f}")
                    cols[2].write(f"{r['Archivo_TA']:,.0f}")
                    
                    # Brecha TA con color
                    brecha_a = r['Brecha_TA']
                    color_a = "brecha-positiva" if brecha_a >= 0 else "brecha-negativa"
                    cols[3].markdown(f"<span class='{color_a}'>{brecha_a:+,.0f}</span>", unsafe_allow_html=True)
                    
                    cols[4].write(f"{r['Real_TB']:,.0f}")
                    cols[5].write(f"{r['Archivo_TB']:,.0f}")
                    
                    # Brecha TB con color
                    brecha_b = r['Brecha_TB']
                    color_b = "brecha-positiva" if brecha_b >= 0 else "brecha-negativa"
                    cols[6].markdown(f"<span class='{color_b}'>{brecha_b:+,.0f}</span>", unsafe_allow_html=True)
                    
                    cols[7].write(r['Fuente'])
        
        # Gráfico de comparación
        st.markdown("### 📈 Gráfico Comparativo")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Gráfico Turno A
            fig_a = go.Figure()
            fig_a.add_trace(go.Bar(
                name='Real TA', 
                x=df_comp['Equipo'], 
                y=df_comp['Real_TA'],
                marker_color='#00B5B8'
            ))
            fig_a.add_trace(go.Bar(
                name='Archivo TA', 
                x=df_comp['Equipo'], 
                y=df_comp['Archivo_TA'],
                marker_color='#94A3B8'
            ))
            fig_a.update_layout(
                title='Turno A: Real vs Archivo',
                barmode='group',
                height=350
            )
            st.plotly_chart(fig_a, use_container_width=True)
        
        with col2:
            # Gráfico Turno B
            fig_b = go.Figure()
            fig_b.add_trace(go.Bar(
                name='Real TB', 
                x=df_comp['Equipo'], 
                y=df_comp['Real_TB'],
                marker_color='#EA6B2B'
            ))
            fig_b.add_trace(go.Bar(
                name='Archivo TB', 
                x=df_comp['Equipo'], 
                y=df_comp['Archivo_TB'],
                marker_color='#94A3B8'
            ))
            fig_b.update_layout(
                title='Turno B: Real vs Archivo',
                barmode='group',
                height=350
            )
            st.plotly_chart(fig_b, use_container_width=True)
        
        # Totales
        total_real = df_comp['Real_TA'].sum() + df_comp['Real_TB'].sum()
        total_archivo = df_comp['Archivo_TA'].sum() + df_comp['Archivo_TB'].sum()
        brecha_total = total_real - total_archivo
        
        st.markdown(f"""
        <div class="comparacion-box">
            <h4>📊 Resumen de Comparación</h4>
            <div style="display:flex; justify-content:space-around; flex-wrap:wrap; gap:20px;">
                <div style="text-align:center;"><div style="opacity:0.7;">Total Real</div><div style="font-size:1.5rem;font-weight:bold;">{total_real:,.0f} m</div></div>
                <div style="text-align:center;"><div style="opacity:0.7;">Total Archivo</div><div style="font-size:1.5rem;font-weight:bold;">{total_archivo:,.0f} m</div></div>
                <div style="text-align:center;"><div style="opacity:0.7;">Brecha Total</div><div style="font-size:1.5rem;font-weight:bold;color:{'#16A34A' if brecha_total >= 0 else '#DC2626'};">{brecha_total:+,.0f} m</div></div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.info("No hay datos para comparar. Ingresa metros y/o carga archivos QAQC/Disponibilidad.")

# TAB TIEMPOS ASARCO - Por Fase y Equipo con Gráficos
with tab_tiempos:
    st.subheader("⏱️ Tiempos ASARCO por Fase, Equipo y Turno")
    st.info("📌 Datos UEBD para equipos PF07, PF21-26. PF03 usa datos de Disponibilidad en su pestaña.")
    
    if (st.session_state.tiempos_uebd or st.session_state.datos_disponibilidad_pf03) and st.session_state.datos_calculados:
        fecha_str = str(fecha_sel)
        
        # Preparar datos para todas las fases
        datos_por_fase = {'F09': [], 'F11': [], 'F10': [], 'F12': []}
        
        # Datos de UEBD (sin PF03)
        for key, t in st.session_state.tiempos_uebd.items():
            if fecha_str in key:
                partes = key.split('_')
                equipo = partes[0]
                turno = partes[2]
                fase = EQUIPO_FASE.get(equipo, 'F09')
                
                metros = st.session_state.datos_qaqc.get(key, {}).get('metros', 0)
                pozos = st.session_state.datos_qaqc.get(key, {}).get('pozos', 0)
                ind = calcular_indicadores_asarco(t, metros)
                
                datos_por_fase[fase].append({
                    'Equipo': equipo,
                    'Turno': turno,
                    'Efectivo_h': round(t['efectivo'], 2),
                    'Perforando_h': round(t.get('perforando', 0), 2),
                    'Dem_Prog_h': round(t['demora_prog'], 2),
                    'Dem_NoProg_h': round(t['demora_no_prog'], 2),
                    'Mant_Prog_h': round(t['mant_prog'], 2),
                    'Mant_NoProg_h': round(t['mant_no_prog'], 2),
                    'Reserva_h': round(t['reserva'], 2),
                    'Disp_%': round(ind['disponibilidad'], 1),
                    'UEBD_%': round(ind['uebd'], 1),
                    'Metros': round(metros, 0),
                    'Pozos': pozos,
                    'Rend_m/h': round(ind['rend_asarco'], 1)
                })
        
        # Datos de PF03 desde Disponibilidad
        for key, d in st.session_state.datos_disponibilidad_pf03.items():
            if fecha_str in key:
                partes = key.split('_')
                turno = partes[2]
                rend = (d['metros'] / d['efectivo']) if d['efectivo'] > 0 else 0
                
                datos_por_fase['F09'].append({
                    'Equipo': 'PF03',
                    'Turno': turno,
                    'Efectivo_h': round(d['efectivo'], 2),
                    'Perforando_h': 0,
                    'Dem_Prog_h': round(d['demora_prog'], 2),
                    'Dem_NoProg_h': round(d['demora_nprog'], 2),
                    'Mant_Prog_h': round(d['mant_prog'], 2),
                    'Mant_NoProg_h': round(d['mant_nprog'], 2),
                    'Reserva_h': round(d['reserva'], 2),
                    'Disp_%': round(d['id_disp_fisica'], 1),
                    'UEBD_%': round(d['id_uebd'], 1),
                    'Metros': round(d['metros'], 0),
                    'Pozos': 0,
                    'Rend_m/h': round(rend, 1)
                })
        
        # Mostrar por fase
        for fase in ['F09', 'F11', 'F10', 'F12']:
            if datos_por_fase[fase]:
                st.markdown(f'<div class="fase-header">📍 {fase}</div>', unsafe_allow_html=True)
                
                df_fase = pd.DataFrame(datos_por_fase[fase])
                df_fase = df_fase.sort_values(['Equipo', 'Turno'])
                
                # Tabla de datos
                st.dataframe(df_fase, use_container_width=True, hide_index=True)
                
                # Gráficos para esta fase
                col1, col2 = st.columns(2)
                
                with col1:
                    # Gráfico de Efectivo por Turno
                    fig_ef = go.Figure()
                    df_pivot = df_fase.pivot_table(index='Equipo', columns='Turno', values='Efectivo_h', aggfunc='sum').fillna(0)
                    if 'A' in df_pivot.columns:
                        fig_ef.add_trace(go.Bar(name='Turno A', x=df_pivot.index, y=df_pivot['A'], marker_color='#00B5B8'))
                    if 'B' in df_pivot.columns:
                        fig_ef.add_trace(go.Bar(name='Turno B', x=df_pivot.index, y=df_pivot['B'], marker_color='#EA6B2B'))
                    fig_ef.update_layout(title=f'{fase}: Horas Efectivas por Turno', barmode='group', height=300)
                    st.plotly_chart(fig_ef, use_container_width=True)
                
                with col2:
                    # Gráfico de UEBD% por Turno
                    fig_uebd = go.Figure()
                    df_pivot_u = df_fase.pivot_table(index='Equipo', columns='Turno', values='UEBD_%', aggfunc='mean').fillna(0)
                    if 'A' in df_pivot_u.columns:
                        fig_uebd.add_trace(go.Bar(name='Turno A', x=df_pivot_u.index, y=df_pivot_u['A'], marker_color='#00B5B8'))
                    if 'B' in df_pivot_u.columns:
                        fig_uebd.add_trace(go.Bar(name='Turno B', x=df_pivot_u.index, y=df_pivot_u['B'], marker_color='#EA6B2B'))
                    fig_uebd.update_layout(title=f'{fase}: UEBD% por Turno', barmode='group', height=300)
                    st.plotly_chart(fig_uebd, use_container_width=True)
                
                st.markdown("---")
        
        # Resumen general con gráficos
        st.markdown("### 📊 Resumen General - Todos los Equipos")
        
        # Combinar todos los datos
        todos_datos = []
        for fase, datos in datos_por_fase.items():
            for d in datos:
                d['Fase'] = fase
                todos_datos.append(d)
        
        if todos_datos:
            df_todos = pd.DataFrame(todos_datos)
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Gráfico de metros por equipo
                fig_m = go.Figure()
                df_pivot_m = df_todos.pivot_table(index='Equipo', columns='Turno', values='Metros', aggfunc='sum').fillna(0)
                if 'A' in df_pivot_m.columns:
                    fig_m.add_trace(go.Bar(name='Turno A', x=df_pivot_m.index, y=df_pivot_m['A'], marker_color='#00B5B8'))
                if 'B' in df_pivot_m.columns:
                    fig_m.add_trace(go.Bar(name='Turno B', x=df_pivot_m.index, y=df_pivot_m['B'], marker_color='#EA6B2B'))
                fig_m.update_layout(title='Metros por Equipo y Turno', barmode='group', height=400)
                st.plotly_chart(fig_m, use_container_width=True)
            
            with col2:
                # Gráfico de rendimiento
                fig_r = go.Figure()
                df_pivot_r = df_todos.pivot_table(index='Equipo', columns='Turno', values='Rend_m/h', aggfunc='mean').fillna(0)
                if 'A' in df_pivot_r.columns:
                    fig_r.add_trace(go.Bar(name='Turno A', x=df_pivot_r.index, y=df_pivot_r['A'], marker_color='#00B5B8'))
                if 'B' in df_pivot_r.columns:
                    fig_r.add_trace(go.Bar(name='Turno B', x=df_pivot_r.index, y=df_pivot_r['B'], marker_color='#EA6B2B'))
                fig_r.update_layout(title='Rendimiento (m/h) por Equipo y Turno', barmode='group', height=400)
                st.plotly_chart(fig_r, use_container_width=True)
            
            # Totales
            total_metros = df_todos['Metros'].sum()
            total_efectivo = df_todos['Efectivo_h'].sum()
            prom_disp = df_todos['Disp_%'].mean()
            prom_uebd = df_todos['UEBD_%'].mean()
            rend_global = (total_metros / total_efectivo) if total_efectivo > 0 else 0
            
            st.markdown(f"""
            <div style="background: #1E293B; color:white; padding:20px; border-radius:12px; margin-top:20px;">
                <h4 style="margin:0 0 15px 0;">🎯 TOTALES DEL DÍA</h4>
                <div style="display:flex; justify-content:space-around; flex-wrap:wrap; gap:15px;">
                    <div style="text-align:center;"><div style="opacity:0.8;">Total Metros</div><div style="font-size:1.5rem;font-weight:bold;">{total_metros:,.0f}</div></div>
                    <div style="text-align:center;"><div style="opacity:0.8;">Total Efectivo</div><div style="font-size:1.5rem;font-weight:bold;">{total_efectivo:.1f} h</div></div>
                    <div style="text-align:center;"><div style="opacity:0.8;">Disp. Prom.</div><div style="font-size:1.5rem;font-weight:bold;">{prom_disp:.1f}%</div></div>
                    <div style="text-align:center;"><div style="opacity:0.8;">UEBD Prom.</div><div style="font-size:1.5rem;font-weight:bold;">{prom_uebd:.1f}%</div></div>
                    <div style="text-align:center;"><div style="opacity:0.8;">Rend. Global</div><div style="font-size:1.5rem;font-weight:bold;">{rend_global:.1f} m/h</div></div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    elif st.session_state.tiempos_uebd or st.session_state.datos_disponibilidad_pf03:
        st.info("ℹ️ Presiona CALCULAR para ver los datos")
    else:
        st.info("📁 Carga archivos UEBD y/o Disponibilidad")

# TAB PF03 (DISPONIBILIDAD)
with tab_pf03:
    st.subheader("📊 PF03 - Datos del Reporte de Disponibilidad")
    st.info("📌 Los datos de PF03 provienen exclusivamente del Reporte de Disponibilidad")
    
    # Buscar datos de PF03 para la fecha seleccionada
    key_a = f"PF03_{fecha_sel}_A"
    key_b = f"PF03_{fecha_sel}_B"
    
    datos_a = st.session_state.datos_disponibilidad_pf03.get(key_a, {})
    datos_b = st.session_state.datos_disponibilidad_pf03.get(key_b, {})
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### Turno A")
        if datos_a:
            st.metric("Metros", f"{datos_a.get('metros', 0):,.1f}")
            st.metric("Efectivo (h)", f"{datos_a.get('efectivo', 0):.2f}")
            st.metric("ID UEBD (%)", f"{datos_a.get('id_uebd', 0):.1f}")
            st.metric("Disp. Física (%)", f"{datos_a.get('id_disp_fisica', 0):.1f}")
        else:
            st.warning("Sin datos para Turno A")
    
    with col2:
        st.markdown("### Turno B")
        if datos_b:
            st.metric("Metros", f"{datos_b.get('metros', 0):,.1f}")
            st.metric("Efectivo (h)", f"{datos_b.get('efectivo', 0):.2f}")
            st.metric("ID UEBD (%)", f"{datos_b.get('id_uebd', 0):.1f}")
            st.metric("Disp. Física (%)", f"{datos_b.get('id_disp_fisica', 0):.1f}")
        else:
            st.warning("Sin datos para Turno B")
    
    # Gráfico comparativo PF03
    if datos_a or datos_b:
        st.markdown("### 📈 Comparación Turno A vs B")
        
        fig_pf03 = go.Figure()
        categorias = ['Metros', 'Efectivo (h)', 'UEBD %', 'Disp %']
        valores_a = [
            datos_a.get('metros', 0),
            datos_a.get('efectivo', 0) * 10,  # Escalar para visualización
            datos_a.get('id_uebd', 0),
            datos_a.get('id_disp_fisica', 0)
        ]
        valores_b = [
            datos_b.get('metros', 0),
            datos_b.get('efectivo', 0) * 10,
            datos_b.get('id_uebd', 0),
            datos_b.get('id_disp_fisica', 0)
        ]
        
        fig_pf03.add_trace(go.Bar(name='Turno A', x=categorias, y=valores_a, marker_color='#00B5B8'))
        fig_pf03.add_trace(go.Bar(name='Turno B', x=categorias, y=valores_b, marker_color='#EA6B2B'))
        fig_pf03.update_layout(title='PF03: Comparación por Turno', barmode='group', height=350)
        st.plotly_chart(fig_pf03, use_container_width=True)
    
    # Tabla detallada de PF03
    if st.session_state.datos_disponibilidad_pf03:
        st.markdown("### Historial PF03")
        filas_pf03 = []
        for key, d in st.session_state.datos_disponibilidad_pf03.items():
            partes = key.split('_')
            if len(partes) >= 3:
                rend = (d['metros'] / d['efectivo']) if d['efectivo'] > 0 else 0
                filas_pf03.append({
                    'Fecha': partes[1], 'Turno': partes[2],
                    'Metros': round(d['metros'], 1),
                    'Efectivo_h': round(d['efectivo'], 2),
                    'Demora_Prog': round(d['demora_prog'], 2),
                    'Demora_NoProg': round(d['demora_nprog'], 2),
                    'Reserva': round(d['reserva'], 2),
                    'UEBD_%': round(d['id_uebd'], 1),
                    'Disp_%': round(d['id_disp_fisica'], 1),
                    'Rend_m/h': round(rend, 1)
                })
        if filas_pf03:
            df_pf03 = pd.DataFrame(filas_pf03).sort_values(['Fecha', 'Turno'], ascending=[False, True])
            st.dataframe(df_pf03, use_container_width=True, hide_index=True)

# TAB CÓDIGOS
with tab_codigos:
    if st.session_state.detalle_codigos and st.session_state.datos_calculados:
        st.subheader("🔍 Detalle de Códigos ASARCO")
        
        df_det = pd.DataFrame(st.session_state.detalle_codigos)
        df_fecha = df_det[df_det['Fecha'] == str(fecha_sel)]
        
        if len(df_fecha) > 0:
            # Selector de turno
            turno_cod = st.radio("Filtrar por turno:", ["Todos", "A", "B"], horizontal=True, key="turno_codigos")
            
            if turno_cod != "Todos":
                df_fecha = df_fecha[df_fecha['Turno'] == turno_cod]
            
            # Resumen por categoría
            resumen = df_fecha.groupby(['Categoria', 'Codigo']).agg({'Horas': 'sum'}).reset_index()
            resumen = resumen.sort_values('Horas', ascending=False)
            resumen['Horas'] = resumen['Horas'].round(2)
            
            st.dataframe(resumen, use_container_width=True, hide_index=True)
            
            # Gráfico de distribución
            fig_cod = px.pie(
                resumen.head(10), 
                values='Horas', 
                names='Categoria',
                title='Distribución de Horas por Categoría'
            )
            st.plotly_chart(fig_cod, use_container_width=True)
        else:
            st.info("No hay datos de códigos para la fecha seleccionada")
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
    
    <div class="info-box" style="margin-top:20px;">
        <h4>📌 Fuentes de Datos</h4>
        <ul>
            <li><b>PF03:</b> Datos exclusivos del Reporte de Disponibilidad</li>
            <li><b>PF07, PF21-26:</b> Datos de UEBD (tiempos) y QAQC (metros)</li>
        </ul>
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
Dashboard PyT ASARCO v6.1 - Los Pelambres<br>
<small>Archivo de Turno Completo para cambio de turno</small></div>""", unsafe_allow_html=True)
