# Seminario 2 de DDSI · Oracle APEX

## Prueba inicial · Project and Tasks

Esta prueba nos sirve para ver cómo Oracle APEX pasa de una tabla de datos a una aplicación con páginas para consultar y editar registros.

### Cargar los datos de ejemplo

En **App Builder**, elegimos **Create App From a File**. En la pantalla **Load Data**, abrimos **Copy and Paste** y seleccionamos **Project and Tasks**. Al cargar el ejemplo, APEX crea la tabla que usaremos como origen de datos. [Guía de Oracle sobre la creación de aplicaciones a partir de datos](https://docs.oracle.com/en/database/oracle/apex/24.2/htmdb/oracle-apex-app-builder-users-guide.pdf#page=227)

![Selección de Project and Tasks como conjunto de ejemplo](caps/tutorial/cap2.png)

### Configurar y crear la aplicación

Ponemos el nombre **Prueba1 S2 Tutorial Tareas** y elegimos la apariencia **Iris, Menú lateral**. Antes de pulsar **Crear Aplicación**, revisamos las páginas propuestas por el asistente. El informe interactivo permite consultar las tareas y abrir su formulario, mientras que el calendario las sitúa por fecha.

![Configuración de la apariencia y las páginas en el asistente](caps/tutorial/cap3.png)

### Ejecutar y probar el formulario

Desde **App Builder**, pulsamos **Ejecutar Aplicación** y abrimos el informe. Elegimos una tarea con el icono de edición, cambiamos su nombre y pulsamos **Aplicar Cambios**. Esta combinación de informe y formulario es la que usaremos después para el alta de socios de **Ceuta Feet**.

![Edición de una tarea desde el informe interactivo](caps/tutorial/cap6.png)

---

## Aplicación de la práctica · Ceuta Feet

En esta práctica vamos a crear una aplicación de gestión para el gimnasio **Ceuta Feet** en Oracle APEX. Prepararemos la base de datos, configuraremos las páginas de alta y veremos cómo enviar un pago a la base de datos desde un formulario personalizado.

### 1. Preparar el esquema en Taller SQL

Creamos **S2-APP-CEUTAFEET** en **App Builder**. En **Taller SQL → Archivos de Comandos SQL**, cargamos y ejecutamos el script en el esquema de la aplicación. El script prepara las tablas y carga datos de ejemplo. A partir de esas tablas configuramos el origen de cada página. [Script SQL del seminario](scriptSQL/pruebSQL.sql)

![Scripts de Ceuta Feet en el Taller SQL](caps/APP-CEUTA%20FEET/cap2.png)

### 2. Configurar y probar el alta de socios

En **Crear Página**, seleccionamos **Informe interactivo** y lo llamamos **Alta Socio**. Elegimos **Base de datos local → Tabla → `SOCIO`** y activamos **Incluir página de formulario**. APEX genera el listado y el formulario asociado, que usa `ID_SOCIO` para identificar la fila al editarla. [Guía de Oracle sobre informes](https://docs.oracle.com/en/database/oracle/apex/26.1/htmdb/creating-report-create-page-wizard.html) · [Guía de Oracle sobre formularios](https://docs.oracle.com/en/database/oracle/apex/24.2/htmdb/creating-a-form.html)

Para la demostración, abrimos **Alta Socio → Crear**, rellenamos los datos de prueba y guardamos el socio con estado **ACTIVO**. Al volver al informe, comprobamos que aparece la nueva fila.

![Listado de socios después del alta](caps/APP-CEUTA%20FEET/cap4.png)

### 3. Añadir empleados y actividades

Creamos dos páginas de tipo **Formulario**. En **Alta Empleado**, elegimos `EMPLEADO` como origen y usamos campos de fecha para la contratación y la baja. En **Añadir Actividad**, elegimos `ACTIVIDAD` y configuramos los campos de nombre, plazas y horario. Los desplegables de monitor e instalación usan las relaciones con `EMPLEADO` e `INSTALACION`. [Guía de Oracle sobre el asistente de páginas](https://docs.oracle.com/en/database/oracle/apex/26.2/htmdb/page-types-create-page-wizard.html)

![Formulario de actividad con los desplegables de monitor e instalación](caps/APP-CEUTA%20FEET/Captura%20de%20pantalla%202026-12-09%20173544.png)

En **Taller SQL → Explorador de objetos → Datos**, comprobamos que las filas de ejemplo aparecen en ambas tablas.

![Filas guardadas en la tabla EMPLEADO](caps/APP-CEUTA%20FEET/Captura%20de%20pantalla%202026-12-09%20174612.png)
![Filas guardadas en la tabla ACTIVIDAD](caps/APP-CEUTA%20FEET/Captura%20de%20pantalla%202026-12-09%20174532.png)

### 4. Configurar el registro de pagos

1. En **Crear Página**, elegimos **Página en blanco**, le ponemos el nombre **Registrar_Pago** y activamos su entrada en el menú lateral.

   ![Creación de la página Registrar_Pago y su entrada de menú](caps/APP-CEUTA%20FEET/Captura%20de%20pantalla%202026-12-09%20105017.png)

2. En **Page Designer**, configuramos **Socio** y **Tarifa** como listas SQL que devuelven sus identificadores. Para **Tarifa**, la consulta filtra por `ESTADO = 'ACTIVA'`, tal como está definido en la tabla. El importe es numérico con mínimo de 0,01, la fecha usa el formato `DD/MM/YYYY` y el método ofrece efectivo, tarjeta y transferencia.

   ![Valores fijos para el método de pago](caps/APP-CEUTA%20FEET/Captura%20de%20pantalla%202026-12-09%20154404.png)

3. Añadimos el botón **Registrar Pago** y el proceso **PROCESO_REGISTRAR_PAGO**. El proceso ejecuta un `INSERT INTO PAGO` con los valores de la página y se condiciona a que se pulse ese botón. Al ajustar el código, comprobamos en el Explorador de objetos los nombres de las columnas. La captura muestra la configuración del proceso.

   ![Proceso PL/SQL para insertar el pago](caps/APP-CEUTA%20FEET/Captura%20de%20pantalla%202026-12-09%20154523.png)
