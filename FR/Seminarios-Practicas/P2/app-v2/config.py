import os

# ================= CONFIGURACIÓN DE RED =================

# Dirección IP del servidor (utilizada por el cliente)
nombreServidor = "127.0.0.1"

# Puerto de escucha del servidor
puertoServidor = 9999

# Límite de cada mensaje JSON: 64 KiB
maxMensaje = 64 * 1024


# ================= CONFIGURACIÓN DEL SERVIDOR =================

# Activar o desactivar las salidas de depuración
modoDebug = False

# Número máximo de tareas por página
tareasPorPagina = 10

# Número máximo de eventos en el historial
maxEventos = 30

# Tamaño de la cola de conexiones pendientes
colaConexiones = 5

# Tiempo de espera del accept()
timeoutAceptacion = 0.5


# ================= CONFIGURACIÓN DEL CLIENTE =================

# Tiempo máximo para establecer la conexión
timeoutConexion = 5

# Tiempo máximo para recibir una respuesta
timeoutRespuesta = 15


# ================= CONFIGURACIÓN DEL ALMACENAMIENTO =================

# Ruta del archivo de almacenamiento
rutaDatos = os.path.join( os.path.dirname(os.path.abspath(__file__)) , "datos.json" )
