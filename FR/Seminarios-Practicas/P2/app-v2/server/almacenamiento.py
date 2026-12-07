import json
import os

from config import rutaDatos


# Ruta del archivo de almacenamiento
# rutaDatos = os.path.join(os.path.dirname(os.path.abspath(__file__)),"datos.json")


# Función para cargar las tareas y el contador
def cargarDatos():

    # Comprobamos si existe el archivo JSON
    try:

        # Abrimos el archivo en modo lectura
        with open(rutaDatos, "r", encoding="utf-8") as archivo:

            datos = json.load(archivo)

    except FileNotFoundError:
        return [], 1

    # Validamos la estructura para no sobrescribir un archivo dañado
    if not isinstance(datos, dict):
        raise ValueError("El archivo debe contener un objeto JSON")

    lista = datos.get("tareas")
    siguiente = datos.get("contador")

    if not isinstance(lista, list) or type(siguiente) is not int or siguiente < 1:
        raise ValueError("Lista de tareas o contador incorrectos")

    codigos = set()

    for tarea in lista:

        if not isinstance(tarea, dict):
            raise ValueError("Hay una tarea con formato incorrecto")

        if not all(isinstance(tarea.get(campo), str)
                   for campo in ("codigo", "hora", "texto")):
            raise ValueError("Campos de tarea incorrectos")

        codigo = tarea["codigo"]

        if not codigo.startswith("T-") or not codigo[2:].isascii() or not codigo[2:].isdigit():
            raise ValueError("Código de tarea incorrecto")

        numero = int(codigo[2:])

        if (numero < 1 or codigo != f"T-{numero:03d}" or
                numero >= siguiente or codigo in codigos):
            raise ValueError("Código duplicado o contador inconsistente")

        # Verificamos que los campos se pueden codificar en UTF-8
        for campo in ("codigo", "hora", "texto"):
            tarea[campo].encode("utf-8")

        codigos.add(codigo)

    # Devolvemos las tareas y el contador almacenados
    return lista, siguiente


# Función para guardar las tareas y el contador
def guardarDatos(tareas, contador):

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