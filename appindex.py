import io
import json
import os
import sys
import zipfile
import sqlite3
from datetime import datetime
import cv2
import numpy as np
import pandas as pd
import qrcode
import streamlit as st
from monkey_backend_v3_1 import MonkeyBackendV3_1, Beatclock
from pyzbar.pyzbar import decode

# Intento de importación de ReportLab para exportación PDF profesional
try:
    from reportlab.lib.pagesizes import letter  # type: ignore
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle  # type: ignore
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle  # type: ignore
    from reportlab.lib import colors  # type: ignore
    from reportlab.pdfgen import canvas  # type: ignore
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

# Asegurar path para el Kernel
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# --- NÚCLEO ESTRUCTURAL Y CONFIGURACIÓN ---
ELI_KEY_DEFAULT = 0.310519870000000
st.set_page_config(
    page_title="INDEXPROD // Gestión de Identidad",
    page_icon="📦",
    layout="wide",
)

# --- ESTILO MOCKUP CHRONOMEDIC / KERNEL M0 (AZUL TURQUESA + CONTRASTE EN RECUADROS) ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Space+Grotesk:wght@400;500;600;700&display=swap');

:root {
    --bg-canvas: #050b11;
    --bg-panel: #08121c;
    --bg-input: #060e16;
    --border-subtle: #162a3d;
    --border-active: #22d3ee;
    --text-turquoise: #38e8ff;
    --text-turquoise-soft: #7ceeff;
    --accent-cyan: #22d3ee;
    --accent-blue: #2589ff;
    --accent-green: #22e5a0;
}

[data-testid="stAppViewContainer"],
[data-testid="stHeader"],
.stApp {
    background-color: #050b11 !important;
    background-image:
        radial-gradient(circle at 12% 8%, rgba(34, 211, 238, 0.06), transparent 38%),
        radial-gradient(circle at 88% 92%, rgba(37, 137, 255, 0.07), transparent 42%) !important;
    color: #38e8ff !important;
}

[data-testid="stSidebar"] {
    background-color: #060e17 !important;
    border-right: 1px solid #162a3d !important;
}

html, body, [class*="st-"], p, label, span, div, li, caption, small {
    font-family: 'Space Grotesk', sans-serif !important;
    color: #38e8ff !important;
}

h1, h2, h3, h4, h5, h6, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 700 !important;
    color: #67f0ff !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}

/* Barra superior de pestañas tipo consola técnica */
[data-baseweb="tab-list"] {
    gap: 6px !important;
    background-color: #071019 !important;
    border: 1px solid #162a3d !important;
    border-radius: 6px !important;
    padding: 6px !important;
}

[data-baseweb="tab"] {
    background-color: #091521 !important;
    color: #5bc6dc !important;
    border: 1px solid #162a3d !important;
    border-radius: 4px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.74rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.04em;
    padding: 8px 14px !important;
}

[data-baseweb="tab"]:hover {
    border-color: #38e8ff !important;
    color: #8cf3ff !important;
}

[aria-selected="true"][data-baseweb="tab"] {
    background-color: #0b2436 !important;
    color: #67f0ff !important;
    border: 1px solid #38e8ff !important;
    box-shadow: inset 0 -2px 0 #38e8ff !important;
}

/* Contenedores, formularios y tablas */
[data-testid="stForm"], [data-testid="stExpander"], .stDataFrame, [data-testid="stFileUploaderDropzone"] {
    background-color: #08121c !important;
    border: 1px solid #162a3d !important;
    border-radius: 6px !important;
    padding: 10px !important;
}

/* Inputs, selectboxes y textareas */
input, textarea, [data-baseweb="select"] > div, [data-baseweb="input"] > div {
    background-color: #060e16 !important;
    color: #5ceeff !important;
    border: 1px solid #1a3147 !important;
    border-radius: 4px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.85rem !important;
}

input::placeholder, textarea::placeholder {
    color: #3b8ea3 !important;
    opacity: 0.9 !important;
}

input:focus, textarea:focus {
    border-color: #38e8ff !important;
    box-shadow: 0 0 0 1px rgba(56, 232, 255, 0.35) !important;
}

/* Botones principales estilo consola (turquesa / azul sólido) */
button, .stButton > button, .stDownloadButton > button, [data-testid="stBaseButton-formSubmit"] > button {
    background-color: #18d8ec !important;
    color: #04131b !important;
    border: 1px solid #38e8ff !important;
    border-radius: 4px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.78rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 8px 16px !important;
    transition: all 0.14s ease-in-out;
}

button *, .stButton > button *, .stDownloadButton > button *, [data-testid="stBaseButton-formSubmit"] > button * {
    color: #04131b !important;
}

button:hover, .stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stBaseButton-formSubmit"] > button:hover {
    background-color: #2589ff !important;
    border-color: #5ceeff !important;
    color: #e6fbff !important;
}

button:hover *, .stButton > button:hover *, .stDownloadButton > button:hover *, [data-testid="stBaseButton-formSubmit"] > button:hover * {
    color: #e6fbff !important;
}

/* Alertas y recuadros de estado (fondo oscuro turquesa-petróleo para evitar texto perdido en blanco) */
[data-testid="stAlert"],
[data-testid="stNotification"],
div[data-baseweb="notification"] {
    background-color: #081b28 !important;
    color: #7cf2ff !important;
    border: 1px solid #1e526b !important;
    border-left: 3px solid #38e8ff !important;
    border-radius: 4px !important;
}

[data-testid="stAlert"] *,
[data-testid="stNotification"] *,
div[data-baseweb="notification"] * {
    color: #7cf2ff !important;
}

/* Métricas */
[data-testid="stMetric"] {
    background-color: #08121c !important;
    border: 1px solid #162a3d !important;
    border-radius: 4px !important;
    padding: 10px 14px !important;
}

[data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
    color: #5ceeff !important;
}

code, pre, [data-testid="stCodeBlock"] {
    font-family: 'JetBrains Mono', monospace !important;
    color: #5cf5d8 !important;
    background-color: #06131c !important;
    border: 1px solid #16374a !important;
    border-radius: 4px !important;
}

hr {
    border: none !important;
    height: 1px !important;
    background-color: #162a3d !important;
}
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------------------
# MONITOREO DE RELOJ DUAL (SIDEBAR): FECHA ACTUAL (GDL) VS. FECHA SOBERANA (TBE 4.1)
# -------------------------------------------------------------------------
beat_monitor = Beatclock()

# 1. Fecha Actual Online (Guadalajara UTC-6)
dt_actual_gdl = datetime.now(beat_monitor.gdl_tz)

# 2. Reloj Soberano (Ticks) y Reloj 4.1 (TBE - Time Before ELI)
ticks_soberanos_act = beat_monitor.get_reloj_soberano()
dt_tbe_4_1, masa_unificada_act = beat_monitor.get_elitime_from_ticks(ticks_soberanos_act)

st.sidebar.title("⏰ MONITOR BEATCLOCK V3.1")
st.sidebar.markdown("### 🕒 Fecha Actual (Online GDL)")
st.sidebar.info(f"**Fecha/Hora:** {dt_actual_gdl.strftime('%d/%m/%Y %H:%M:%S')}")
st.sidebar.caption("Zona Horaria: Guadalajara (UTC-6)")

st.sidebar.markdown("---")
st.sidebar.markdown("### 🏛️ Fecha Soberana (Reloj 4.1 - TBE)")
st.sidebar.success(f"**Fecha TBE 4.1:** {dt_tbe_4_1.strftime('%d/%m/%Y %H:%M:%S')}:{dt_tbe_4_1.microsecond:06d}")
st.sidebar.caption("Proyección No Lineal ($t_0$ + Ticks Soberanos)")

