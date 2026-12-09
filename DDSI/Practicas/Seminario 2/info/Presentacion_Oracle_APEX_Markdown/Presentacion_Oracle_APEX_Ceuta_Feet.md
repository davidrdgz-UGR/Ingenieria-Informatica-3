# Seminario 2 · Oracle APEX — Aplicación Ceuta Feet

**Diseño y Desarrollo de Sistemas de Información** · Grado en Ingeniería Informática (UGR) · Curso 2026-2027
Presentación en clase · 9 de diciembre de 2026 · Oracle APEX 26.1.6

Hemos construido en Oracle APEX una aplicación web para el gimnasio **Ceuta Feet** que da de alta socios, empleados y actividades y registra pagos en la base de datos. Antes hicimos una prueba con un conjunto de datos de ejemplo para aprender a usar la herramienta.

| Parte | Contenido |
| --- | --- |
| **1. Tutorial de prueba** | App generada a partir del ejemplo *Project and Tasks* (resumen) |
| **2. Aplicación Ceuta Feet** | Esquema SQL, cinco páginas, registro de pagos con PL/SQL, problemas resueltos |

---

## Parte 1 · Tutorial de prueba: *Project and Tasks*

**Objetivo:** ver cómo APEX convierte una tabla en una aplicación con informe y formulario sin escribir código.

### 1. Cargar los datos de ejemplo

