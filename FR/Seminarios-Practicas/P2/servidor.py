from socket import *
from datetime import datetime
from threading import Thread, Lock
# from func import mostrarTablero

import json
import os

# Activar o desactivar las salidas de depuración  / añadido en func.py
modoDebug = False

# Bloqueo para proteger la lista de tareas, el contador y datos.json
bloqueoDatos = Lock()

# Puerto de escucha del servidor
puertoServidor = 9999
# print(puertoServidor , "\n");

# Creamos un socket TCP utilizando IPv4 / SOCK STREAM -> TCP | SOCK_DGRAM -> UDP
socketServidor = socket(AF_INET, SOCK_STREAM)
# print(f"Socket {socketServidor}")

# Asociamos el socket al puerto ( Primer campo para escuchar en todas las interfaces IPv4 disponibles ).
socketServidor.bind(("", puertoServidor))
# print(f"Socket - Puerto {socketServidor}")


# Ponemos el servidor en modo escucha ( 5 es el tamaño para la cola de conexiones pendientes de aceptacion)
socketServidor.listen(5)
# print(f"Socket - Escucha {socketServidor}")


if modoDebug:
    print("=" * 60)
    print("SERVIDOR TCP - TABLERO DE TAREAS")
    print(f"Puerto de escucha: {puertoServidor}")
    print("Servidor TCP listo para recibir conexiones")
    print("=" * 60)





""" ================================ PRUEBA ================================= """

""" 
while True:

    # Esperamos la conexión de un cliente / El objeto socket -> Metodo accept() devuelve una tupla
    conexion, IPCliente = socketServidor.accept()
    # print(f"conexion - IPCliente | {conexion} - {IPCliente}")


    print("Cliente conectado:", IPCliente)

    # Recibimos el mensaje
    mensaje = conexion.recv(2048).decode()

    print("Recibido:", mensaje)

    # Preparamos y enviamos la respuesta
    respuesta = "OK: " + mensaje.upper()
    conexion.sendall(respuesta.encode())

    # Cerramos la conexión con el cliente
    conexion.close() 
"""

""" ================================ PRUEBA ================================= """




# Ruta del archivo de almacenamiento
rutaDatos = os.path.join(os.path.dirname(os.path.abspath(__file__)),"datos.json")


# Función para cargar las tareas y el contador
def cargarDatos():

    # Comprobamos si existe el archivo JSON
    if not os.path.exists(rutaDatos):
        return [], 1

    # Abrimos el archivo en modo lectura
    with open(rutaDatos, "r", encoding="utf-8") as archivo:

        datos = json.load(archivo)

    # Devolvemos las tareas y el contador almacenados
    return datos["tareas"], datos["contador"]


# Función para guardar las tareas y el contador
def guardarDatos():

    datos = {
        "contador": contador,
        "tareas": tareas
    }

    # Escribimos primero en un archivo temporal
    rutaTemporal = rutaDatos + ".tmp"

    with open(rutaTemporal, "w", encoding="utf-8") as archivo:

        json.dump(datos, archivo, indent=4, ensure_ascii=False)

    # Sustituimos el archivo original por el actualizado
    os.replace(rutaTemporal, rutaDatos)


# Función para mostrar el tablero de tareas pendientes
def mostrarTablero():

    # Limpiamos la terminal si no estamos en modo depuración
    if not modoDebug:
        os.system("cls" if os.name == "nt" else "clear")

    print("\n" + "=" * 70)
    print("TABLERO CENTRAL DE TAREAS".center(70))
    print("=" * 70)

    print(f"Servidor TCP | Puerto: {puertoServidor}")

    print("-" * 70)

    # Cabecera de la tabla
    print(f"{'Código':<10} | {'Hora':<12} | Descripción")
    print("-" * 70)

    # Comprobamos si existen tareas pendientes
    if not tareas:
        print("No hay tareas pendientes.")

    else:

        # Mostramos todas las tareas almacenadas
        for tarea in tareas:

            print(
                f"{tarea['codigo']:<10} | "
                f"{tarea['hora']:<12} | "
                f"{tarea['texto']}"
            )

    print("-" * 70)
    print(f"Total de tareas pendientes: {len(tareas)}")
    print("=" * 70)
    print("\nEsperando conexiones...")




# Lista de tareas pendientes
#tareas = []

# Contador para generar códigos únicos
#contador = 1

# Recuperamos los datos almacenados
tareas, contador = cargarDatos()

# Creamos el archivo si todavía no existe
if not os.path.exists(rutaDatos):
    guardarDatos()