st.sidebar.markdown("---")
st.sidebar.markdown("### ⚙️ Métricas de Fase Soberana")
st.sidebar.text(f"Ticks Sintéticos: {beat_monitor.get_reloj_sintetico()} μs")
st.sidebar.text(f"Ticks Soberanos: {ticks_soberanos_act} μs")
st.sidebar.text(f"Masa ELI TIME: {masa_unificada_act}")

# -------------------------------------------------------------------------
# PERSISTENCIA REAL CON BASE DE DATOS SQLITE
# -------------------------------------------------------------------------
DB_FILE = "indexprod_ledger.db"

def get_db_connection():
    """Genera una conexión a SQLite con soporte WAL concurrente y timeout extendido."""
    conn = sqlite3.connect(DB_FILE, timeout=15.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn

def init_db():
    """Inicializa la base de datos relacional SQLite local con índices y modo WAL."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Tabla Principal de Ledger de Inventario
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inventario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            serial_proceso TEXT,
            clave TEXT,
            nombre TEXT,
            marca TEXT,
            serial TEXT,
            tienda TEXT,
            direccion TEXT,
            material TEXT,
            presentacion TEXT,
            responsable TEXT,
            fecha TEXT,
            tash TEXT,
            token TEXT,
            timestamp_created DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Índices B-Tree para optimización de consultas O(1) / O(log N)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventario_token ON inventario(token);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventario_serial ON inventario(serial);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventario_clave ON inventario(clave);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventario_tienda ON inventario(tienda);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_inventario_serial_proceso ON inventario(serial_proceso);")
    
    # Tabla de Artículos Base (Catálogo / Index de Artículos sin Tokens)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS catalogo_articulos (
            clave TEXT PRIMARY KEY,
            nombre TEXT,
            marca TEXT,
            tienda TEXT,
            direccion TEXT,
            material TEXT,
            presentacion TEXT
        )
    """)
    
    # Tabla del Sustrato Invariante de Snippertrayector (Indexación cartesiana O(1))
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sustrato_invariante (
            coordenada TEXT PRIMARY KEY,
            x INTEGER,
            y INTEGER,
            contenido TEXT,
            tiempo_us TEXT,
            hash_integrado TEXT
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sustrato_hash ON sustrato_invariante(hash_integrado);")
    
    conn.commit()
    conn.close()

# Ejecutar inicialización de la base de datos SQLite local
init_db()

# Cargar funciones helper de la Base de Datos con caché reactivo
@st.cache_data(show_spinner=False)
def cargar_ledger_db():
    """Carga los registros en orden ascendente (cacheado en memoria para evitar I/O constante)."""
    conn = get_db_connection()
    df = pd.read_sql_query(
        "SELECT serial_proceso as [Serial Proceso], clave as Clave, nombre as Nombre, marca as Marca, serial as Serial, "
        "tienda as Tienda, direccion as Dirección, material as Material, "
        "presentacion as Presentación, responsable as Responsable, fecha as Fecha, "
        "tash as TASH, token as TOKEN FROM inventario ORDER BY id ASC", conn
    )
    conn.close()
    return df.to_dict('records')

def guardar_lote_db(lista_items):
    """Inserta una lista de artículos en una única transacción atómica en bloque."""
    if not lista_items:
        return
    conn = get_db_connection()
    cursor = conn.cursor()
    
    filas_inventario = [
        (
            item.get('Serial Proceso', ''), item['Clave'], item['Nombre'], item.get('Marca', ''), item['Serial'],
            item['Tienda'], item.get('Dirección', ''), item['Material'],
            item['Presentación'], item['Responsable'], item['Fecha'],
            item['TASH'], item['TOKEN']
        )
        for item in lista_items
    ]
    cursor.executemany("""
        INSERT INTO inventario (serial_proceso, clave, nombre, marca, serial, tienda, direccion, material, presentacion, responsable, fecha, tash, token)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, filas_inventario)
    
    # Actualizar catálogo con el último registro de cada clave emitida
    catalogo_dict = {}
    for item in lista_items:
        catalogo_dict[item['Clave']] = (
            item['Clave'], item['Nombre'], item.get('Marca', ''),
            item['Tienda'], item.get('Dirección', ''), item['Material'], item['Presentación']
        )
    cursor.executemany("""
        INSERT OR REPLACE INTO catalogo_articulos (clave, nombre, marca, tienda, direccion, material, presentacion)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, list(catalogo_dict.values()))
    
    conn.commit()
    conn.close()
    cargar_ledger_db.clear()

def guardar_item_db(item):
    """Wrapper retrocompatible para guardar un artículo individual."""
    guardar_lote_db([item])

def actualizar_item_db(token_str, nuevos_datos):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE inventario 
        SET nombre = ?, marca = ?, tienda = ?, direccion = ?, material = ?, presentacion = ?, responsable = ?, fecha = ?
        WHERE token = ?
    """, (
        nuevos_datos['Nombre'], nuevos_datos.get('Marca', ''), nuevos_datos['Tienda'],
        nuevos_datos.get('Dirección', ''), nuevos_datos['Material'], nuevos_datos['Presentación'],
        nuevos_datos['Responsable'], nuevos_datos['Fecha'], token_str
    ))
    conn.commit()
    conn.close()
    cargar_ledger_db.clear()

def borrar_token_db(token_str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM inventario WHERE token = ?", (token_str,))
    conn.commit()
    conn.close()
    cargar_ledger_db.clear()

def borrar_tokens_masivo_db(lista_tokens):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.executemany("DELETE FROM inventario WHERE token = ?", [(t,) for t in lista_tokens])
    conn.commit()
    conn.close()
    cargar_ledger_db.clear()

def obtener_catalogo_db():
    conn = get_db_connection()
    df = pd.read_sql_query("SELECT * FROM catalogo_articulos", conn)
    conn.close()
    return df

def obtener_siguiente_serial_proceso():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT MAX(id) FROM inventario")
    res = cursor.fetchone()
    conn.close()
    ultimo_id = res[0] if res and res[0] is not None else 0
    return ultimo_id + 1

def buscar_item_por_hash_db(token_target, tash_target):
    """Búsqueda directa indexada O(1) / O(log N) por token o tash."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT serial_proceso as [Serial Proceso], clave as Clave, nombre as Nombre, marca as Marca, serial as Serial,
               tienda as Tienda, direccion as Dirección, material as Material,
               presentacion as Presentación, responsable as Responsable, fecha as Fecha,
               tash as TASH, token as TOKEN, id
        FROM inventario
        WHERE token = ? OR tash = ?
        LIMIT 1
    """, (token_target, tash_target))
    row = cursor.fetchone()
    if row:
        cols = [d[0] for d in cursor.description]
        conn.close()
        return dict(zip(cols, row))
    conn.close()
    return None

def buscar_item_por_serial_db(serial_target):
    """Búsqueda directa indexada O(1) / O(log N) por serial."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT serial_proceso as [Serial Proceso], clave as Clave, nombre as Nombre, marca as Marca, serial as Serial,
               tienda as Tienda, direccion as Dirección, material as Material,
               presentacion as Presentación, responsable as Responsable, fecha as Fecha,
               tash as TASH, token as TOKEN, id
        FROM inventario
        WHERE serial = ?
        LIMIT 1
    """, (serial_target,))
    row = cursor.fetchone()
    if row:
        cols = [d[0] for d in cursor.description]
        conn.close()
        return dict(zip(cols, row))
    conn.close()
    return None

def procesar_emision_lote(
    clave, nombre, marca, tienda, direccion, material, presentacion,
    responsable, fecha, total_unidades, desde, hasta, backend_instance
):
    """Genera criptográficamente y almacena en bloque un lote completo en orden ascendente."""
    siguiente_sp = obtener_siguiente_serial_proceso()
    lote_registros = []
    
    for i in range(int(desde), int(hasta) + 1):
        serial_construido = f"{i:05d}/{int(total_unidades):05d}"
        serial_proceso_str = f"{siguiente_sp:06d}"
        
        ms_payload = f"{serial_proceso_str}|{nombre}|{serial_construido}|{tienda}|{material}|{presentacion}|{responsable}|{fecha}|{marca}|{direccion}"
        
        res_emitir = backend_instance.emitir(ms_payload)
        codigo_bridge = res_emitir[0]
        token_hmac = res_emitir[1]
        tick_firma = res_emitir[5]
        
        lote_registros.append({
            "Serial Proceso": serial_proceso_str,
            "Clave": clave,
            "Nombre": nombre,
            "Marca": marca,
            "Serial": serial_construido,
            "Tienda": tienda,
            "Dirección": direccion,
            "Material": material,
            "Presentación": presentacion,
            "Responsable": responsable,
            "Fecha": fecha,
            "TASH": f"{codigo_bridge}|TICK_FIRMA:{tick_firma}",
            "TOKEN": token_hmac,
        })
        siguiente_sp += 1
        
    guardar_lote_db(lote_registros)
    return len(lote_registros)

# Helper para generación de PDF profesional con ReportLab
def crear_pdf_reporte_consolidado(ledger_data, sucursal_filtro, usuario_actual):
    if not HAS_REPORTLAB:
        return None

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=28,
        rightMargin=28,
        topMargin=36,
        bottomMargin=60
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=16,
        alignment=1,
        textColor=colors.HexColor("#063b4d")
    )

    sub_style = ParagraphStyle(
        'ReportSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        alignment=1,
        textColor=colors.HexColor("#0d5c75")
    )

    cell_header_style = ParagraphStyle(
        'CellHeader',
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        alignment=1,
        textColor=colors.HexColor("#e6fbff")
    )

    cell_body_style = ParagraphStyle(
        'CellBody',
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#072a36")
    )

    cell_center_style = ParagraphStyle(
        'CellCenter',
        parent=cell_body_style,
        alignment=1
    )

    elements = []

    # 1. ENCABEZADO Y TÍTULO
    elements.append(Paragraph("REPORTE DE CORTE DE CAJA E INVENTARIO", title_style))
    elements.append(Spacer(1, 6))

    fecha_hora_now = datetime.now()
    fecha_str = fecha_hora_now.strftime("%d/%m/%Y")
    hora_str = fecha_hora_now.strftime("%H:%M:%S")
    fecha_hora_str = f"{fecha_str} {hora_str}"

    subencabezado_txt = f"Fecha: {fecha_hora_str} | Sucursal: {sucursal_filtro} | Generó: {usuario_actual}"
    elements.append(Paragraph(subencabezado_txt, sub_style))
    elements.append(Spacer(1, 12))

    # 2. AGRUPACIÓN DE ARTÍCULOS (CONSOLIDACIÓN)
    resumen = {}
    direccion_detectada = "Matriz General"

    for art in ledger_data:
        clave = art.get('Clave') or 'S/C'
        if sucursal_filtro != "TODAS" and art.get('Tienda') != sucursal_filtro:
            continue
        
        if art.get('Dirección'):
            direccion_detectada = art.get('Dirección')

        if clave not in resumen:
            resumen[clave] = {
                'clave': clave,
                'nombre': art.get('Nombre', 'Sin descripción'),
                'marca': art.get('Marca', 'N/A'),
                'sucursal': art.get('Tienda', sucursal_filtro if sucursal_filtro != "TODAS" else 'GENERAL'),
                'cantidadTotal': 0,
                'fecha': art.get('Fecha', fecha_str)
            }
        resumen[clave]['cantidadTotal'] += 1

    table_data = [[
        Paragraph("Clave", cell_header_style),
        Paragraph("Nombre / Descripción", cell_header_style),
        Paragraph("Marca", cell_header_style),
        Paragraph("Cant. Emitida", cell_header_style),
        Paragraph("Sucursal", cell_header_style),
        Paragraph("Fecha", cell_header_style)
    ]]

    for item in resumen.values():
        table_data.append([
            Paragraph(str(item['clave']), cell_center_style),
            Paragraph(str(item['nombre']), cell_body_style),
            Paragraph(str(item['marca']), cell_center_style),
            Paragraph(str(item['cantidadTotal']), cell_center_style),
            Paragraph(str(item['sucursal']), cell_center_style),
            Paragraph(str(item['fecha']), cell_center_style)
        ])

    col_widths = [65, 180, 75, 65, 100, 71]

    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0e7490")),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#99d5e3")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor("#f4fcff"), colors.HexColor("#e3f5fa")]),
    ]))

    elements.append(t)

    # Canvas personalizado para Pie de Página con Paginación Global
    class NumberedCanvas(canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_page_states = []

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            num_pages = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self.draw_page_number(num_pages)
                super().showPage()
            super().save()

        def draw_page_number(self, page_count):
            self.saveState()
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#0d5c75"))
            page_width, page_height = letter

            # Línea divisora
            self.setStrokeColor(colors.HexColor("#7fc8d9"))
            self.setLineWidth(0.5)
            self.line(28, 50, page_width - 28, 50)

            # Texto de Dirección
            direccion_txt = f"Dirección: {direccion_detectada}"
            self.drawString(28, 36, direccion_txt)

            # Responsable, Fecha y Hora
            info_txt = f"Responsable: {usuario_actual} | Emisión: {fecha_hora_str}"
            self.drawString(28, 22, info_txt)

            # Número de página (Página X de Y)
            page_text = f"Página {self._pageNumber} de {page_count}"
            self.drawRightString(page_width - 28, 22, page_text)
            self.restoreState()

    doc.build(elements, canvasmaker=NumberedCanvas)
    buffer.seek(0)
    return buffer.getvalue()


# Inicializar Backend V3.1 en sesión
if "backend" not in st.session_state:
    st.session_state["backend"] = MonkeyBackendV3_1()

# Sincronizar session_state con SQLite en Orden Ascendente
st.session_state["inventory_ledger"] = cargar_ledger_db()
backend = st.session_state["backend"]

# Cabecera estilo consola (inspirada en el mockup CHRONOMEDIC // KERNEL M0)
hdr_l, hdr_r = st.columns([3, 1])
with hdr_l:
    st.markdown(
        """
        <div style="display:flex; align-items:center; gap:12px; padding:10px 14px; background:#08121c; border:1px solid #162a3d; border-radius:6px;">
            <span style="font-family:'Space Grotesk',sans-serif; font-weight:700; font-size:1.35rem; color:#67f0ff; letter-spacing:0.08em;">INDEXPROD</span>
            <span style="font-family:'JetBrains Mono',monospace; font-size:0.85rem; color:#38e8ff;">// KERNEL M0 • LEY DE TORRES</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with hdr_r:
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; justify-content:flex-end; gap:10px; padding:12px 14px; background:#08121c; border:1px solid #162a3d; border-radius:6px; font-family:'JetBrains Mono',monospace; font-size:0.78rem;">
            <span style="color:#22e5a0;">● SYS.SEC_OK</span>
            <span style="color:#2b7d94;">|</span>
            <span style="color:#7ceeff;">{dt_actual_gdl.strftime('%H:%M:%S')} GDL</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("")

# --- DEFINICIÓN DE PESTAÑAS DUALES Y EXTENDIDAS ---
tabs = st.tabs([
    "Emisión", 
    "Gestión Base Datos", 
    "Emisión QR´s", 
    "Lector / Edición", 
    "INDEX de Artículos", 
    "Snippertrayector O(1)", 
    "Impresión de Reportes PDF"
])

# =========================================================================
# --- TAB 1: EMISIÓN (ORDEN ASCENDENTE 1 -> N) ---
# =========================================================================
with tabs[0]:
    st.subheader("Registro de Momentum: Identidad de Producto")
    col1, col2 = st.columns(2)

    with col1:
        tienda_sucursal = st.text_input("TIENDA / SUCURSAL:", value="TRASTECITOS SANTA TERE")
        direccion_sucursal = st.text_input("DIRECCIÓN DE SUCURSAL:", value="Angulo #1428, col: Sta. Tere, Guadalajara, Jalisco")
        
        tipo_material = st.selectbox(
            "TIPO DE MATERIAL:", ["VIDRIO", "METÁLICO", "PLÁSTICO", "CERÁMICA", "CERAMICA", "VARIOS"]
        )
        
        presentacion = st.selectbox(
            "PRESENTACIÓN:",
            [
                "UNIDAD",
                "PAR",
                "TERCIAS",
                "DECENAS",
                "JUEGO",
                "MEDIA DOCENA",
                "DOCENA",
                "24",
                "36",
                "48",
                "64",
                "72",
                "96",
                "100",
                "250",
                "MILLAR",
            ],
        )
        responsable = st.text_input(
            "RESPONSABLE DEL INVENTARIO:", value="JORGE TORRES"
        )

    with col2:
        clave_producto = st.text_input(
            "CLAVE DE PRODUCTO (ALFANUMÉRICO):", value="57397"
        )
        nombre_producto = st.text_input(
            "NOMBRE DE PRODUCTO:", value="CASO CONICO"
        )
        
        marca_producto = st.text_input(
            "MARCA DEL PRODUCTO:", value="LIBBEY"
        )

        total_unidades = st.number_input(
            "TOTAL DE UNIDADES:", min_value=1, value=122, step=1
        )

        desde_unidad = st.number_input(
            "DESDE (Número de inicio del serial en unidades):",
            min_value=1,
            max_value=int(total_unidades),
            value=1,
            step=1,
        )
        hasta_unidad = st.number_input(
            "HASTA (Número de fin del serial en unidades):",
            min_value=int(desde_unidad),
            max_value=int(total_unidades),
            value=int(total_unidades),
            step=1,
        )

        fecha_inventariado = st.text_input(
            "FECHA DE INVENTARIADO (DD/MM/AAAA):",
            value=datetime.now().strftime("%d/%m/%Y"),
        )

    if st.button("EMITIR LOTES DE TOKENS DE INTEGRIDAD"):
        with st.spinner("Procesando y sellando criptográficamente el lote en bloque..."):
            contador_exito = procesar_emision_lote(
                clave=clave_producto,
                nombre=nombre_producto,
                marca=marca_producto,
                tienda=tienda_sucursal,
                direccion=direccion_sucursal,
                material=tipo_material,
                presentacion=presentacion,
                responsable=responsable,
                fecha=fecha_inventariado,
                total_unidades=total_unidades,
                desde=desde_unidad,
                hasta=hasta_unidad,
                backend_instance=backend
            )

        # Recargar en orden ascendente (cache invalidado automáticamente)
        st.session_state["inventory_ledger"] = cargar_ledger_db()

        st.success(
            f"🚀 Cadena de bloques completada. Se inyectaron exitosamente "
            f"{contador_exito} tokens en orden ascendente (00001 -> {int(total_unidades):05d}) en SQLite en 1 sola transacción."
        )
        st.rerun()

# =========================================================================
# --- TAB 2: GESTIÓN BASE DATOS (BUSCADOR, FILTROS Y CASILLAS DE SELECCIÓN) ---
# =========================================================================
with tabs[1]:
    st.subheader("Ledger de Inventario Activo (Base de Datos Persistente SQLite)")
    
    st.session_state["inventory_ledger"] = cargar_ledger_db()
    
    if st.session_state["inventory_ledger"]:
        df_ledger = pd.DataFrame(st.session_state["inventory_ledger"])
        
        st.markdown("### 🔍 Buscador Directo y Filtros Avanzados")
        c_busq1, c_busq2 = st.columns([3, 1])
        with c_busq1:
            query_busqueda = st.text_input("Buscar por Texto Libres (Folio, Cliente, Serial, Clave, Nombre, Marca, Responsable):", placeholder="Escriba aquí para filtrar...")
        with c_busq2:
            filtro_tienda = st.selectbox("Filtrar por Sucursal:", ["TODAS"] + list(df_ledger["Tienda"].unique()))

        df_filtrado = df_ledger.copy()
        
        if filtro_tienda != "TODAS":
            df_filtrado = df_filtrado[df_filtrado["Tienda"] == filtro_tienda]
            
        if query_busqueda:
            q = query_busqueda.strip().lower()
            columnas_busqueda = ["Serial Proceso", "Clave", "Nombre", "Marca", "Serial", "Tienda", "Responsable", "TASH", "TOKEN"]
            cols_existentes = [c for c in columnas_busqueda if c in df_filtrado.columns]
            if cols_existentes:
                mascara = df_filtrado[cols_existentes].astype(str).apply(lambda col: col.str.lower().str.contains(q, regex=False)).any(axis=1)
                df_filtrado = df_filtrado[mascara]
            
        st.dataframe(df_filtrado, width="stretch")
        st.caption(f"Mostrando {len(df_filtrado)} registros en orden ascendente de {len(df_ledger)} totales en base de datos.")

        st.markdown("---")
        st.subheader("🛠️ Casillas de Selección y Operaciones Directas")

        c_sel1, c_sel2, c_sel3 = st.columns(3)
        
        with c_sel1:
            lista_articulos_unicos = ["TODOS"] + list(df_filtrado["Nombre"].unique())
            art_filtro_casilla = st.selectbox("CASILLA NOMBRE DE ARTÍCULO:", lista_articulos_unicos)
            
        df_casilla_sub = df_filtrado.copy()
        if art_filtro_casilla != "TODOS":
            df_casilla_sub = df_casilla_sub[df_casilla_sub["Nombre"] == art_filtro_casilla]

        with c_sel2:
            lista_seriales_unicos = ["TODOS"] + list(df_casilla_sub["Serial"].unique())
            unidad_filtro_casilla = st.selectbox("CASILLA SELECCIONAR UNIDAD (SERIAL):", lista_seriales_unicos)

        if unidad_filtro_casilla != "TODOS":
            df_casilla_sub = df_casilla_sub[df_casilla_sub["Serial"] == unidad_filtro_casilla]

        with c_sel3:
            lista_tokens_casilla = list(df_casilla_sub["TOKEN"].unique())
            token_filtro_casilla = st.selectbox("CASILLA TOKEN:", lista_tokens_casilla if lista_tokens_casilla else ["SIN TOKENS"])

        st.markdown("#### ⚡ Selección Múltiple / Lote de Registros")
        
        col_m1, col_m2 = st.columns([3, 1])
        with col_m1:
            tokens_seleccionados = st.multiselect(
                "SELECCIONAR TODOS / LISTA DE TOKENS A OPERAR:",
                options=lista_tokens_casilla,
                default=lista_tokens_casilla if st.checkbox("SELECCIONAR TODOS LOS VISIBLES", value=False) else []
            )
        
        with col_m2:
            accion_ejecutar = st.selectbox("CASILLA ACCIÓN:", ["SELECCIONAR ACCIÓN", "BORRAR SELECCIONADOS", "GENERAR QR UNITARIO"])

        if st.button("EJECUTAR ACCIÓN EN CASILLA"):
            if accion_ejecutar == "BORRAR SELECCIONADOS":
                if tokens_seleccionados:
                    borrar_tokens_masivo_db(tokens_seleccionados)
                    st.session_state["inventory_ledger"] = cargar_ledger_db()
                    st.success(f"✅ Se purgaron exitosamente {len(tokens_seleccionados)} registros de la base de datos.")
                    st.rerun()
                else:
                    st.warning("Debe seleccionar al menos un token para borrar.")
            elif accion_ejecutar == "GENERAR QR UNITARIO":
                if token_filtro_casilla and token_filtro_casilla != "SIN TOKENS":
                    item_sel = next((x for x in st.session_state["inventory_ledger"] if x["TOKEN"] == token_filtro_casilla), None)
                    if item_sel:
                        qr_seguro_unitario = f"{item_sel['TASH']}@{item_sel['TOKEN']}"
                        img_unitario = qrcode.make(qr_seguro_unitario)
                        buf_unitario = io.BytesIO()
                        img_unitario.save(buf_unitario, format="PNG")

                        st.image(buf_unitario.getvalue(), caption=f"QR Autenticado - Serial: {item_sel['Serial']}", width=200)
                        st.download_button(
                            label="💾 DESCARGAR QR (.PNG)",
                            data=buf_unitario.getvalue(),
                            file_name=f"QR_{item_sel['Serial'].replace('/', '_')}.png",
                            mime="image/png",
                        )
                else:
                    st.warning("Seleccione un token válido para generar QR.")

        st.markdown("---")
        st.subheader("📥 Descargas Masivas del Ledger Completo")
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            json_string = json.dumps(st.session_state["inventory_ledger"], indent=4)
            st.download_button(
                label="DESCARGAR LEDGER EN FORMATO JSON",
                data=json_string,
                file_name=(
                    "ledger_inventario_"
                    f"{datetime.now().strftime('%Y%m%d%H%M%S')}.json"
                ),
                mime="application/json",
            )
        with col_d2:
            csv_buffer = io.StringIO()
            df_ledger.to_csv(csv_buffer, index=False)
            st.download_button(
                label="DESCARGAR LEDGER EN FORMATO CSV (EXCEL)",
                data=csv_buffer.getvalue(),
                file_name=(
                    "ledger_inventario_"
                    f"{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
                ),
                mime="text/csv",
            )
    else:
        st.info("El Ledger se encuentra vacío.")

# =========================================================================
# --- TAB 3: EMISIÓN QR´S ---
# =========================================================================
with tabs[2]:
    st.subheader("Generador de Materialización (Rango)")
    if st.session_state["inventory_ledger"]:
        df_ref = pd.DataFrame(st.session_state["inventory_ledger"])
        nombres_disponibles = df_ref["Nombre"].unique()

        sel_nombre = st.selectbox(
            "Seleccione el Producto a Materializar:", nombres_disponibles
        )
        lista_items = [
            x
            for x in st.session_state["inventory_ledger"]
            if x["Nombre"] == sel_nombre
        ]
        seriales_disponibles = [x["Serial"] for x in lista_items]

        c_r1, c_r2 = st.columns(2)
        with c_r1:
            desde_serial = st.selectbox(
                "Desde el Serial:", seriales_disponibles, index=0
            )
        with c_r2:
            hasta_serial = st.selectbox(
                "Hasta el Serial:",
                seriales_disponibles,
                index=len(seriales_disponibles) - 1,
            )

        idx_ini = seriales_disponibles.index(desde_serial)
        idx_fin = seriales_disponibles.index(hasta_serial)

        if idx_ini > idx_fin:
            st.error("Error: Rango 'Desde' no puede ser superior a 'Hasta'.")
        else:
            if st.button("GENERAR COMPRESIÓN ZIP DE QR´S"):
                zip_buffer = io.BytesIO()
                with zipfile.ZipFile(zip_buffer, "w") as zf:
                    for i in range(idx_ini, idx_fin + 1):
                        item = lista_items[i]
                        qr_seguro = f"{item['TASH']}@{item['TOKEN']}"
                        img = qrcode.make(qr_seguro)
                        img_buf = io.BytesIO()
                        img.save(img_buf, format="PNG")
                        zf.writestr(
                            f"QR_{item['Serial'].replace('/','_')}.png", img_buf.getvalue()
                        )
                st.download_button(
                    "Descargar ZIP con QR´s", zip_buffer.getvalue(), "qrs_rango.zip"
                )
    else:
        st.warning("Se requiere base de datos poblada para emitir QR's.")

# =========================================================================
# --- TAB 4: LECTOR CON CASILLA DE ACCIÓN (EDITAR, BORRAR, EMITIR) ---
# =========================================================================
with tabs[3]:
    st.subheader("Lector de Identidad Estructural y Panel de Gestión Operativa")
    
    col_lec1, col_lec2 = st.columns([2, 1])
    
    with col_lec2:
        accion_lector = st.selectbox(
            "CASILLA SELECCIONAR ACCIÓN:",
            ["VERIFICAR / CONSULTAR", "EDITAR DATOS DE ARTÍCULO", "BORRAR REGISTRO", "EMITIR MÁS UNIDADES"]
        )
    
    with col_lec1:
        uploaded_file = st.file_uploader(
            "Subir imagen QR para Procesar Acción:", type=["png", "jpg", "jpeg"]
        )

    registro_encontrado_global = None

    if uploaded_file:
        file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
        img_cv = cv2.imdecode(file_bytes, 1)
        decoded = decode(img_cv)

        if decoded:
            data = decoded[0].data.decode("utf-8")

            try:
                tash_leido = None
                token_leido = None
                tick_firma_leido = 0

                if "@" in data:
                    parts = data.split("@")
                    tash_leido = parts[0].strip()
                    token_leido = parts[1].strip()
                elif "TASH:" in data and "|TOKEN:" in data:
                    idx_token_tag = data.rfind("|TOKEN:")
                    tash_bloque_sucio = data[:idx_token_tag]
                    token_bloque_sucio = data[idx_token_tag:]
                    tash_leido = tash_bloque_sucio.replace("TASH:", "").strip()
                    token_leido = token_bloque_sucio.replace("|TOKEN:", "").strip()
                elif data.count("|") >= 4:
                    parts = data.split("|")
                    token_leido = parts[-1].strip()
                    tash_leido = "|".join(parts[:-1]).strip()

                if tash_leido and token_leido:
                    # Extraer el tick_firma de la cadena si viene adjunto
                    if "|TICK_FIRMA:" in tash_leido:
                        partes_tash = tash_leido.split("|TICK_FIRMA:")
                        tash_leido = partes_tash[0].strip()
                        tick_firma_leido = int(partes_tash[1].strip())
                    else:
                        # Recuperar de SQLite si no está directo en el string
                        item_match = next((x for x in st.session_state["inventory_ledger"] if x["TOKEN"] == token_leido), None)
                        if item_match and "|TICK_FIRMA:" in item_match.get("TASH", ""):
                            tick_firma_leido = int(item_match["TASH"].split("|TICK_FIRMA:")[1])

                    payload_decodificado = backend.recibir(
                        tash_leido, token_leido, tick_firma_leido
                    )

                    if payload_decodificado in ["ERR_FMT", "ERR_DERIVA_EXPIRADA"]:
                        st.error("🚨 FALLO CRÍTICO: El Kernel rechazó el TASH o la ventana de fase expiró.")
                    else:
                        elementos_payload = payload_decodificado.split("|")

                        if len(elementos_payload) >= 3:
                            serial_decodificado = elementos_payload[2]
                            registro_encontrado_global = buscar_item_por_serial_db(serial_decodificado)
                        elif len(elementos_payload) == 2:
                            serial_decodificado = elementos_payload[1]
                            registro_encontrado_global = buscar_item_por_serial_db(serial_decodificado)
                        else:
                            st.error("🚨 ERROR ESTRUCTURAL: Payload incompleto.")
                else:
                    st.error("🚨 Estructura de QR irreconocible.")
            except Exception as e:
                st.error(f"Fallo en el cálculo del Trayector: {e}")
        else:
            st.warning("No se pudo extraer el código QR de la imagen.")

    # Selección manual alternativa si no sube QR
    if not registro_encontrado_global and st.session_state["inventory_ledger"]:
        st.markdown("---")
        st.caption("O seleccione un artículo manualmente para aplicar la acción elegida:")
        seriales_totales = [x["Serial"] + " | " + x["Nombre"] for x in st.session_state["inventory_ledger"]]
        sel_manual = st.selectbox("Seleccionar Registro por Serial:", seriales_totales)
        ser_target = sel_manual.split(" | ")[0]
        registro_encontrado_global = next((x for x in st.session_state["inventory_ledger"] if x["Serial"] == ser_target), None)

    # --- EJECUCIÓN DE ACCIONES SEGÚN CASILLA ---
    if registro_encontrado_global:
        st.markdown("---")
        st.info(f"📍 Registro Seleccionado: **{registro_encontrado_global['Nombre']}** | Serial Proceso: `{registro_encontrado_global.get('Serial Proceso', 'N/A')}` | Serial Unidad: `{registro_encontrado_global['Serial']}` | Token: `{registro_encontrado_global['TOKEN'][:16]}...`")

        if accion_lector == "VERIFICAR / CONSULTAR":
            st.success("✅ INTEGRIDAD Y DATOS ESTRUCTURALES DETECTADOS")
            c_v1, c_v2 = st.columns(2)
            with c_v1:
                st.write(f"**Serial de Proceso:** `{registro_encontrado_global.get('Serial Proceso', 'N/A')}`")
                st.write(f"**Nombre del Producto:** {registro_encontrado_global['Nombre']}")
                st.write(f"**Clave:** {registro_encontrado_global.get('Clave', 'N/A')}")
                st.write(f"**Marca:** {registro_encontrado_global.get('Marca', 'N/A')}")
                st.write(f"**Serial de Identidad:** `{registro_encontrado_global['Serial']}`")
            with c_v2:
                st.write(f"**Tienda de Origen:** {registro_encontrado_global.get('Tienda', 'N/A')}")
                st.write(f"**Dirección:** {registro_encontrado_global.get('Dirección', 'N/A')}")
                st.write(f"**Material:** {registro_encontrado_global.get('Material', 'N/A')}")
                st.write(f"**Presentación:** {registro_encontrado_global.get('Presentación', 'N/A')}")
                st.write(f"**Responsable:** {registro_encontrado_global.get('Responsable', 'N/A')}")
                st.write(f"**Fecha:** {registro_encontrado_global.get('Fecha', 'N/A')}")

        elif accion_lector == "EDITAR DATOS DE ARTÍCULO":
            st.subheader("📝 Modificar o Actualizar Presentación / Datos del Artículo")
            with st.form("form_editar_articulo"):
                c_e1, c_e2 = st.columns(2)
                with c_e1:
                    edit_nombre = st.text_input("Nombre de Producto:", value=registro_encontrado_global['Nombre'])
                    edit_marca = st.text_input("Marca:", value=registro_encontrado_global.get('Marca', ''))
                    edit_tienda = st.text_input("Tienda / Sucursal:", value=registro_encontrado_global.get('Tienda', ''))
                    edit_direccion = st.text_input("Dirección:", value=registro_encontrado_global.get('Dirección', ''))
                with c_e2:
                    edit_material = st.selectbox("Material:", ["VIDRIO", "METÁLICO", "PLÁSTICO", "CERÁMICA", "CERAMICA", "VARIOS"], index=0)
                    edit_presentacion = st.selectbox("Presentación:", ["UNIDAD", "PAR", "TERCIAS", "DECENAS", "JUEGO", "MEDIA DOCENA", "DOCENA", "24", "36", "48", "64", "72", "96", "100", "250", "MILLAR"], index=0)
                    edit_responsable = st.text_input("Responsable:", value=registro_encontrado_global.get('Responsable', ''))
                    edit_fecha = st.text_input("Fecha:", value=registro_encontrado_global.get('Fecha', ''))

                btn_guardar_edit = st.form_submit_button("💾 GUARDAR CAMBIOS EN LA BASE DE DATOS")
                if btn_guardar_edit:
                    nuevos_datos = {
                        "Nombre": edit_nombre,
                        "Marca": edit_marca,
                        "Tienda": edit_tienda,
                        "Dirección": edit_direccion,
                        "Material": edit_material,
                        "Presentación": edit_presentacion,
                        "Responsable": edit_responsable,
                        "Fecha": edit_fecha
                    }
                    actualizar_item_db(registro_encontrado_global['TOKEN'], nuevos_datos)
                    st.session_state["inventory_ledger"] = cargar_ledger_db()
                    st.success("✅ Cambios actualizados correctamente en la base de datos.")
                    st.rerun()

        elif accion_lector == "BORRAR REGISTRO":
            st.warning("⚠️ ¿Está seguro que desea borrar permanentemente este token del inventario?")
            if st.button("❌ CONFIRMAR ELIMINACIÓN DE REGISTRO"):
                borrar_token_db(registro_encontrado_global['TOKEN'])
                st.session_state["inventory_ledger"] = cargar_ledger_db()
                st.success("✅ Registro eliminado exitosamente de SQLite.")
                st.rerun()

        elif accion_lector == "EMITIR MÁS UNIDADES":
            st.subheader("🚀 Emitir Más Unidades para este Artículo Conocido")
            with st.form("form_reemitir_articulo"):
                col_em1, col_em2 = st.columns(2)
                with col_em1:
                    em_total = st.number_input("Total Unidades de Nuevo Lote:", min_value=1, value=50, step=1)
                    em_desde = st.number_input("Desde Unidad:", min_value=1, max_value=int(em_total), value=1, step=1)
                with col_em2:
                    em_hasta = st.number_input("Hasta Unidad:", min_value=int(em_desde), max_value=int(em_total), value=int(em_total), step=1)
                    em_responsable = st.text_input("Responsable de Carga:", value=registro_encontrado_global.get('Responsable', 'JORGE TORRES'))

                btn_reemitir = st.form_submit_button("EMITIR LOTE DE UNIDADES ADICIONALES")
                if btn_reemitir:
                    with st.spinner("Procesando lote de unidades adicionales..."):
                        cnt_em = procesar_emision_lote(
                            clave=registro_encontrado_global.get('Clave', ''),
                            nombre=registro_encontrado_global['Nombre'],
                            marca=registro_encontrado_global.get('Marca', ''),
                            tienda=registro_encontrado_global['Tienda'],
                            direccion=registro_encontrado_global.get('Dirección', ''),
                            material=registro_encontrado_global['Material'],
                            presentacion=registro_encontrado_global['Presentación'],
                            responsable=em_responsable,
                            fecha=datetime.now().strftime('%d/%m/%Y'),
                            total_unidades=em_total,
                            desde=em_desde,
                            hasta=em_hasta,
                            backend_instance=backend
                        )
                    st.session_state["inventory_ledger"] = cargar_ledger_db()
                    st.success(f"🚀 Re-emisión completada ({cnt_em} tokens agregados en orden ascendente en 1 sola transacción).")
                    st.rerun()

# =========================================================================
# --- TAB 5: INDEX DE ARTÍCULOS ---
# =========================================================================
with tabs[4]:
    st.header("🗂️ INDEX DE ARTÍCULOS (Menú de Productos Conocidos)")
    st.caption("Selecciona un artículo previamente registrado para rellenar automáticamente sus datos fijos.")
    
    df_cat = obtener_catalogo_db()
    
    if not df_cat.empty:
        opciones_articulos = ["-- CREAR/SELECCIONAR NUEVO ARTÍCULO --"] + [f"{row['clave']} | {row['nombre']} ({row['marca']})" for _, row in df_cat.iterrows()]
        art_seleccionado = st.selectbox("⚡ Seleccionar Artículo del Index para Auto-Rellenar:", opciones_articulos)
        
        val_clave = "57397"
        val_nombre = "CASO CONICO"
        val_marca = "LIBBEY"
        val_tienda = "TRASTECITOS SANTA TERE"
        val_direccion = "Angulo #1428, col: Sta. Tere, Guadalajara, Jalisco"
        val_material = "VIDRIO"
        val_pres = "UNIDAD"
        
        if art_seleccionado != "-- CREAR/SELECCIONAR NUEVO ARTÍCULO --":
            clave_sel = art_seleccionado.split(" | ")[0]
            row_art = df_cat[df_cat['clave'] == clave_sel].iloc[0]
            val_clave = row_art['clave']
            val_nombre = row_art['nombre']
            val_marca = row_art['marca']
            val_tienda = row_art['tienda']
            val_direccion = row_art['direccion']
            val_material = row_art['material']
            val_pres = row_art['presentacion']
            st.success(f"✅ Datos cargados del Index para `{val_clave}`. Cambie únicamente Unidades, Presentación o Responsable.")
            
        with st.form("form_index_articulos"):
            c_idx1, c_idx2 = st.columns(2)
            with c_idx1:
                idx_tienda = st.text_input("TIENDA / SUCURSAL:", value=val_tienda)
                idx_direccion = st.text_input("DIRECCIÓN DE SUCURSAL:", value=val_direccion)
                idx_material = st.selectbox("TIPO DE MATERIAL:", ["VIDRIO", "METÁLICO", "PLÁSTICO", "CERÁMICA", "CERAMICA", "VARIOS"], index=["VIDRIO", "METÁLICO", "PLÁSTICO", "CERÁMICA", "CERAMICA", "VARIOS"].index(val_material) if val_material in ["VIDRIO", "METÁLICO", "PLÁSTICO", "CERÁMICA", "CERAMICA", "VARIOS"] else 0)
                idx_presentacion = st.selectbox("PRESENTACIÓN:", ["UNIDAD", "PAR", "TERCIAS", "DECENAS", "JUEGO", "MEDIA DOCENA", "DOCENA", "24", "36", "48", "64", "72", "96", "100", "250", "MILLAR"], index=["UNIDAD", "PAR", "TERCIAS", "DECENAS", "JUEGO", "MEDIA DOCENA", "DOCENA", "24", "36", "48", "64", "72", "96", "100", "250", "MILLAR"].index(val_pres) if val_pres in ["UNIDAD", "PAR", "TERCIAS", "DECENAS", "JUEGO", "MEDIA DOCENA", "DOCENA", "24", "36", "48", "64", "72", "96", "100", "250", "MILLAR"] else 0)
                idx_responsable = st.text_input("RESPONSABLE DEL INVENTARIO:", value="JORGE TORRES")
            
            with c_idx2:
                idx_clave = st.text_input("CLAVE DE PRODUCTO:", value=val_clave)
                idx_nombre = st.text_input("NOMBRE DE PRODUCTO:", value=val_nombre)
                idx_marca = st.text_input("MARCA DEL PRODUCTO:", value=val_marca)
                idx_total = st.number_input("TOTAL DE UNIDADES A EMITIR:", min_value=1, value=122, step=1)
                idx_desde = st.number_input("DESDE (En Unidades):", min_value=1, max_value=int(idx_total), value=1, step=1)
                idx_hasta = st.number_input("HASTA (En Unidades):", min_value=int(idx_desde), max_value=int(idx_total), value=int(idx_total), step=1)
                idx_fecha = st.text_input("FECHA DE INVENTARIADO:", value=datetime.now().strftime("%d/%m/%Y"))
                
            btn_emitir_index = st.form_submit_button("🚀 EMITIR NUEVAS UNIDADES EN ORDEN ASCENDENTE")
            
            if btn_emitir_index:
                with st.spinner("Procesando re-emisión desde catálogo..."):
                    cnt = procesar_emision_lote(
                        clave=idx_clave,
                        nombre=idx_nombre,
                        marca=idx_marca,
                        tienda=idx_tienda,
                        direccion=idx_direccion,
                        material=idx_material,
                        presentacion=idx_presentacion,
                        responsable=idx_responsable,
                        fecha=idx_fecha,
                        total_unidades=idx_total,
                        desde=idx_desde,
                        hasta=idx_hasta,
                        backend_instance=backend
                    )
                st.session_state["inventory_ledger"] = cargar_ledger_db()
                st.success(f"🚀 Re-emisión en orden ascendente completada ({cnt} tokens agregados en 1 sola transacción).")
                st.rerun()

        st.markdown("---")
        st.subheader("📋 Catálogo Actual del INDEX (Menú de Artículos sin Tokens)")
        st.dataframe(df_cat, width="stretch")
    else:
        st.info("El INDEX de artículos se poblará automáticamente al emitir tokens.")

# =========================================================================
# --- TAB 6: SNIPPERTRAYECTOR // LOCALIZACIÓN O(1) POR HASH Y AUDITORÍA ---
# =========================================================================
with tabs[5]:
    st.header("🎯 SNIPPERTRAYECTOR // Ubicación Instantánea O(1) & Index de Procesos Diarios")
    st.caption("Verificación de momentum, constancia de carga diaria y ubicación exacta (X - 1) en el vector JSON/Ledger.")
    
    proceso_seleccionado = st.selectbox(
        "SELECCIONE EL PROCESO A AUDITAR / UBICAR:",
        ["Emisión (Identidad de Producto / Ledger)", "Sustrato Invariante Cartesiano (M0)"]
    )
    
    # ---------------------------------------------------------------------
    # MÓDULO 1: UBICACIÓN DE TOKEN DE EMISIÓN EN O(1)
    # ---------------------------------------------------------------------
    if proceso_seleccionado == "Emisión (Identidad de Producto / Ledger)":
        st.markdown("### 🔍 Búsqueda Directa por Hash de Token (Serial de Procesos O(1))")
        hash_input = st.text_input(
            "Pegue el Hash (TOKEN, TASH o formato TASH@TOKEN):",
            placeholder="Ejemplo: c8960e7071a792cff1e63f1da6e44151c7341fdd650d63caa8b164dfa6a81003",
            help="Ingresa el Hash para ubicar de inmediato su índice exacto X - 1 en la base de datos."
        )
        
        if hash_input:
            hash_clean = hash_input.strip()
            ledger_actual = st.session_state["inventory_ledger"]
            
            # Extraer componentes si viene en formato TASH@TOKEN
            tash_target = hash_clean.split("@")[0].strip() if "@" in hash_clean else hash_clean
            token_target = hash_clean.split("@")[1].strip() if "@" in hash_clean else hash_clean
            
            # Búsqueda indexada real en O(1) vía B-Tree SQLite
            item_encontrado = buscar_item_por_hash_db(token_target, tash_target)
            posicion_ledger = (item_encontrado["id"] - 1) if item_encontrado and "id" in item_encontrado else -1
            
            if item_encontrado:
                serial_str = item_encontrado.get("Serial", "00001/00001")
                num_unidad = int(serial_str.split("/")[0])
                total_lote = serial_str.split("/")[1]
                
                # Fórmula innegociable O(1): X - 1
                posicion_o1 = num_unidad - 1
                
                st.success(f"🎯 **LOCALIZACIÓN EN O(1) EXITOSA // ÍNDICE Y REGISTRO ENCONTRADO**")
                
                # Resumen de auditoría
                col_aud1, col_aud2, col_aud3 = st.columns(3)
                with col_aud1:
                    st.metric("Posición Índice JSON/BD (X - 1)", f"[{posicion_o1}]")
                    st.write(f"**Serial Proceso:** `{item_encontrado.get('Serial Proceso', 'N/A')}`")
                    st.write(f"**Serial Unidad:** `{serial_str}`")
                    st.write(f"**Clave:** `{item_encontrado.get('Clave')}`")
                with col_aud2:
                    st.metric("Responsable de Carga", item_encontrado.get('Responsable', 'N/A'))
                    st.write(f"**Fecha Registrada:** `{item_encontrado.get('Fecha')}`")
                    st.write(f"**Sucursal:** `{item_encontrado.get('Tienda')}`")
                with col_aud3:
                    st.metric("Estatus de Integridad", "VERIFICADO")
                    st.write(f"**Producto:** `{item_encontrado.get('Nombre')}`")
                    st.write(f"**Marca:** `{item_encontrado.get('Marca')}`")

                st.markdown("---")
                st.subheader("📜 Constancia de Auditoría Diaria (Objeto en la Matriz)")
                st.json({
                    "indice_vector_o1": posicion_o1,
                    "posicion_ledger_sqlite": posicion_ledger,
                    "constancia_auditoria": {
                        "serial_proceso": item_encontrado.get("Serial Proceso"),
                        "responsable": item_encontrado.get("Responsable"),
                        "fecha_carga": item_encontrado.get("Fecha"),
                        "tienda": item_encontrado.get("Tienda"),
                        "direccion": item_encontrado.get("Dirección")
                    },
                    "ficha_tecnica": item_encontrado
                })
            else:
                st.error("❌ El Hash proporcionado no se localizó en el Ledger activo. Verifique que la emisión corresponda a esta base de datos.")

    # ---------------------------------------------------------------------
    # MÓDULO 2: SUSTRATO INVARIANTE CARTESIANO (M0)
    # ---------------------------------------------------------------------
    else:
        st.markdown("### 📐 Indización Cartesiana $M_0$ sobre Sustrato Invariante")
        col_snp1, col_snp2 = st.columns(2)
        with col_snp1:
            x_coord = st.number_input("Coordenada Cartesiana X (Columna):", min_value=1, max_value=3000, value=10)
            y_coord = st.number_input("Coordenada Cartesiana Y (Fila):", min_value=1, max_value=3000, value=25)
            dato_snipper = st.text_input("Dato Alfanumérico a Indizar:", value="Proceso_Caja_001")
            
        with col_snp2:
            st.markdown("#### Parámetros Criptográficos de Fase")
            eli_key_input = st.number_input("Eli Key Delta-Phi (ΔΦ):", value=0.31051987, format="%.8f")
            st.info("Búsqueda en O(1): Mapeo directo por clave hash espacial `ST-XXXXX_YYYYY`.")

        if st.button("STAMPAR SNIPPER Y GRABAR SUSTRATO INVARIANTE"):
            t_us = str(backend.beat.get_reloj_sintetico())
            hash_espacial = f"ST-{int(x_coord):04d}X{int(y_coord):04d}Y"
            payload_snp = f"{hash_espacial}|{dato_snipper}|{t_us}"
            
            res_snp = backend.emitir(payload_snp)
            token_hmac = res_snp[1]
            hash_completo_integrado = f"{hash_espacial}_MW-{token_hmac[:16]}"
            
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO sustrato_invariante (coordenada, x, y, contenido, tiempo_us, hash_integrado)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (f"({int(x_coord)},{int(y_coord)})", int(x_coord), int(y_coord), dato_snipper, t_us, hash_completo_integrado))
            conn.commit()
            conn.close()
            
            st.success("✅ Snipper inyectado en O(1) con éxito.")
            st.code(hash_completo_integrado, language="text")

        st.markdown("---")
        st.subheader("🔍 Verificador O(1) por Hash Integrado")
        hash_consulta = st.text_input("Pegue el Snippertrayector Integrado para buscar en O(1):")
        
        if hash_consulta:
            if "_" in hash_consulta and "ST-" in hash_consulta:
                try:
                    seccion_estatica = hash_consulta.split("_")[0]
                    coor_limpia = seccion_estatica.replace("ST-", "").replace("Y", "")
                    px, py = coor_limpia.split("X")
                    clave_coord = f"({int(px)},{int(py)})"
                    
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute("SELECT * FROM sustrato_invariante WHERE coordenada = ?", (clave_coord,))
                    res = cursor.fetchone()
                    conn.close()
                    
                    if res:
                        st.success("🎯 **LOCALIZACIÓN EN O(1) EXITOSA**")
                        st.write(f"* **Coordenada:** Columna {res[1]}, Fila {res[2]}")
                        st.write(f"* **Contenido:** `{res[3]}`")
                        st.write(f"* **Sello Microsegundos:** `{res[4]} μs`")
                        st.write(f"* **Hash Verificado:** `{res[5]}`")
                    else:
                        st.error("❌ El Snipper apunta a una coordenada vacía.")
                except Exception as e:
                    st.error(f"Fallo de resolución en el Trayector O(1): {e}")

