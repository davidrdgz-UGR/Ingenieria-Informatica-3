from socket import *
import json

# Dirección IP y puerto del servidor
nombreServidor = "127.0.0.1"
puertoServidor = 9999

# Límite de cada mensaje JSON (igual que en el servidor)
maxMensaje = 64 * 1024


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
            respuesta = json.loads(mensaje.decode("utf-8"))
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


# Función para consultar y mostrar las tareas pendientes del servidor
def mostrarTareasPendientes(socketCliente, entrada, pagina):

    # Creamos la petición de consulta
    peticion = {
        "accion": "listar",
        "pagina": pagina
    }

    # Convertimos el diccionario a JSON y enviamos
    socketCliente.sendall((json.dumps(peticion) + "\n").encode("utf-8"))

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

    print("\n" + "=" * 70)
    print("RESUMEN DE TAREAS PENDIENTES".center(70))
    print("=" * 70)

    # Cabecera de la tabla
    print(f"{'Código':<10} | {'Hora':<8} | Descripción")
    print("-" * 70)

    if not lista:
        print("No hay tareas pendientes.")

    else:

        # Mostramos un resumen por cada tarea recibida
        for tarea in lista:

            print(
                f"{tarea['codigo']:<10} | "
                f"{tarea['hora']:<8} | "
                f"{tarea['texto']}"
            )

    print("-" * 70)
    print(f"Total de tareas pendientes: {total}")
    print(f"Página {pagina} de {paginas}")
    print("=" * 70)

    return pagina, paginas


# Creamos un socket TCP utilizando IPv4
socketCliente = None
conectado = False

try:

    socketCliente = socket(AF_INET, SOCK_STREAM)

    # Limitamos el tiempo de conexión inicial
    socketCliente.settimeout(5)

    # Establecemos la conexión con el servidor
    socketCliente.connect((nombreServidor, puertoServidor))
    # print(f"SocketCliente -> Servidor {socketCliente}");

    conectado = True

    # Tiempo máximo de espera de una respuesta del servidor
    socketCliente.settimeout(15)

    print("Conectado al servidor TCP")

    """ ================ PRUEBA ================= """

    """ # Solicitamos un mensaje al usuario
    mensaje = input("Escribe un mensaje en minusculas: ")

    # Enviamos el mensaje al servidor
    socketCliente.sendall(mensaje.encode())

    # Recibimos la respuesta del servidor
    respuesta = socketCliente.recv(2048).decode()

    print("Recibido:", respuesta)

    # Cerramos la conexión
    socketCliente.close() """


    # Creamos el flujo de lectura para toda la sesión
    with socketCliente.makefile("rb") as entrada:

        pagina = 1

        # Mantenemos el menú activo hasta que el cliente decida salir
        while True:

            # Consultamos las tareas antes de mostrar el menú
            resultado = mostrarTareasPendientes(socketCliente, entrada, pagina)

            if resultado is None:
                break

            pagina, paginas = resultado

            print("\n" + "=" * 45)
            print("MENÚ DE TAREAS".center(45))
            print("=" * 45)

            print("1. Publicar nueva tarea")
            print("2. Completar tarea")
            print("3. Salir")
            print("4. Actualizar listado")

            # Las opciones de navegación solo aparecen cuando son necesarias
            if pagina < paginas:
                print("5. Siguiente página")
            if pagina > 1:
                print("6. Página anterior")

            print("-" * 45)

            opcion = input("Selecciona una opción: ").strip()

            if opcion == "1":

                texto = input("Introduce la nueva tarea: ").strip()

                # Validamos que la tarea no esté vacía
                if not texto:
                    print("\nLa tarea no puede estar vacía")
                    continue

                # Creamos el diccionario con la petición
                peticion = {
                    "accion": "nuevaTarea",
                    "texto": texto
                }

            elif opcion == "2":

                codigo = input("Introduce el código de la tarea: ").strip().upper()

                # Validamos que se haya introducido un código
                if not codigo:
                    print("\nDebes introducir un código de tarea")
                    continue

                # Creamos el diccionario con la petición
                peticion = {
                    "accion": "completada",
                    "codigo": codigo
                }

            elif opcion == "3":

                # Salimos del bucle del menú
                print("\nDesconectando del servidor...")
                break

            elif opcion == "4":

                # Volvemos al inicio del bucle para consultar el listado actualizado
                continue

            elif opcion == "5" and pagina < paginas:

                # Consultamos la siguiente página
                pagina += 1
                continue

            elif opcion == "6" and pagina > 1:

                # Consultamos la página anterior
                pagina -= 1
                continue

            else:

                # Volvemos al menú si la opción no es válida
                print("\nOpción no válida")
                continue

            # Convertimos el diccionario a JSON y enviamos
            datos = (json.dumps(peticion) + "\n").encode("utf-8")

            if len(datos) > maxMensaje:
                print("\nLa petición es demasiado grande")
                continue

            socketCliente.sendall(datos)

            # Recibimos la respuesta del servidor utilizando la función auxiliar
            respuesta = recibirRespuesta(entrada)

            if respuesta is None:
                break

            # Comprobamos si la operación se ha realizado correctamente
            if respuesta["estado"] == "ok":

                if peticion["accion"] == "nuevaTarea":

                    if not isinstance(respuesta.get("codigo"), str):
                        print("\nLa respuesta no contiene el código de tarea")
                        break

                    # Mostramos el mensaje y el código asignado
                    print(f"\n{respuesta['mensaje']}. Tu código de tarea es: {respuesta['codigo']}")

                elif peticion["accion"] == "completada":

                    # Mostramos el mensaje de confirmación
                    print("\n" + respuesta["mensaje"])

            else:

                # Mostramos el mensaje de error del servidor
                print("\n" + respuesta["mensaje"])


except ConnectionRefusedError:
    print("\nNo se puede conectar. Comprueba que el servidor está iniciado y el puerto es correcto.")

except timeout:
    if conectado:
        print("\nSe ha superado el tiempo de espera del servidor. Comprueba el tablero antes de repetir la operación.")
    else:
        print("\nSe ha superado el tiempo de espera al conectar.")

except (ConnectionResetError, BrokenPipeError):
    print("\nLa conexión con el servidor se ha interrumpido.")

except OSError as error:
    print(f"\nError de comunicación: {error}")

except KeyboardInterrupt:
    print("\nDesconectando por interrupción de teclado...")

except EOFError:
    print("\nEntrada de teclado finalizada.")

finally:

    # Cerramos la conexión aunque se haya producido un error
    if socketCliente is not None:
        socketCliente.close()

    if conectado:
        print("Conexión cerrada correctamente")
