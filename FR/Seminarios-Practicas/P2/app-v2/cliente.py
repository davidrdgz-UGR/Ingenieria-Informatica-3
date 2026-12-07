
from socket import *
import json

from client.comunicacion import recibirRespuesta


from client.interfaz import (
    mostrarTareasPendientes,
    mostrarMenu
)

from config import (
    nombreServidor,
    puertoServidor,
    maxMensaje,
    timeoutConexion,
    timeoutRespuesta
)
from client.comunicacion import (
    recibirRespuesta,
    consultarTareas
)



# Creamos un socket TCP utilizando IPv4
socketCliente = None
conectado = False

#Función principal del cliente TCP
def iniciarCliente():

    try:

        socketCliente = socket(AF_INET, SOCK_STREAM)

        # Limitamos el tiempo de conexión inicial
        socketCliente.settimeout(timeoutConexion)

        # Establecemos la conexión con el servidor
        socketCliente.connect((nombreServidor, puertoServidor))
        # print(f"SocketCliente -> Servidor {socketCliente}");

        conectado = True

        # Tiempo máximo de espera de una respuesta del servidor
        socketCliente.settimeout(timeoutRespuesta)

        print("Conectado al servidor TCP")

        # Creamos el flujo de lectura para toda la sesión
        with socketCliente.makefile("rb") as entrada:

            pagina = 1

            # Mantenemos el menú activo hasta que el cliente decida salir
            while True:

                # Consultamos las tareas antes de mostrar el menú
                # Consultamos las tareas al servidor
                respuestaListado = consultarTareas( socketCliente, entrada, pagina )

                # Comprobamos si la consulta ha sido correcta
                if respuestaListado is None:
                    break

                # Mostramos la tabla de tareas pendientes
                pagina, paginas = mostrarTareasPendientes(respuestaListado)

                # Mostramos el menú y obtenemos la opción seleccionada
                opcion = mostrarMenu(pagina, paginas)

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


if __name__ == "__main__":
    iniciarCliente()