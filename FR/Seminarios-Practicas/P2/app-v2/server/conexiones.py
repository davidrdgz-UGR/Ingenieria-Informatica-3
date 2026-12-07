from datetime import datetime

import json

from config import (
    modoDebug,
    maxMensaje
)

from server.acciones import (
    respuestaError,
    procesarPeticion
)

from server.interfaz import mostrarTablero

from protocolo import (
    enviarMensaje,
    decodificarMensaje
)


# Función auxiliar para mostrar texto en una sola línea del historial
def resumirTexto(valor, limite=60):

    # Evitamos que los saltos de línea o caracteres de control alteren la terminal
    texto = "".join(c if c.isprintable() else " " for c in str(valor))
    texto = " ".join(texto.split())

    if len(texto) > limite:
        texto = texto[:limite - 1] + "…"

    return texto


# Registramos la actividad de cada conexión con bloqueoDatos adquirido
def registrarEvento(estado, idConexion, IPCliente, accion, detalle):

    hora = datetime.now().strftime("%H:%M:%S")
    direccion = f"{IPCliente[0]}:{IPCliente[1]}"
    accion = resumirTexto(accion, 30)
    detalle = resumirTexto(detalle)

    estado.historialConexiones.append({
        "hora": hora,
        "id": idConexion,
        "direccion": direccion,
        "accion": accion,
        "detalle": detalle
    })

    # Actualizamos también la última acción del cliente si sigue conectado
    if idConexion in estado.conexionesActivas:
        estado.conexionesActivas[idConexion]["ultimaAccion"] = accion


# Registramos el resultado de una petición ya procesada
def registrarPeticion(estado, idConexion, IPCliente, peticion, respuesta):

    accion = peticion.get("accion") if isinstance(peticion, dict) else None

    if accion == "listar" and respuesta["estado"] == "ok":
        return

    if not isinstance(accion, str) or not accion:
        accion = "Petición inválida"

    estadoRespuesta = "OK" if respuesta["estado"] == "ok" else "ERROR"
    detalle = respuesta["mensaje"]

    # Incluimos el código y la descripción de las nuevas tareas
    if respuesta["estado"] == "ok":

        if accion in ("nuevaTarea", "nueva"):
            detalle = f"{respuesta['codigo']} - {peticion['texto']}"

        elif accion == "listar":
            detalle = (
                f"{respuesta['total']} pendientes | "
                f"Página {respuesta['pagina']}/{respuesta['paginas']}"
            )

    registrarEvento(estado, idConexion, IPCliente, f"{accion} [{estadoRespuesta}]", detalle)


