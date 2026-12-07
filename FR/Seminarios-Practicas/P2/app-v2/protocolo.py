import json


# Función para convertir un diccionario en un mensaje JSON
def codificarMensaje(mensaje):

    return (json.dumps(mensaje) + "\n").encode("utf-8")


# Función para convertir un mensaje JSON en un objeto Python
def decodificarMensaje(mensaje):

    return json.loads(mensaje.decode("utf-8"))


# Función para enviar un mensaje JSON mediante TCP
def enviarMensaje(conexion, mensaje):

    conexion.sendall(codificarMensaje(mensaje))