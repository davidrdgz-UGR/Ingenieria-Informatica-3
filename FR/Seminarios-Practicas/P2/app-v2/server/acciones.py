from datetime import datetime

import json

from config import (
    modoDebug,
    tareasPorPagina
)

from server.almacenamiento import guardarDatos




# Función auxiliar para crear una respuesta de error
def respuestaError(mensaje):
    return {"estado": "error", "mensaje": mensaje}



# Procesamos la petición mientras el hilo tiene adquirido bloqueoDatos
def procesarPeticion(estado, peticion):

    # El contador se comparte entre todos los hilos del servidor

    # Un mensaje válido debe ser un diccionario con una acción de texto
    if not isinstance(peticion, dict) or not isinstance(peticion.get("accion"), str):
        return respuestaError("Petición incorrecta: falta una acción válida")

    # Comprobamos si la acción consiste en crear una tarea
    if peticion["accion"] in ("nuevaTarea", "nueva"):

        # Validamos que la descripción sea texto y no esté vacía
        texto = peticion.get("texto")
        if not isinstance(texto, str) or not texto.strip():
            return respuestaError("La tarea no puede estar vacía")

        # Rechazamos texto que no pueda guardarse en UTF-8
        try:
            texto.encode("utf-8")
        except UnicodeError:
            return respuestaError("La descripción contiene caracteres no válidos")

        if modoDebug:
            print("Tarea:", peticion["texto"])

        # Generamos un código único para la tarea
        codigo = f"T-{estado.contador:03d}"
        estado.contador += 1

        # Obtenemos la hora de entrada
        hora = datetime.now().strftime("%H:%M:%S")

        # Creamos un diccionario con los datos de la tarea
        tarea = {
            "codigo": codigo,
            "hora": hora,
            "texto": texto.strip()
        }

        # Añadimos la tarea a la lista de tareas pendientes
        estado.tareas.append(tarea)

        # Guardamos los cambios en el archivo JSON
        try:
            guardarDatos(estado.tareas, estado.contador)
        except (OSError, UnicodeError) as error:
            # Deshacemos la creación si el cambio no se ha guardado
            estado.tareas.pop()
            estado.contador -= 1
            print(f"Error al guardar datos.json: {error}")
            return respuestaError("No se pudo guardar la tarea")

        # Comprobamos que las tareas se almacenan correctamente
        if modoDebug:

            # Salida original sin formatear
            # print("Tareas pendientes:", estado.tareas)

            # Salida formateada
            print("\n--- TAREAS PENDIENTES ---")
            print(json.dumps(estado.tareas, indent=4, ensure_ascii=False))

        # Creamos un diccionario de respuesta
        respuesta = {
            "estado": "ok",
            "codigo": codigo,
            "mensaje": "Tarea publicada con éxito"
        }

    # Comprobamos si la acción consiste en completar una tarea
    elif peticion["accion"] == "completada":

        # Obtenemos el código recibido
        codigo = peticion.get("codigo")
        if not isinstance(codigo, str) or not codigo.strip():
            return respuestaError("Debes indicar un código de tarea válido")

        codigo = codigo.strip().upper()

        try:
            codigo.encode("utf-8")
        except UnicodeError:
            return respuestaError("Código de tarea no válido")

        if modoDebug:
            print("Código de tarea:", codigo)

        # Recorremos la lista de tareas pendientes
        for tarea in estado.tareas:

            # Comprobamos si coincide el código
            if tarea["codigo"] == codigo:

                # Guardamos la posición para poder restaurarla si falla el guardado
                posicion = estado.tareas.index(tarea)

                # Eliminamos la tarea de la lista
                estado.tareas.remove(tarea)

                # Guardamos los cambios en el archivo JSON
                try:
                    guardarDatos(estado.tareas, estado.contador)
                except (OSError, UnicodeError) as error:
                    # Restauramos la tarea en su posición original
                    estado.tareas.insert(posicion, tarea)
                    print(f"Error al guardar datos.json: {error}")
                    return respuestaError("No se pudo eliminar la tarea")

                if modoDebug:

                    # Salida original sin formatear
                    # print("Tareas pendientes:", estado.tareas)

                    # Salida formateada
                    print("\n--- TAREAS PENDIENTES ---")
                    print(json.dumps(estado.tareas, indent=4, ensure_ascii=False))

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

    # Comprobamos si la acción consiste en consultar las tareas pendientes
    elif peticion["accion"] == "listar":

        # Página solicitada por el cliente (por defecto, la primera)
        pagina = peticion.get("pagina", 1)

        if type(pagina) is not int or pagina < 1:
            return respuestaError("Número de página no válido")

        # Calculamos el número de páginas sin modificar las tareas
        total = len(estado.tareas)
        paginas = max(1, (total + tareasPorPagina - 1) // tareasPorPagina)

        # Si se han completado tareas desde la última consulta,
        # ajustamos la página solicitada a la última disponible
        pagina = min(pagina, paginas)

        inicio = (pagina - 1) * tareasPorPagina
        fin = inicio + tareasPorPagina

        resumen = []

        for tarea in estado.tareas[inicio:fin]:

            # Eliminamos saltos de línea y caracteres de control del resumen
            texto = "".join(c if c.isprintable() else " " for c in tarea["texto"])
            texto = " ".join(texto.split())

            # Acortamos la descripción solo para mostrarla en el cliente
            if len(texto) > 48:
                texto = texto[:47] + "…"

            resumen.append({
                "codigo": tarea["codigo"],
                "hora": tarea["hora"][:8],
                "texto": texto
            })

        # La consulta no modifica el contador ni escribe en datos.json
        respuesta = {
            "estado": "ok",
            "mensaje": "Tareas pendientes consultadas correctamente",
            "total": total,
            "pagina": pagina,
            "paginas": paginas,
            "tareas": resumen
        }

    else:

        # Respuesta para las acciones no reconocidas
        respuesta = {
            "estado": "error",
            "mensaje": "Acción no reconocida"
        }

    return respuesta
