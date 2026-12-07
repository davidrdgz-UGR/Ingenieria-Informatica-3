from socket import *
from datetime import datetime
from threading import Thread, Lock, Event
from collections import deque
# from func import mostrarTablero

import json
import os

# Activar o desactivar las salidas de depuración  / añadido en func.py
modoDebug = False

# Bloqueo para proteger la lista de tareas, el contador y datos.json
# También protege las conexiones activas y el historial de actividad
bloqueoDatos = Lock()

# Evento que indica que el servidor se está cerrando
detenerServidor = Event()

# Límite de cada mensaje JSON (incluido el salto de línea): 64 KiB
maxMensaje = 64 * 1024

# Número máximo de tareas que se muestran en cada página del cliente
tareasPorPagina = 10

# Registro de conexiones activas, identificado por un código de sesión
conexionesActivas = {}
contadorConexiones = 1

# Conservamos los últimos 30 eventos aunque se limpie la terminal
# El historial se mantiene en memoria mientras el servidor está en ejecución
maxEventos = 30
historialConexiones = deque(maxlen=maxEventos)

# Puerto de escucha del servidor
puertoServidor = 9999
# print(puertoServidor , "\n");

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


# Función auxiliar para mostrar texto en una sola línea del historial
def resumirTexto(valor, limite=60):

    # Evitamos que los saltos de línea o caracteres de control alteren la terminal
    texto = "".join(c if c.isprintable() else " " for c in str(valor))
    texto = " ".join(texto.split())

    if len(texto) > limite:
        texto = texto[:limite - 1] + "…"

    return texto


# Registramos la actividad de cada conexión con bloqueoDatos adquirido
def registrarEvento(idConexion, IPCliente, accion, detalle):

    hora = datetime.now().strftime("%H:%M:%S")
    direccion = f"{IPCliente[0]}:{IPCliente[1]}"
    accion = resumirTexto(accion, 30)
    detalle = resumirTexto(detalle)

    historialConexiones.append({
        "hora": hora,
        "id": idConexion,
        "direccion": direccion,
        "accion": accion,
        "detalle": detalle
    })

    # Actualizamos también la última acción del cliente si sigue conectado
    if idConexion in conexionesActivas:
        conexionesActivas[idConexion]["ultimaAccion"] = accion


# Registramos el resultado de una petición ya procesada
def registrarPeticion(idConexion, IPCliente, peticion, respuesta):

    accion = peticion.get("accion") if isinstance(peticion, dict) else None

    if accion == "listar" and respuesta["estado"] == "ok":
        return

    if not isinstance(accion, str) or not accion:
        accion = "Petición inválida"

    estado = "OK" if respuesta["estado"] == "ok" else "ERROR"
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

    registrarEvento(idConexion, IPCliente, f"{accion} [{estado}]", detalle)


# Función para mostrar las conexiones actualmente abiertas
def mostrarConexiones():

    print("\n" + "=" * 92)
    print("CONEXIONES ACTIVAS".center(92))
    print("=" * 92)

    print(f"{'Cliente':<10} | {'IP y puerto de origen':<23} | {'Desde':<8} | Última acción")
    print("-" * 92)

    if not conexionesActivas:
        print("No hay clientes conectados.")

    else:

        for idConexion, datosConexion in conexionesActivas.items():

            print(
                f"{idConexion:<10} | "
                f"{datosConexion['direccion']:<23} | "
                f"{datosConexion['hora']:<8} | "
                f"{datosConexion['ultimaAccion']}"
            )

    print("-" * 92)
    print(f"Total de conexiones activas: {len(conexionesActivas)}")
    print("=" * 92)


# Función para volver a mostrar las acciones registradas en cada actualización
def mostrarHistorial():

    print("\n" + "=" * 92)
    print(f"HISTORIAL DE CONEXIONES Y ACCIONES (últimos {maxEventos} eventos)".center(92))
    print("=" * 92)

    if not historialConexiones:
        print("Todavía no hay actividad.")

    else:

        for evento in historialConexiones:
            if evento['accion'] != 'listar':
                print(
                    f"{evento['hora']} | {evento['id']:<7} | "
                    f"{evento['direccion']:<21} | "
                    f"{evento['accion']}: {evento['detalle']}"
                )

    print("=" * 92)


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
    # Volvemos a dibujar también los registros que no deben desaparecer
    mostrarConexiones()
    mostrarHistorial()

    if detenerServidor.is_set():
        print("\nServidor detenido.", flush=True)
    else:
        print("\nEsperando conexiones y peticiones...", flush=True)




# Lista de tareas pendientes
#tareas = []

# Contador para generar códigos únicos
#contador = 1

