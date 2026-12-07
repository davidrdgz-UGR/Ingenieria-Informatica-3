import os

from config import (
    modoDebug,
    puertoServidor,
    maxEventos
)




# Función para mostrar las conexiones actualmente abiertas
def mostrarConexiones(estado):

    print("\n" + "=" * 92)
    print("CONEXIONES ACTIVAS".center(92))
    print("=" * 92)

    print(f"{'Cliente':<10} | {'IP y puerto de origen':<23} | {'Desde':<8} | Última acción")
    print("-" * 92)

    if not estado.conexionesActivas:
        print("No hay clientes conectados.")

    else:

        for idConexion, datosConexion in estado.conexionesActivas.items():

            print(
                f"{idConexion:<10} | "
                f"{datosConexion['direccion']:<23} | "
                f"{datosConexion['hora']:<8} | "
                f"{datosConexion['ultimaAccion']}"
            )

    print("-" * 92)
    print(f"Total de conexiones activas: {len(estado.conexionesActivas)}")
    print("=" * 92)


# Función para volver a mostrar las acciones registradas en cada actualización
def mostrarHistorial(estado):

    print("\n" + "=" * 92)
    print(f"HISTORIAL DE CONEXIONES Y ACCIONES (últimos {maxEventos} eventos)".center(92))
    print("=" * 92)

    if not estado.historialConexiones:
        print("Todavía no hay actividad.")

    else:

        for evento in estado.historialConexiones:
            if evento['accion'] != 'listar':
                print(
                    f"{evento['hora']} | {evento['id']:<7} | "
                    f"{evento['direccion']:<21} | "
                    f"{evento['accion']}: {evento['detalle']}"
                )

    print("=" * 92)


# Función para mostrar el tablero de tareas pendientes
def mostrarTablero(estado):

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
    if not estado.tareas:
        print("No hay tareas pendientes.")

    else:

        # Mostramos todas las tareas almacenadas
        for tarea in estado.tareas:

            print(
                f"{tarea['codigo']:<10} | "
                f"{tarea['hora']:<12} | "
                f"{tarea['texto']}"
            )

    print("-" * 70)
    print(f"Total de tareas pendientes: {len(estado.tareas)}")
    print("=" * 70)
    # Volvemos a dibujar también los registros que no deben desaparecer
    mostrarConexiones(estado)
    mostrarHistorial(estado)

    if estado.detenerServidor.is_set():
        print("\nServidor detenido.", flush=True)
    else:
        print("\nEsperando conexiones y peticiones...", flush=True)

