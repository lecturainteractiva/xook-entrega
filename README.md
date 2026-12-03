# XOOK — Código Comentado para Entrega Final

Esta carpeta contiene un **extracto simplificado y comentado bloque por bloque** de los módulos principales del proyecto **XOOK** solicitados para la entrega:

| Archivo | Qué demuestra |
| :--- | :--- |
| `01_conexion_bd.py` | Conexión con la base de datos PostgreSQL y manejo de sesiones con SQLAlchemy. |
| `02_seguridad_sha256.py` | Algoritmo de seguridad **SHA-256** (huella de integridad y códigos OTP), además de contraseñas encriptadas (`bcrypt`) y sesiones (`JWT`). |
| `03_exportacion_excel.py` | Proceso completo para exportar la información del usuario a formato **Excel (`.xlsx`)** con `openpyxl`, fórmulas y firma SHA-256. |
| `04_pagina_web_exportar.tsx` | Parte de la interfaz web (React / Next.js) donde el usuario solicita la descarga del Excel y visualiza su código de integridad SHA-256. |

> **Nota:** Estos archivos son versiones resumidas del código real de XOOK (frontend y backend completos) enfocadas únicamente en explicar con claridad cómo funciona cada bloque, sin incluir las demás vistas ni dependencias del proyecto completo.
