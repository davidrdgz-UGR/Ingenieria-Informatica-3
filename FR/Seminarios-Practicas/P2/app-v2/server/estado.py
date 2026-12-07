from threading import Lock, Event
from collections import deque

from config import maxEventos


class EstadoServidor:

    def __init__(self):

        # Lista de tareas pendientes
        self.tareas = []

        # Contador para generar códigos únicos
        self.contador = 1

        # Registro de conexiones activas
        self.conexionesActivas = {}

        # Contador para identificar las conexiones
        self.contadorConexiones = 1

        # Historial de conexiones y acciones
        self.historialConexiones = deque(maxlen=maxEventos)

        # Bloqueo para proteger los datos compartidos
        self.bloqueoDatos = Lock()

        # Evento que indica que el servidor se está cerrando
        self.detenerServidor = Event()