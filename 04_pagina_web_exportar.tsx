// =============================================================================
// XOOK - Módulo 4: Interfaz Web para Exportar el Reporte Excel y Ver SHA-256
// Extracto simplificado y comentado de:
//   - frontend/src/lib/servicios/auth.service.ts
//   - frontend/src/app/(equipo)/configuracion/page.tsx y VistaInnovadora.tsx
// =============================================================================

import React, { useState } from "react";

const API_URL = "http://localhost:8000/api/v1";

// --- BLOQUE 1: Función que solicita el archivo Excel al servidor ---
// Envía el token de sesión del usuario al backend, recibe el archivo .xlsx
// junto con su código SHA-256 y dispara la descarga en el navegador.
async function descargarReporteExcel(): Promise<{
  nombreArchivo: string;
  sha256: string;
}> {
  // 1. Obtenemos el token JWT guardado cuando el usuario inició sesión
  const token = localStorage.getItem("xook_token");

  // 2. Hacemos la petición GET a la ruta del backend que construye el Excel
  const respuesta = await fetch(`${API_URL}/auth/me/exportar-excel`, {
    method: "GET",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });

  if (!respuesta.ok) {
    throw new Error("No se pudo generar el reporte de Excel.");
  }

  // 3. Leemos el archivo binario (.xlsx) y el encabezado con el código SHA-256
  const archivoBlob = await respuesta.blob();
  const sha256 = respuesta.headers.get("X-XOOK-SHA256") || "";
  const nombreArchivo = "XOOK_Reporte_Lector.xlsx";

  // 4. Creamos un enlace temporal para que el navegador descargue el archivo automáticamente
  const urlTemporal = URL.createObjectURL(archivoBlob);
  const enlace = document.createElement("a");
  enlace.href = urlTemporal;
  enlace.download = nombreArchivo;
  document.body.appendChild(enlace);
  enlace.click();

  // 5. Limpiamos el enlace temporal de la memoria
  document.body.removeChild(enlace);
  URL.revokeObjectURL(urlTemporal);

  return { nombreArchivo, sha256 };
}

// --- BLOQUE 2: Componente visual en la página web (Configuración de cuenta) ---
// Muestra al usuario la tarjeta con el botón de exportación y, al terminar,
// presenta en pantalla el código SHA-256 del archivo descargado.
export function TarjetaExportarExcel() {
  // Estados para controlar la carga, el código SHA-256 y avisos al usuario
  const [descargando, setDescargando] = useState(false);
  const [sha256UltimoExcel, setSha256UltimoExcel] = useState("");
  const [mensaje, setMensaje] = useState("");

  // Función que se ejecuta al hacer clic en el botón
  const manejarDescarga = async () => {
    setDescargando(true);
    setMensaje("");

    try {
      const resultado = await descargarReporteExcel();
      setSha256UltimoExcel(resultado.sha256);
      setMensaje(`Reporte «${resultado.nombreArchivo}» descargado correctamente.`);
    } catch (error) {
      setMensaje("Ocurrió un error al exportar el reporte.");
    } finally {
      setDescargando(false);
    }
  };

  // --- BLOQUE 3: Interfaz gráfica (GUI) ---
  // Tarjeta limpia y accesible con retroalimentación visual durante la descarga.
  return (
    <section className="ui-card">
      <div>
        <span>Exportación de datos</span>
        <h3>Descargar reporte de actividad (.xlsx)</h3>
        <p>
          Descarga un archivo Excel con tu resumen de lecturas, capítulos
          completados y métricas, junto con su código de verificación de
          integridad.
        </p>

        {/* Si ya se descargó el archivo, mostramos su huella SHA-256 */}
        {sha256UltimoExcel && (
          <div>
            <strong>Código de integridad (SHA-256): </strong>
            <code>{sha256UltimoExcel}</code>
          </div>
        )}

        {/* Mensaje de confirmación o error */}
        {mensaje && <p>{mensaje}</p>}
      </div>

      {/* Botón principal que dispara la exportación */}
      <button type="button" disabled={descargando} onClick={manejarDescarga}>
        {descargando ? "Generando archivo..." : "Exportar reporte (.xlsx)"}
      </button>
    </section>
  );
}