# Función auxiliar para crear una respuesta de error
def respuestaError(mensaje):
    return {"estado": "error", "mensaje": mensaje}


# Procesamos la petición mientras el hilo tiene adquirido bloqueoDatos
def procesarPeticion(peticion):

    # El contador se comparte entre todos los hilos del servidor
    global contador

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
        codigo = f"T-{contador:03d}"
        contador += 1

        # Obtenemos la hora de entrada
        hora = datetime.now().strftime("%H:%M:%S")

        # Creamos un diccionario con los datos de la tarea
        tarea = {
            "codigo": codigo,
            "hora": hora,
            "texto": texto.strip()
        }

        # Añadimos la tarea a la lista de tareas pendientes
        tareas.append(tarea)

        # Guardamos los cambios en el archivo JSON
        try:
            guardarDatos()
        except (OSError, UnicodeError) as error:
            # Deshacemos la creación si el cambio no se ha guardado
            tareas.pop()
            contador -= 1
            print(f"Error al guardar datos.json: {error}")
            return respuestaError("No se pudo guardar la tarea")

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
        for tarea in tareas:

            # Comprobamos si coincide el código
            if tarea["codigo"] == codigo:

                # Guardamos la posición para poder restaurarla si falla el guardado
                posicion = tareas.index(tarea)

                # Eliminamos la tarea de la lista
                tareas.remove(tarea)

                # Guardamos los cambios en el archivo JSON
                try:
                    guardarDatos()
                except (OSError, UnicodeError) as error:
                    # Restauramos la tarea en su posición original
                    tareas.insert(posicion, tarea)
                    print(f"Error al guardar datos.json: {error}")
                    return respuestaError("No se pudo eliminar la tarea")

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

    # Comprobamos si la acción consiste en consultar las tareas pendientes
    elif peticion["accion"] == "listar":

        # Página solicitada por el cliente (por defecto, la primera)
        pagina = peticion.get("pagina", 1)

        if type(pagina) is not int or pagina < 1:
            return respuestaError("Número de página no válido")

        # Calculamos el número de páginas sin modificar las tareas
        total = len(tareas)
        paginas = max(1, (total + tareasPorPagina - 1) // tareasPorPagina)

        # Si se han completado tareas desde la última consulta,
        # ajustamos la página solicitada a la última disponible
        pagina = min(pagina, paginas)

        inicio = (pagina - 1) * tareasPorPagina
        fin = inicio + tareasPorPagina

        resumen = []

        for tarea in tareas[inicio:fin]:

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


# Enviamos una respuesta JSON delimitada por un salto de línea
def enviarRespuesta(conexion, respuesta):
    conexion.sendall((json.dumps(respuesta) + "\n").encode("utf-8"))


# Función que atiende a un cliente en su propio hilo
def atenderCliente(conexion, IPCliente):

    global contadorConexiones

    idConexion = None

    try:

        # Asignamos un identificador distinto a cada sesión TCP
        with bloqueoDatos:

            idConexion = f"C-{contadorConexiones:03d}"
            contadorConexiones += 1

            conexionesActivas[idConexion] = {
                "direccion": f"{IPCliente[0]}:{IPCliente[1]}",
                "hora": datetime.now().strftime("%H:%M:%S"),
                "ultimaAccion": "Conexión abierta"
            }

            registrarEvento(idConexion, IPCliente, "Conexión abierta", "Cliente conectado")

            if modoDebug:

                print("\n" + "=" * 60)
                print("NUEVA CONEXIÓN")
                print("=" * 60)

                print("Cliente conectado:", IPCliente)
                print(f"Dirección IP: {IPCliente[0]}")
                print(f"Puerto de origen: {IPCliente[1]}")
                print(f"Identificador: {idConexion}")

            # Refrescamos el tablero nada más aceptar una conexión
            if not detenerServidor.is_set():
                mostrarTablero()

        with conexion:
            with conexion.makefile("rb") as entrada:

                # Mantenemos la conexión con el cliente
                while not detenerServidor.is_set():

                    # Recibimos un mensaje JSON completo
                    mensaje = entrada.readline(maxMensaje + 1)

                    # Comprobamos si el cliente ha cerrado la conexión
                    if not mensaje or detenerServidor.is_set():
                        break

                    # Limitamos el tamaño para evitar lecturas excesivas
                    if len(mensaje) > maxMensaje:

                        with bloqueoDatos:
                            registrarEvento(idConexion, IPCliente, "Petición inválida [ERROR]", "Mensaje demasiado grande")
                            if not detenerServidor.is_set():
                                mostrarTablero()

                        enviarRespuesta(conexion, respuestaError("Mensaje demasiado grande"))
                        break

                    # Comprobamos que el mensaje está completo
                    if not mensaje.endswith(b"\n"):

                        with bloqueoDatos:
                            registrarEvento(idConexion, IPCliente, "Petición inválida [ERROR]", "Mensaje incompleto")
                            if not detenerServidor.is_set():
                                mostrarTablero()

                        break

                    # Convertimos el mensaje JSON en un diccionario
                    try:
                        peticion = json.loads(mensaje.decode("utf-8"))
                    except (ValueError, RecursionError):
                        # Un JSON inválido no debe interrumpir la sesión
                        with bloqueoDatos:
                            registrarEvento(idConexion, IPCliente, "Petición inválida [ERROR]", "Mensaje JSON incorrecto")
                            if not detenerServidor.is_set():
                                mostrarTablero()

                        enviarRespuesta(conexion, respuestaError("Mensaje JSON incorrecto"))
                        continue

                    # Solo un hilo puede modificar o mostrar los datos cada vez
                    with bloqueoDatos:

                        # No iniciamos nuevas operaciones durante el cierre
                        if detenerServidor.is_set():
                            break

                        if modoDebug:

                            # Salida formateada
                            print("\n--- PETICIÓN RECIBIDA ---")
                            print(json.dumps(peticion, indent=4, ensure_ascii=False).encode("utf-8", errors="backslashreplace").decode("utf-8"))

                            # Salida original sin formatear
                            # print("Petición recibida:", peticion)

                            if isinstance(peticion, dict):
                                print("\nAcción:", repr(peticion.get("accion")))

                        respuesta = procesarPeticion(peticion)

                        if modoDebug:

                            # Salida de la respuesta sin formatear
                            # print("Respuesta enviada:", respuesta)

                            # Salida de la respuesta formateada
                            print("\n--- RESPUESTA AL CLIENTE ---")
                            print(json.dumps(respuesta, indent=4, ensure_ascii=False))

                        # Las consultas no modifican el tablero de tareas,
                        # pero sí forman parte del historial de actividad
                        registrarPeticion(idConexion, IPCliente, peticion, respuesta)

                        # Ahora refrescamos el tablero incluso si la operación falla
                        mostrarTablero()

                    # No mantenemos el bloqueo durante el envío por la red
                    # Convertimos la respuesta a JSON y la enviamos
                    enviarRespuesta(conexion, respuesta)

    except OSError as error:

        # Una desconexión inesperada solo afecta al hilo de ese cliente
        if not detenerServidor.is_set():
            with bloqueoDatos:
                if modoDebug:
                    print(f"\nError de conexión con {IPCliente}: {error}")

                if idConexion is not None:
                    registrarEvento(idConexion, IPCliente, "Conexión [ERROR]", error)
                    mostrarTablero()

    finally:

        # Garantizamos el cierre de la conexión
        conexion.close()

        # Retiramos la conexión de la lista activa, pero no de su historial
        with bloqueoDatos:

            if idConexion is not None:

                registrarEvento(idConexion, IPCliente, "Conexión cerrada", "Cliente desconectado")
                conexionesActivas.pop(idConexion, None)

            if modoDebug:
                print("\nConexión finalizada")
                print("=" * 60)

            if not detenerServidor.is_set():
                mostrarTablero()


# Inicio y cierre controlado del servidor
def iniciarServidor():

    global tareas, contador

    # Guardamos únicamente los hilos y conexiones activos
    clientes = []
    socketServidor = None
    conexionPendiente = None
    tableroInicializado = False

    try:

        # Recuperamos los datos almacenados
        tareas, contador = cargarDatos()

        # Creamos el archivo si todavía no existe
        if not os.path.exists(rutaDatos):
            guardarDatos()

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
        socketServidor.listen(5)

        # Permite comprobar periódicamente la interrupción de teclado
        socketServidor.settimeout(0.5)
        # print(f"Socket - Escucha {socketServidor}")


        if modoDebug:
            print("=" * 60)
            print("SERVIDOR TCP - TABLERO DE TAREAS - MODO DEBUG ")
            print(f"Puerto de escucha: {puertoServidor}")
            print("Servidor TCP listo para recibir conexiones")
            print("=" * 60)

        # Mostramos el tablero al iniciar el servidor
        mostrarTablero()
        tableroInicializado = True

        # Bucle principal: aceptamos conexiones sin esperar a que termine cada cliente
        while not detenerServidor.is_set():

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
            hilo = Thread(target=atenderCliente, args=(conexion, IPCliente))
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
        detenerServidor.set()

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
            with bloqueoDatos:
                mostrarTablero()

        print("Servidor cerrado correctamente.")


if __name__ == "__main__":
    iniciarServidor()
