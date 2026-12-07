# IMPORTS
import os
# import json
from socket import *
# from datetime import datetime
from threading import Thread

# IMPORTS PRACTICA
from config import rutaDatos
from server.estado import EstadoServidor
from server.interfaz import mostrarTablero
from server.conexiones import atenderCliente

from server.almacenamiento import (
    cargarDatos,
    guardarDatos
)
from config import (
    puertoServidor,
    maxMensaje,
    modoDebug,
    tareasPorPagina,
    maxEventos,
    colaConexiones,
    timeoutAceptacion
)



# Conservamos los últimos 30 eventos aunque se limpie la terminal
# El historial se mantiene en memoria mientras el servidor está en ejecución
# maxEventos = 30  # Ahora se importa desde config.py

# Puerto de escucha del servidor
# puertoServidor = 9999  # Ahora se importa desde config.py
# print(puertoServidor , "\n");


# Lista de tareas pendientes
#tareas = []

# Contador para generar códigos únicos
#contador = 1



# Inicio y cierre controlado del servidor
def iniciarServidor():

    # Creamos el estado compartido del servidor
    estado = EstadoServidor()

    # Guardamos únicamente los hilos y conexiones activos
    clientes = []
    socketServidor = None
    conexionPendiente = None
    tableroInicializado = False

    try:

        # Recuperamos los datos almacenados
        estado.tareas, estado.contador = cargarDatos()

        # Creamos el archivo si todavía no existe
        if not os.path.exists(rutaDatos):
            guardarDatos(estado.tareas, estado.contador)

        # Creamos un socket TCP utilizando IPv4 / SOCK STREAM -> TCP | SOCK_DGRAM -> UDP
        socketServidor = socket(AF_INET, SOCK_STREAM)

        # En sistemas POSIX facilita reiniciar el servidor tras cerrar conexiones
        if os.name != "nt":
            socketServidor.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
        # print(f"Socket {socketServidor}")

        # Asociamos el socket al puerto ( Primer campo para escuchar en todas las interfaces IPv4 disponibles ).
        socketServidor.bind(("", puertoServidor))
        # print(f"Socket - Puerto {socketServidor}")


        # Ponemos el servidor en modo escucha ( 5 es el tamaño para la cola de conexiones pendientes de aceptacion)
        socketServidor.listen(colaConexiones)

        # Permite comprobar periódicamente la interrupción de teclado
        socketServidor.settimeout(timeoutAceptacion)
        # print(f"Socket - Escucha {socketServidor}")


        if modoDebug:
            print("=" * 60)
            print("SERVIDOR TCP - TABLERO DE TAREAS - MODO DEBUG ")
            print(f"Puerto de escucha: {puertoServidor}")
            print("Servidor TCP listo para recibir conexiones")
            print("=" * 60)

        # Mostramos el tablero al iniciar el servidor
        mostrarTablero(estado)
        tableroInicializado = True

        # Bucle principal: aceptamos conexiones sin esperar a que termine cada cliente
        while not estado.detenerServidor.is_set():

            # Eliminamos del registro los hilos que ya han terminado
            clientes = [(hilo, conexion) for hilo, conexion in clientes
                        if hilo.is_alive()]

            try:
                conexion, IPCliente = socketServidor.accept() # accept() es bloqueante por defecto ( por lo que el bucle no se queda ejecutandose constantemente )
                # Ahora su espera está limitada por settimeout(0.5).
            except timeout:
                continue

            # Conservamos la conexión hasta que el hilo quede registrado
            conexionPendiente = conexion

            # Las conexiones de clientes permanecen en modo bloqueante
            conexion.settimeout(None)

            # Creamos un hilo independiente para atender al cliente
            # No es daemon: esperaremos a que termine durante el cierre
            hilo = Thread(target=atenderCliente, args=(estado, conexion, IPCliente))
            clientes.append((hilo, conexion))

            # Iniciamos el hilo y volvemos a esperar nuevas conexiones
            hilo.start()
            conexionPendiente = None

    except KeyboardInterrupt:
        print("\nDeteniendo el servidor...")

    except (OSError, ValueError, RecursionError) as error:
        print(f"\nError al iniciar o ejecutar el servidor: {error}")
        print("No se sobrescribirán los datos si el archivo es incorrecto.")
        raise SystemExit(1)

    finally:

        # Indicamos a todos los hilos que deben finalizar
        estado.detenerServidor.set()

        if socketServidor is not None:
            socketServidor.close()

        if conexionPendiente is not None:
            conexionPendiente.close()

        # Desbloqueamos las lecturas y escrituras de los clientes activos
        for hilo, conexion in clientes:
            try:
                conexion.shutdown(SHUT_RDWR)
            except OSError:
                # Es posible que el cliente ya se haya desconectado
                pass

        # Esperamos a que terminen las operaciones en curso
        for hilo, conexion in clientes:
            if hilo.is_alive():
                hilo.join()
            conexion.close()

        # Dibujamos una última vez el historial con todas las desconexiones
        if tableroInicializado:
            with estado.bloqueoDatos:
                mostrarTablero(estado)

        print("Servidor cerrado correctamente.")


if __name__ == "__main__":
    iniciarServidor()
