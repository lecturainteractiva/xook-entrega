# =============================================================================
# XOOK - Módulo 3: Exportación de Información a Excel (.xlsx) con SHA-256
# Extracto simplificado y comentado de:
#   - backend/app/engine/exportador_excel.py
#   - backend/app/routers/auth_usuarios.py (endpoint de descarga)
# =============================================================================

# --- BLOQUE 1: Importaciones necesarias ---
# openpyxl es la librería que nos permite crear archivos reales de Excel (.xlsx).
# io.BytesIO nos permite armar el archivo en memoria RAM y enviarlo directo al navegador.
from datetime import datetime, timezone
import io
from typing import Any, Tuple
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy.orm import Session

# Funciones propias de los módulos anteriores (ver 01_conexion_bd.py y 02_seguridad_sha256.py)
from app.core.database import get_db
from app.core.security import calcular_sha256_canonico

router = APIRouter(prefix="/api/v1/auth")


# --- BLOQUE 2: Limpieza preventiva de celdas (Seguridad en Excel) ---
# Si un texto escrito por un usuario empieza con "=", "+", "-" o "@", Excel podría
# intentar ejecutarlo como una fórmula. Esta función antepone un apóstrofe para que
# siempre se trate como texto normal y seguro.
def _sanitizar_celda_excel(valor: Any) -> Any:
    if isinstance(valor, str) and valor and valor[0] in ("=", "+", "-", "@"):
        return f"'{valor}"
    return valor


# --- BLOQUE 3: Función principal para generar el reporte Excel ---
def generar_reporte_excel_usuario(usuario, db: Session) -> Tuple[bytes, str, str]:
    # 3.1. Consultar la información del usuario en la base de datos PostgreSQL
    progresos = (
        db.query(Progreso)
        .filter(Progreso.usuario_id == usuario.id)
        .all()
    )

    # Preparamos una lista sencilla con los datos de lectura que irán en las filas
    filas_lectura = []
    for p in progresos:
        filas_lectura.append({
            "historia": p.historia.titulo if p.historia else "Sin título",
            "capitulos_completados": len(p.capitulos_completados or []),
            "calificacion": p.calificacion or 0,
        })

    # 3.2. Calcular la firma de integridad SHA-256 con los datos del reporte
    # Esto permite comprobar que el contenido del archivo corresponde exactamente
    # a los datos exportados por el servidor en ese momento.
    fecha_generacion = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    datos_resumen = {
        "usuario": usuario.handle,
        "generado_en": fecha_generacion,
        "total_historias": len(filas_lectura),
        "lecturas": filas_lectura,
    }
    sha256_reporte = calcular_sha256_canonico(datos_resumen)

    # --- BLOQUE 4: Creación del libro Excel y sus hojas ---
    # Creamos el documento Excel y definimos estilos básicos para los encabezados.
    wb = Workbook()
    estilo_encabezado = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    fondo_morado = PatternFill("solid", fgColor="7C3AED")

    # HOJA 1: Resumen general y código de verificación SHA-256
    ws_resumen = wb.active
    ws_resumen.title = "Resumen Lector"
    ws_resumen["A1"] = f"XOOK - Reporte de Actividad de @{usuario.handle}"
    ws_resumen["A3"] = "Fecha de exportación"
    ws_resumen["B3"] = fecha_generacion
    ws_resumen["A4"] = "Historias leídas"
    ws_resumen["B4"] = len(filas_lectura)
    ws_resumen["A5"] = "Código de integridad (SHA-256)"
    ws_resumen["B5"] = sha256_reporte  # Se incluye la huella dentro del mismo Excel

    # HOJA 2: Tabla detallada con historial de lectura y fórmulas automáticas
    ws_lecturas = wb.create_sheet(title="Historial de Lectura")
    encabezados = ["Historia", "Capítulos Completados", "Calificación"]
    ws_lecturas.append(encabezados)

    # Aplicamos color y negrita a la primera fila (encabezados)
    for col in range(1, len(encabezados) + 1):
        celda = ws_lecturas.cell(row=1, column=col)
        celda.font = estilo_encabezado
        celda.fill = fondo_morado

    # Insertamos cada historia leída como una nueva fila de la hoja
    for item in filas_lectura:
        ws_lecturas.append([
            _sanitizar_celda_excel(item["historia"]),
            item["capitulos_completados"],
            item["calificacion"],
        ])

    # Agregamos una fila final usando fórmulas nativas de Excel (SUM y AVERAGE)
    if filas_lectura:
        fila_total = len(filas_lectura) + 2
        ws_lecturas.cell(row=fila_total, column=1, value="TOTAL / PROMEDIO")
        ws_lecturas.cell(row=fila_total, column=2, value=f"=SUM(B2:B{fila_total - 1})")
        ws_lecturas.cell(row=fila_total, column=3, value=f"=AVERAGE(C2:C{fila_total - 1})")

    # --- BLOQUE 5: Guardar el archivo en memoria y definir su nombre ---
    # Guardamos el archivo .xlsx en un buffer de memoria para enviarlo rápido al usuario.
    buffer = io.BytesIO()
    wb.save(buffer)
    contenido_bytes = buffer.getvalue()

    fecha_archivo = datetime.now(timezone.utc).strftime("%Y%m%d")
    nombre_archivo = f"XOOK_Reporte_{usuario.handle}_{fecha_archivo}.xlsx"

    return contenido_bytes, sha256_reporte, nombre_archivo


# --- BLOQUE 6: Endpoint (ruta web) para descargar el archivo Excel ---
# Cuando el usuario presiona el botón "Exportar reporte (.xlsx)" en la página web,
# el navegador llama a esta ruta y recibe el archivo listo para descargar.
@router.get("/me/exportar-excel")
def exportar_reporte_excel_lector(
    usuario=Depends(obtener_usuario_actual),  # Valida que el usuario haya iniciado sesión
    db: Session = Depends(get_db),            # Abre conexión a PostgreSQL
):
    # Genera los bytes del Excel, su código SHA-256 y el nombre del archivo
    contenido_xlsx, sha256_reporte, nombre_archivo = generar_reporte_excel_usuario(
        usuario, db
    )

    # Envía el archivo como descarga (.xlsx) y adjunta el SHA-256 en los encabezados HTTP
    return StreamingResponse(
        io.BytesIO(contenido_xlsx),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{nombre_archivo}"',
            "X-XOOK-SHA256": sha256_reporte,
        },
    )