En **App Builder → Create App From a File → Copy and Paste** elegimos el ejemplo **Project and Tasks**. APEX crea la tabla y la usa como origen de datos de la aplicación ([guía de Oracle](https://docs.oracle.com/en/database/oracle/apex/24.2/htmdb/oracle-apex-app-builder-users-guide.pdf#page=227)).

![Selección del conjunto de ejemplo Project and Tasks](img/t1_load_data.png)

### 2. Crear la aplicación con el asistente

La llamamos **Prueba1 S2 Tutorial Tareas**, con apariencia **Iris, Menú lateral**. El asistente propone solo las páginas: panel de control, búsqueda por facetas, informe interactivo con formulario y calendario.

![Asistente con el nombre, la apariencia y las páginas generadas](img/t2_asistente.png)

### 3. Ejecutar y editar un registro

Con **Ejecutar Aplicación** abrimos el informe, pulsamos el lápiz de una tarea, cambiamos su nombre y la guardamos con **Aplicar Cambios**. El cambio queda guardado en la tabla.

![Edición de una tarea desde el informe interactivo](img/t3_editar_tarea.png)

**Qué nos llevamos para la práctica:** la pareja *informe interactivo + formulario* sirve para cualquier tabla. Es lo que usamos después para el alta de socios.

---

## Parte 2 · Aplicación Ceuta Feet

### 2.1 Visión general

La aplicación **S2-APP-CEUTAFEET** (aplicación 12999) tiene estas páginas, todas accesibles desde el menú lateral:

| Pág. | Nombre | Tipo de página | Tabla | Para qué sirve |
| --- | --- | --- | --- | --- |
| 1 | Inicio | Inicio | — | Portada de la aplicación |
| 2 | Alta Socio | Informe interactivo | `SOCIO` | Listar, buscar y abrir socios |
| 3 | Alta de Socio – Formulario | Formulario DML (modal) | `SOCIO` | Crear y editar un socio |
| 14 | Registrar_Pago | Página en blanco + PL/SQL | `PAGO` | Registrar el pago de un socio |
| 15 | Añadir Actividad | Formulario | `ACTIVIDAD` | Dar de alta una actividad |
| 16 | Alta Empleado | Formulario | `EMPLEADO` | Dar de alta un empleado |

![Páginas de la aplicación en App Builder](img/a03_paginas_app.png)

Las páginas 2, 3, 15 y 16 las genera el asistente de APEX. La página 14 la construimos a mano para controlar qué se inserta.

### 2.2 Preparar la base de datos

En **Taller SQL → Archivos de Comandos SQL** cargamos y ejecutamos el script **BBDD - CEUTA FEET** (y su versión corregida **v2**). El script crea las tablas del sistema y carga datos de ejemplo.

![Scripts del esquema en el Taller SQL](img/a01_scripts_sql.png)

En el **Explorador de objetos** comprobamos que existen las tablas `ACTIVIDAD`, `EMPLEADO`, `EQUIPAMIENTO`, `INCIDENCIA`, `INSTALACION`, `PAGO`, `RECURSO`, `RESERVA`, `SOCIO` y `TARIFA`. La captura muestra `PAGO`, la tabla de la página que programamos a mano: `ID_PAGO` se genera solo (IDENTITY), `FECHA` toma `SYSDATE` y `ESTADO` vale `'PAGADO'` por defecto.

![Tablas del esquema y columnas de PAGO](img/a02_tablas_pago.png)

### 2.3 Alta de socios (informe + formulario)

En **Crear Página → Informe interactivo**, nombre **Alta Socio**, origen **Base de datos local → Tabla → `SOCIO`**, y activamos **Incluir página de formulario**. APEX genera dos páginas enlazadas: el listado y un formulario modal que identifica la fila por `ID_SOCIO` ([informes](https://docs.oracle.com/en/database/oracle/apex/26.1/htmdb/creating-report-create-page-wizard.html) · [formularios](https://docs.oracle.com/en/database/oracle/apex/24.2/htmdb/creating-a-form.html)).

Para la demo pulsamos **Crear**, rellenamos DNI, nombre, apellidos, fechas, contacto y estado **ACTIVO**, y guardamos. Las marcas rojas indican los campos obligatorios (columnas `NOT NULL`).

![Formulario modal de alta de socio](img/a04_form_socio.png)

Al cerrar el formulario, el informe se refresca y aparece el nuevo socio.

![Listado de socios después del alta](img/a05_listado_socios.png)

### 2.4 Alta de empleados y actividades

Creamos dos páginas de tipo **Formulario** ([asistente de páginas](https://docs.oracle.com/en/database/oracle/apex/26.2/htmdb/page-types-create-page-wizard.html)):

- **Alta Empleado** sobre `EMPLEADO`: DNI, nombre, correo, teléfono, puesto, estado, y selectores de fecha para la contratación y la baja.
- **Añadir Actividad** sobre `ACTIVIDAD`: nombre, plazas y horario, más dos listas desplegables para el monitor y la instalación. Las listas salen de las claves ajenas hacia `EMPLEADO` e `INSTALACION`, así que solo se pueden elegir valores que existen.

![Formulario Alta Empleado](img/a06_form_empleado.png)

![Formulario Añadir Actividad con los desplegables de monitor e instalación](img/a07_form_actividad.png)

Después de guardar, en **Explorador de objetos → Datos** vemos las filas nuevas: el empleado *Juan* (ID 41) y la actividad *Zumba* (ID 21), junto a los datos de ejemplo del script.

![Filas de la tabla EMPLEADO](img/a08_datos_empleado.png)

![Filas de la tabla ACTIVIDAD](img/a09_datos_actividad.png)

### 2.5 Registro de pagos (página programada a mano)

Esta es la parte con más trabajo propio. En lugar de un formulario automático, la página tiene sus propios campos y un proceso PL/SQL que hace el `INSERT`.

**Paso 1 · Crear la página.** **Crear Página → Página en blanco**, número 14, nombre **Registrar_Pago**, modo normal, con nueva entrada en el menú lateral.

![Creación de la página en blanco Registrar_Pago](img/a10_pagina_blanco.png)

**Paso 2 · Añadir los campos en Page Designer.** Cada campo es un *page item* con nombre `P14_...`:

| Item | Tipo | Configuración |
| --- | --- | --- |
| `P14_ID_SOCIO` | Select List | Lista SQL sobre `SOCIO`, devuelve `ID_SOCIO` |
| `P14_ID_TARIFA` | Select List | Lista SQL sobre `TARIFA`, solo tarifas con `ESTADO = 'ACTIVA'` |
| `P14_IMPORTE` | Number Field | Valor mínimo 0,01; teclado decimal |
| `P14_FECHA_PAGO` | Date Picker | Formato `DD/MM/YYYY`; si se deja vacío se usa la fecha actual |
| `P14_METODO_PAGO` | Select List | Valores fijos: Efectivo, Tarjeta, Transferencia |

![Page Designer de Registrar_Pago con la lista de items](img/a11_page_designer.png)

Las dos listas desplegables se rellenan con una consulta que devuelve el texto que ve el usuario y el identificador que se guarda:

```sql
-- P14_ID_SOCIO
SELECT 'Socio ' || ID_SOCIO AS DISPLAY_VALUE,
       ID_SOCIO              AS RETURN_VALUE
FROM   SOCIO
ORDER  BY ID_SOCIO;

-- P14_ID_TARIFA
SELECT NOMBRE    AS DISPLAY_VALUE,
       ID_TARIFA AS RETURN_VALUE
FROM   TARIFA
WHERE  ESTADO = 'ACTIVA'
ORDER  BY NOMBRE;
```

![Propiedades de los items Socio, Tarifa, Importe y Fecha Pago](img/a12_items_pago.png)

El método de pago usa **Static Values**: el usuario ve *Efectivo* y en la base de datos se guarda `EFECTIVO`.

![Valores fijos del método de pago](img/a13_valores_metodo.png)

**Paso 3 · Botón y proceso.** Añadimos el botón `BTN_REGISTRAR` ("Registrar Pago") y el proceso **PROCESO_REGISTRAR_PAGO** (tipo *Execute Code*, PL/SQL). Su condición de servidor es *When Button Pressed = BTN_REGISTRAR*, así que solo se ejecuta al pulsar ese botón. El código inserta una fila en `PAGO` con los valores de la página:

```sql
BEGIN
    INSERT INTO PAGO (
        IMPORTE, FECHA, METODO_PAGO, CONCEPTO, ID_SOCIO, ID_TARIFA
    ) VALUES (
        :P14_IMPORTE,
        NVL(:P14_FECHA_PAGO, SYSDATE),
        ...   -- método, concepto, socio y tarifa desde los items de la página
    );
END;
```

`ID_PAGO` y `ESTADO` no aparecen en el `INSERT` porque los rellena la propia tabla (IDENTITY y valor por defecto `'PAGADO'`).

![Proceso PL/SQL, condición del botón y propiedades del botón](img/a14_boton_proceso.png)

### 2.6 Problemas encontrados y cómo los resolvimos

**1 · La lista de tarifas no devolvía nada.** La primera consulta filtraba por `ACTIVA = 'S'`, pero en la tabla la columna se llama `ESTADO` y vale `'ACTIVA'`. Lo vimos en las columnas de `TARIFA` y cambiamos el filtro a `WHERE ESTADO = 'ACTIVA'`.

![Consulta inicial errónea y columnas reales de TARIFA](img/a15_error_tarifa.png)

**2 · Errores al guardar el proceso.** APEX comprueba el PL/SQL al guardar y nos mostró dos errores:

- `PLS-00201: identifier 'REGISTRAR_PAGO' must be declared`: el código llamaba a un procedimiento `REGISTRAR_PAGO` que no existe en el esquema. Lo sustituimos por un `INSERT INTO PAGO` directo.
- `ORA-00904: "REFERENCIA": invalid identifier`: intentábamos insertar en una columna `REFERENCIA` que `PAGO` no tiene. La quitamos tras revisar las columnas en el Explorador de objetos.

![Errores de compilación del proceso PL/SQL](img/a16_errores_proceso.png)

**Lección:** antes de escribir SQL o PL/SQL en APEX, hay que mirar los nombres reales de las columnas en el Explorador de objetos.

### 2.7 Conceptos del Seminario 2 en nuestra aplicación

| Concepto | Dónde aparece |
| --- | --- |
| Arquitectura de tres capas | Navegador (presentación), servidor web ORDS (aplicación) y base de datos Oracle con el motor APEX (datos) |
| Front-End: HTML, CSS, JavaScript | APEX genera las páginas con su tema; los diálogos modales y los selectores de fecha funcionan con JavaScript |
| AJAX | El informe interactivo busca, ordena y se refresca sin recargar la página |
| Back-End y lógica de negocio | Proceso PL/SQL de pagos, condición del botón, restricciones y valores por defecto de las tablas |
| Server-side scripting | El motor APEX genera el HTML de cada página en el servidor |
| Web Framework (WAF) y MVC | Tablas = Modelo; páginas e informes = Vista; procesos y condiciones = Controlador |

### 2.8 Mejoras pendientes

- Quitar la entrada **Alta Socio** duplicada del menú lateral.
- Eliminar los items `P14_REFERENCIA` y `P14_NEW`, que ya no se usan en el proceso.
- Mostrar un mensaje de confirmación tras registrar el pago y cambiar los campos de estado de texto libre a listas desplegables.
