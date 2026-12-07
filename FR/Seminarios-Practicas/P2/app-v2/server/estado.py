from threading import Lock, Event
from collections import deque
from config import maxEventos


class EstadoServidor:

    def __init__(self):

        # Gestión de tareas
        self.tareas = []
        self.contador = 1

        # Gestión de conexiones
        self.conexionesActivas = {}
        self.contadorConexiones = 1

        # Historial de actividad
        self.historialConexiones = deque(maxlen=maxEventos)

        # Control de concurrencia
        self.bloqueoDatos = Lock()
        self.detenerServidor = Event()