# Función que atiende a un cliente en su propio hilo
def atenderCliente(conexion, IPCliente):

    # El contador se comparte entre todos los hilos del servidor
    global contador

    if modoDebug:
        with bloqueoDatos:

            print("\n" + "=" * 60)
            print("NUEVA CONEXIÓN")
            print("=" * 60)

            print("Cliente conectado:", IPCliente)
            print(f"Dirección IP: {IPCliente[0]}")
            print(f"Puerto de origen: {IPCliente[1]}")


    with conexion:
        with conexion.makefile("rb") as entrada:

            # Mantenemos la conexión con el cliente
            while True:

                # Recibimos un mensaje JSON completo
                mensaje = entrada.readline()

                # Comprobamos si el cliente ha cerrado la conexión
                if not mensaje:
                    break

                # Comprobamos que el mensaje está completo
                if not mensaje.endswith(b"\n"):
                    break

                # Convertimos el mensaje JSON en un diccionario
                peticion = json.loads(mensaje.decode())

                # Solo un hilo puede modificar o mostrar los datos cada vez
                with bloqueoDatos:
                    if modoDebug:

                        # Salida formateada
                        print("\n--- PETICIÓN RECIBIDA ---")
                        print(json.dumps(peticion, indent=4, ensure_ascii=False))

                        # Salida original sin formatear
                        # print("Petición recibida:", peticion)

                        print("\nAcción:", peticion["accion"])

                    # Comprobamos si la acción consiste en crear una tarea
                    if peticion["accion"] == "nuevaTarea":

                        if modoDebug:
                            print("Tarea:", peticion["texto"])

                        # Generamos un código único para la tarea
                        codigo = f"T-{contador:03d}"
                        contador += 1

                        # Obtenemos la hora de entrada
                        hora = datetime.now().strftime("%H:%M:%S")

                        # Creamos un diccionario con los datos de la tarea
                        tarea = {
                            "codigo": codigo,
                            "hora": hora,
                            "texto": peticion["texto"]
                        }

                        # Añadimos la tarea a la lista de tareas pendientes
                        tareas.append(tarea)

                        # Guardamos los cambios en el archivo JSON
                        guardarDatos()

                        # Comprobamos que las tareas se almacenan correctamente
                        if modoDebug:

                            # Salida original sin formatear
                            # print("Tareas pendientes:", tareas)

                            # Salida formateada
                            print("\n--- TAREAS PENDIENTES ---")
                            print(json.dumps(tareas, indent=4, ensure_ascii=False))

                        # Creamos un diccionario de respuesta
                        respuesta = {
                            "estado": "ok",
                            "codigo": codigo,
                            "mensaje": "Tarea publicada con éxito"
                        }

                    # Comprobamos si la acción consiste en completar una tarea
                    elif peticion["accion"] == "completada":

                        # Obtenemos el código recibido
                        codigo = peticion["codigo"]

                        if modoDebug:
                            print("Código de tarea:", codigo)

                        # Recorremos la lista de tareas pendientes
                        for tarea in tareas:

                            # Comprobamos si coincide el código
                            if tarea["codigo"] == codigo:

                                # Eliminamos la tarea de la lista
                                tareas.remove(tarea)

                                # Guardamos los cambios en el archivo JSON
                                guardarDatos()

                                if modoDebug:

                                    # Salida original sin formatear
                                    # print("Tareas pendientes:", tareas)

                                    # Salida formateada
                                    print("\n--- TAREAS PENDIENTES ---")
                                    print(json.dumps(tareas, indent=4, ensure_ascii=False))

                                # Creamos un diccionario de respuesta
                                respuesta = {
                                    "estado": "ok",
                                    "mensaje": f"Tarea {codigo} completada correctamente"
                                }

                                # Salimos del bucle cuando encontramos la tarea
                                break

                        else:

                            # No se ha encontrado ninguna tarea con ese código
                            respuesta = {
                                "estado": "error",
                                "mensaje": f"No existe la tarea {codigo}"
                            }

                    else:

                        # Respuesta para las acciones no reconocidas
                        respuesta = {
                            "estado": "error",
                            "mensaje": "Acción no reconocida"
                        }

                    if modoDebug:

                        # Salida de la respuesta sin formatear
                        # print("Respuesta enviada:", respuesta)

                        # Salida de la respuesta formateada
                        print("\n--- RESPUESTA AL CLIENTE ---")
                        print(json.dumps(respuesta, indent=4, ensure_ascii=False))

                    # Actualizamos el tablero si la operación ha sido correcta
                    if respuesta["estado"] == "ok":
                        mostrarTablero()

                # No mantenemos el bloqueo durante el envío por la red
                # Convertimos la respuesta a JSON y la enviamos
                conexion.sendall(
                    (json.dumps(respuesta) + "\n").encode()
                )


    if modoDebug:
        with bloqueoDatos:
            print("\nConexión finalizada")
            print("=" * 60)


# Mostramos el tablero al iniciar el servidor
mostrarTablero()

# Bucle principal: aceptamos conexiones sin esperar a que termine cada cliente
while True:

    conexion, IPCliente = socketServidor.accept() # accept() es bloqueante por defecto ( por lo que el bucle no se queda ejecutandose constantemente )

    # Creamos un hilo independiente para atender al cliente
    hilo = Thread(target=atenderCliente, args=(conexion, IPCliente), daemon=True)

    # Iniciamos el hilo y volvemos a esperar nuevas conexiones
    hilo.start()
