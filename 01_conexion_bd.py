# =============================================================================
# XOOK - Módulo 1: Conexión con la Base de Datos (PostgreSQL + SQLAlchemy)
# Extracto simplificado y comentado del archivo real: backend/app/core/database.py
# =============================================================================

# --- BLOQUE 1: Importaciones y configuración de la dirección de la BD ---
# Traemos las herramientas de SQLAlchemy para conectarnos a PostgreSQL
# y leemos la dirección de la base de datos desde una variable de entorno.
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Dirección de conexión: indica usuario, contraseña, servidor, puerto y nombre de la BD.
# En producción se lee desde el archivo .env para no exponer contraseñas en el código.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://usuario:password@localhost:5432/xook_db",
)


# --- BLOQUE 2: Creación del motor de conexión (Engine) ---
# El "engine" es el puente principal entre Python (FastAPI) y PostgreSQL.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,   # Verifica que la conexión siga viva antes de usarla
    pool_size=10,         # Mantiene hasta 10 conexiones listas al mismo tiempo
    max_overflow=10,      # Permite abrir 10 conexiones extra si hay muchos usuarios
    pool_recycle=1800,    # Renueva conexiones cada 30 minutos para evitar cortes
    # Fuerza codificación UTF-8 para evitar errores con acentos y la letra "ñ" en Windows
    connect_args={"options": "-c client_encoding=utf8"},
)


# --- BLOQUE 3: Fábrica de sesiones y clase base para las tablas ---
# SessionLocal crea una sesión independiente para cada usuario que hace una petición.
# autocommit=False asegura que los cambios solo se guarden cuando confirmamos con commit().
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base es la clase padre que heredan todas nuestras tablas (usuarios, historias, progresos, etc.).
Base = declarative_base()


# --- BLOQUE 4: Función para abrir y cerrar la conexión automáticamente ---
# Cada vez que una ruta del servidor necesita consultar o guardar datos, usa get_db().
# Al terminar la petición, el bloque "finally" garantiza que la conexión se cierre
# para no saturar la base de datos.
def get_db():
    db = SessionLocal()
    try:
        yield db          # Entrega la conexión activa a la función que la solicitó
    finally:
        db.close()        # Cierra la conexión siempre, incluso si ocurre un error


# --- BLOQUE 5: Ejemplo sencillo de uso en una consulta ---
# Así es como cualquier ruta de XOOK consulta un usuario en PostgreSQL usando get_db():
#
#   @router.get("/usuarios/{usuario_id}")
#   def obtener_usuario(usuario_id: int, db: Session = Depends(get_db)):
#       # Busca el primer registro cuyo id coincida en la tabla Usuario
#       usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
#       return usuario
