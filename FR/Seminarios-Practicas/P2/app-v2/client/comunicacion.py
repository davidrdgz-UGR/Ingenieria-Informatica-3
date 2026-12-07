from config import maxMensaje

from protocolo import (
    enviarMensaje,
    decodificarMensaje
)


# Función auxiliar para recibir y validar una respuesta JSON del servidor
def recibirRespuesta(entrada):

    # Recibimos la respuesta del servidor
    mensaje = entrada.readline(maxMensaje + 1)

    # Comprobamos si el servidor ha cerrado la conexión
    if not mensaje:
        print("\nEl servidor ha cerrado la conexión")
        return None

    if len(mensaje) > maxMensaje:
        print("\nRespuesta demasiado grande")
        return None

    if mensaje.endswith(b"\n"):

        # Convertimos la respuesta JSON en un diccionario
        try:
            respuesta = decodificarMensaje(mensaje)
        except (ValueError, RecursionError):
            print("\nRespuesta JSON incorrecta. Cerramos la sesión.")
            return None

        # print("Respuesta del servidor:", respuesta)

        # Validamos la estructura de la respuesta
        if (not isinstance(respuesta, dict)
                or respuesta.get("estado") not in ("ok", "error")
                or not isinstance(respuesta.get("mensaje"), str)):
            print("\nRespuesta del servidor no válida")
            return None

        return respuesta

    else:

        print("\nRespuesta incompleta")
        return None


# Función para consultar las tareas pendientes del servidor
def consultarTareas(socketCliente, entrada, pagina):

    # Creamos la petición de consulta
    peticion = {
        "accion": "listar",
        "pagina": pagina
    }

    # Convertimos el diccionario a JSON y enviamos
    enviarMensaje(socketCliente, peticion)

    respuesta = recibirRespuesta(entrada)

    if respuesta is None:
        return None

    if respuesta["estado"] == "error":
        print("\nNo se pudo consultar el listado:", respuesta["mensaje"])
        return None

    # Validamos los campos que necesita la tabla
    lista = respuesta.get("tareas")
    total = respuesta.get("total")
    pagina = respuesta.get("pagina")
    paginas = respuesta.get("paginas")

    if (not isinstance(lista, list)
            or type(total) is not int or total < 0
            or type(pagina) is not int or type(paginas) is not int
            or not 1 <= pagina <= paginas
            or not all(isinstance(tarea, dict)
                       and all(isinstance(tarea.get(campo), str)
                               for campo in ("codigo", "hora", "texto"))
                       for tarea in lista)):
        print("\nListado de tareas no válido")
        return None

    return respuesta