# Función que atiende a un cliente en su propio hilo
def atenderCliente(estado, conexion, IPCliente):


    idConexion = None

    try:

        # Asignamos un identificador distinto a cada sesión TCP
        with estado.bloqueoDatos:

            idConexion = f"C-{estado.contadorConexiones:03d}"
            estado.contadorConexiones += 1

            estado.conexionesActivas[idConexion] = {
                "direccion": f"{IPCliente[0]}:{IPCliente[1]}",
                "hora": datetime.now().strftime("%H:%M:%S"),
                "ultimaAccion": "Conexión abierta"
            }

            registrarEvento(estado, idConexion, IPCliente, "Conexión abierta", "Cliente conectado")

            if modoDebug:

                print("\n" + "=" * 60)
                print("NUEVA CONEXIÓN")
                print("=" * 60)

                print("Cliente conectado:", IPCliente)
                print(f"Dirección IP: {IPCliente[0]}")
                print(f"Puerto de origen: {IPCliente[1]}")
                print(f"Identificador: {idConexion}")

            # Refrescamos el tablero nada más aceptar una conexión
            if not estado.detenerServidor.is_set():
                mostrarTablero(estado)

        with conexion:
            with conexion.makefile("rb") as entrada:

                # Mantenemos la conexión con el cliente
                while not estado.detenerServidor.is_set():

                    # Recibimos un mensaje JSON completo
                    mensaje = entrada.readline(maxMensaje + 1)

                    # Comprobamos si el cliente ha cerrado la conexión
                    if not mensaje or estado.detenerServidor.is_set():
                        break

                    # Limitamos el tamaño para evitar lecturas excesivas
                    if len(mensaje) > maxMensaje:

                        with estado.bloqueoDatos:
                            registrarEvento(estado, idConexion, IPCliente, "Petición inválida [ERROR]", "Mensaje demasiado grande")
                            if not estado.detenerServidor.is_set():
                                mostrarTablero(estado)

                        enviarMensaje(conexion, respuestaError("Mensaje demasiado grande"))
                        break

                    # Comprobamos que el mensaje está completo
                    if not mensaje.endswith(b"\n"):

                        with estado.bloqueoDatos:
                            registrarEvento(estado, idConexion, IPCliente, "Petición inválida [ERROR]", "Mensaje incompleto")
                            if not estado.detenerServidor.is_set():
                                mostrarTablero(estado)

                        break

                    # Convertimos el mensaje JSON en un diccionario
                    try:
                        peticion = decodificarMensaje(mensaje)
                    except (ValueError, RecursionError):
                        # Un JSON inválido no debe interrumpir la sesión
                        with estado.bloqueoDatos:
                            registrarEvento(estado, idConexion, IPCliente, "Petición inválida [ERROR]", "Mensaje JSON incorrecto")
                            if not estado.detenerServidor.is_set():
                                mostrarTablero(estado)

                        enviarMensaje(conexion, respuestaError("Mensaje JSON incorrecto"))
                        continue

                    # Solo un hilo puede modificar o mostrar los datos cada vez
                    with estado.bloqueoDatos:

                        # No iniciamos nuevas operaciones durante el cierre
                        if estado.detenerServidor.is_set():
                            break

                        if modoDebug:

                            # Salida formateada
                            print("\n--- PETICIÓN RECIBIDA ---")
                            print(json.dumps(peticion, indent=4, ensure_ascii=False).encode("utf-8", errors="backslashreplace").decode("utf-8"))

                            # Salida original sin formatear
                            # print("Petición recibida:", peticion)

                            if isinstance(peticion, dict):
                                print("\nAcción:", repr(peticion.get("accion")))

                        respuesta = procesarPeticion(estado, peticion)

                        if modoDebug:

                            # Salida de la respuesta sin formatear
                            # print("Respuesta enviada:", respuesta)

                            # Salida de la respuesta formateada
                            print("\n--- RESPUESTA AL CLIENTE ---")
                            print(json.dumps(respuesta, indent=4, ensure_ascii=False))

                        # Las consultas no modifican el tablero de tareas;
                        # solo registramos las consultas que producen errores
                        registrarPeticion(estado, idConexion, IPCliente, peticion, respuesta)

                        # Ahora refrescamos el tablero incluso si la operación falla
                        mostrarTablero(estado)

                    # No mantenemos el bloqueo durante el envío por la red
                    # Convertimos la respuesta a JSON y la enviamos
                    enviarMensaje(conexion, respuesta)

    except OSError as error:

        # Una desconexión inesperada solo afecta al hilo de ese cliente
        if not estado.detenerServidor.is_set():
            with estado.bloqueoDatos:
                if modoDebug:
                    print(f"\nError de conexión con {IPCliente}: {error}")

                if idConexion is not None:
                    registrarEvento(estado, idConexion, IPCliente, "Conexión [ERROR]", error)
                    mostrarTablero(estado)

    finally:

        # Garantizamos el cierre de la conexión
        conexion.close()

        # Retiramos la conexión de la lista activa, pero no de su historial
        with estado.bloqueoDatos:

            if idConexion is not None:

                registrarEvento(estado, idConexion, IPCliente, "Conexión cerrada", "Cliente desconectado")
                estado.conexionesActivas.pop(idConexion, None)

            if modoDebug:
                print("\nConexión finalizada")
                print("=" * 60)

            if not estado.detenerServidor.is_set():
                mostrarTablero(estado)
