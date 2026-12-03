# =============================================================================
# XOOK - Módulo 2: Seguridad con SHA-256, Contraseñas y Sesiones
# Extracto simplificado y comentado del archivo real: backend/app/core/security.py
# =============================================================================

# --- BLOQUE 1: Importaciones y configuración de seguridad ---
# hashlib y hmac permiten aplicar el algoritmo criptográfico SHA-256.
# secrets genera valores aleatorios seguros para proteger códigos temporales.
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
import secrets
from typing import Any, Optional, Tuple
from jose import jwt
from passlib.context import CryptContext

# Clave secreta del servidor (leída desde variables de entorno)
SECRET_KEY = os.getenv("SECRET_KEY", "clave-secreta-de-ejemplo")
ALGORITHM = "HS256"

# Configuración para encriptar contraseñas de usuarios con bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# --- BLOQUE 2: Generación de huella digital SHA-256 ---
# Convierte cualquier texto en una huella única de 64 caracteres (hash SHA-256).
# Si se cambia aunque sea una sola letra del texto original, la huella cambia por completo.
def calcular_sha256_texto(texto: str) -> str:
    return hashlib.sha256((texto or "").encode("utf-8")).hexdigest()


# Convierte un diccionario o lista de datos a un formato JSON ordenado y limpio,
# y después le calcula su huella SHA-256.
# En XOOK se usa para generar la firma de integridad del reporte de Excel.
def calcular_sha256_canonico(datos: Any) -> str:
    # sort_keys=True ordena las claves alfabéticamente para que los mismos datos
    # siempre generen exactamente el mismo código SHA-256.
    texto_ordenado = json.dumps(
        datos,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        default=str,
    )
    return calcular_sha256_texto(texto_ordenado)


# --- BLOQUE 3: Protección de códigos temporales (OTP) con HMAC-SHA256 ---
# Cuando el usuario inicia sesión o verifica su correo con un código de 6 dígitos (OTP),
# nunca guardamos ese código en texto normal en la base de datos.
# En su lugar, mezclamos el código con un valor aleatorio ("salt") y la clave del servidor,
# y guardamos únicamente el resultado encriptado con SHA-256.
def generar_hash_otp_sha256(
    codigo: str, salt: Optional[str] = None
) -> Tuple[str, str]:
    salt_real = salt or secrets.token_hex(16)          # Genera un salt aleatorio único
    clave_servidor = SECRET_KEY.encode("utf-8")        # Convierte la clave a bytes
    mensaje = f"{salt_real}:{str(codigo).strip()}".encode("utf-8")

    # Crea el hash combinando clave del servidor + salt + código mediante HMAC-SHA256
    hash_generado = hmac.new(clave_servidor, mensaje, hashlib.sha256).hexdigest()
    return hash_generado, salt_real


# --- BLOQUE 4: Verificación segura del código OTP ---
# Cuando el usuario escribe el código recibido en su correo, volvemos a calcular
# su hash SHA-256 con el mismo salt y lo comparamos contra el hash guardado.
def verificar_hash_otp_sha256(
    codigo: str, salt: str, hash_esperado: str
) -> bool:
    if not codigo or not salt or not hash_esperado:
        return False

    hash_actual, _ = generar_hash_otp_sha256(codigo, salt=salt)
    # compare_digest compara ambas cadenas de forma segura contra ataques de tiempo
    return hmac.compare_digest(hash_actual, str(hash_esperado))


# --- BLOQUE 5: Contraseñas encriptadas (bcrypt) y tokens de sesión (JWT) ---
# Como complemento de seguridad en la plataforma:

# Encripta la contraseña del usuario antes de guardarla en la base de datos.
def generar_password_hash(password: str) -> str:
    return pwd_context.hash(password)


# Comprueba si la contraseña escrita al iniciar sesión coincide con la guardada.
def verificar_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# Crea un token JWT con fecha de expiración para mantener la sesión iniciada.
def crear_access_token(data: dict, minutos_validez: int = 60) -> str:
    datos_token = data.copy()
    expiracion = datetime.now(timezone.utc) + timedelta(minutes=minutos_validez)
    datos_token.update({"exp": expiracion})
    return jwt.encode(datos_token, SECRET_KEY, algorithm=ALGORITHM)