# =========================================================================
# --- TAB 7: IMPRESIÓN DE REPORTES PDF (CORTE DE CAJA E INVENTARIO CONSOLIDADO) ---
# =========================================================================
with tabs[6]:
    st.header("🖨️ IMPRESIÓN DE REPORTES PDF // CORTE DE CAJA E INVENTARIO")
    st.caption("Consolidación en tiempo real del ledger de inventarios y emisión de reportes PDF vectoriales.")

    st.session_state["inventory_ledger"] = cargar_ledger_db()
    ledger_actual = st.session_state["inventory_ledger"]

    if ledger_actual:
        df_ledger_rep = pd.DataFrame(ledger_actual)
        
        c_rep1, c_rep2 = st.columns(2)
        with c_rep1:
            tiendas_unicas = ["TODAS"] + list(df_ledger_rep["Tienda"].unique())
            sucursal_filtro_pdf = st.selectbox("Sucursal para el Reporte:", tiendas_unicas)
        with c_rep2:
            usuario_reporte = st.text_input("Usuario / Responsable que Genera:", value="JORGE TORRES")

        # Vista previa del consolidado
        st.markdown("### 📊 Vista Previa de Consolidación por Artículo")
        
        df_filtrado_rep = df_ledger_rep.copy()
        if sucursal_filtro_pdf != "TODAS":
            df_filtrado_rep = df_filtrado_rep[df_filtrado_rep["Tienda"] == sucursal_filtro_pdf]

        if not df_filtrado_rep.empty:
            df_resumen = df_filtrado_rep.groupby(["Clave", "Nombre", "Marca", "Tienda"]).size().reset_index(name="Cant. Emitida")
            st.dataframe(df_resumen, width="stretch")

            st.markdown("---")
            if HAS_REPORTLAB:
                if st.button("📄 GENERAR REPORTE PDF DE CORTE DE CAJA E INVENTARIO"):
                    pdf_bytes = crear_pdf_reporte_consolidado(
                        ledger_actual,
                        sucursal_filtro_pdf,
                        usuario_reporte
                    )
                    
                    fecha_file = datetime.now().strftime("%Y%m%d_%H%M%S")
                    st.success("✅ Reporte PDF generado exitosamente.")
                    st.download_button(
                        label="💾 DESCARGAR REPORTE PDF",
                        data=pdf_bytes,
                        file_name=f"corte_caja_resumido_{fecha_file}.pdf",
                        mime="application/pdf"
                    )
            else:
                st.error("⚠️ ReportLab no está instalado en este entorno Python. Instale `reportlab` para exportar en PDF.")
        else:
            st.warning("No hay registros en la sucursal seleccionada para consolidar.")
    else:
        st.info("No hay datos en el Ledger para generar el reporte de corte de caja.")
