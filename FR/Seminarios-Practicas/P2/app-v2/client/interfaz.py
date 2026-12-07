





# Función para mostrar las tareas pendientes
def mostrarTareasPendientes(respuesta):

    # Recuperamos los datos de la respuesta del servidor
    lista = respuesta["tareas"]
    total = respuesta["total"]
    pagina = respuesta["pagina"]
    paginas = respuesta["paginas"]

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


# Función para mostrar el menú de opciones del cliente
def mostrarMenu(pagina, paginas):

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

    # Solicitamos y devolvemos la opción seleccionada
    return input("Selecciona una opción: ").strip()