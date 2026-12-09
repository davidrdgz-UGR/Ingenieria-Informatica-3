# Seminario 2 · Gestión del gimnasio Ceuta Feet

Aplicación local de demostración con los cuatro subsistemas de [Práctica 1 y 2 - DDSI](../../P2/info/PDF%20-%20MD/Pr%C3%A1ctica%201%20y%202%20-%20DDSI.pdf). La interfaz está pensada para el empleado del gimnasio.

## Ejecutar en local

Con **Node.js 22.13 o posterior** y npm, abre una terminal en la carpeta `web` y ejecuta:

```powershell
npm.cmd ci
npm.cmd start
```

En Linux, macOS o el Símbolo del sistema de Windows puedes usar `npm` en ambos comandos. Abre <http://127.0.0.1:3000>. Para detener el servidor, pulsa Ctrl+C. Puedes configurar el puerto con la variable `PORT`. Algunas versiones de Node emiten un aviso de que SQLite es experimental y siguen ejecutando la aplicación.

El primer arranque crea `data/gym.sqlite` con socios, actividades y reservas de `data/examples.json`, además de empleados, recursos y un cargo ficticio. Si ya existe la base SQLite del prototipo anterior, se actualiza en una transacción y conserva sus actividades, socios y reservas. Los horarios semanales de esa versión pasan a la siguiente sesión de cada ejemplo. Las sesiones de la demo duran una hora y usan el horario de Madrid. Reiniciar conserva los cambios.

## Funcionalidades

| Subsistema | Requisitos del PDF | Qué permite hacer la interfaz |
| --- | --- | --- |
| Inscripciones | RF 1.1–1.5 y reactivación | Alta, edición, baja con motivo, reactivación de socios inactivos, ficha por DNI o identificador y listado filtrado por estado. El alta valida el DNI y requiere confirmar la autorización legal para menores de 16 años. |
| Personal y recursos | RF 2.1–2.5 | Alta, edición y baja de empleados; registro de instalaciones con capacidad y de equipamiento con marca y modelo; alta de incidencias. Las incidencias que impiden el uso dejan el recurso fuera de servicio. |
| Actividades | RF 3.1–3.5 | Alta, edición y eliminación; reservas en grupo; consulta de actividades activas y próximas con filtros por instalación, monitor y plazas; cancelación individual. Un empleado activo con puesto Monitor o Monitora aparece en el selector. |
| Pagos y tarifas | RF 4.1–4.5 | Registro de pagos y cargos pendientes, consulta paginada por socio con filtros de fecha, concepto, método y estado; alta y edición confirmada de tarifas; historial de versiones y de pagos. La opción **Registrar cobro** mueve un cargo pendiente al historial de pagos. |

La reserva múltiple es atómica. Si falta aforo, hay un socio inactivo o existe un duplicado, no se crea ninguna inscripción del grupo. Al crear o editar actividades, el servidor valida que la sala y el monitor estén disponibles durante la sesión y que el aforo respete la capacidad de la sala y las reservas existentes. Eliminar una actividad cancela sus reservas, previa confirmación. Si tiene tarifas asociadas, se conserva para mantener la integridad del historial.

Los pagos son registros locales de ejemplo. Las tarifas se vinculan a una actividad y su historial guarda la versión previa a cada modificación. Los importes se guardan en céntimos. Una tarifa con pagos en curso admite cambios compatibles con los importes, la actividad y las fechas de esos pagos.

## Cómo funciona Express y dónde está el código

**Node.js** ejecuta JavaScript en el servidor. **Express** asigna cada petición HTTP a un controlador según el método y la ruta. Su middleware `express.json()` interpreta el cuerpo JSON. El middleware de errores devuelve un código HTTP y un mensaje que se muestra en pantalla.

| Capa | Archivos | Responsabilidad |
| --- | --- | --- |
| Vista | `index.html`, `styles.css`, `app.js`, `admin.js` | Dibuja las pantallas, recoge los formularios y usa `fetch` para actualizarlas sin recargar la página. |
| Controladores | `controllers/bookings.js`, `controllers/management.js` | Definen las rutas de Express y traducen las peticiones a operaciones del modelo. |
| Modelos | `models/bookings.js`, `models/people.js`, `models/billing.js` | Aplican las reglas de negocio y consultan SQLite mediante sentencias parametrizadas. Las comprobaciones y escrituras de una misma operación se agrupan en transacciones. |
| Datos | `data/examples.json`, `data/schema-v2.sql`, `models/migrate.js` | Datos ficticios, tablas y migración de la base anterior. |
| Arranque | `server.js` | Configura la API, sirve los archivos de la vista y escucha en la interfaz local. |

El esquema relaciona `members` con `activities` a través de `bookings`. Los monitores proceden de `employees` y las instalaciones de `facilities`, un subtipo de `resources`, al igual que `equipment`. Los recursos pueden tener `incidents`. Cada `rate` se vincula a una actividad, los `payments` pertenecen a un socio y pueden usar una tarifa, y `rate_history` conserva las versiones anteriores. El prototipo usa identificadores de texto y mantiene la persistencia en SQLite.

| Rutas principales bajo `/api` | Operaciones |
| --- | --- |
| `/members`, `/members/:id/withdrawal`, `/members/:id/reactivation` | Socios, ficha, baja y reactivación con historial. |
| `/employees`, `/employees/:id/withdrawal`, `/resources`, `/incidents` | Personal y recursos. |
| `/schedule`, `/activities`, `/bookings` | Agenda, mantenimiento de actividades y reservas. |
| `/rates`, `/rates/:id/history`, `/payments`, `/payments/:id/settlement` | Tarifas e historial, consultas de pagos y registro de cobros. |

## Demostración rápida

1. Da de alta a un socio desde **Inscripciones** y búscalo por DNI.
2. En **Personal y recursos**, registra una instalación y un empleado con puesto Monitor. Crea una actividad en esa instalación y reserva varias plazas desde **Actividades**.
3. Registra una incidencia que impida utilizar la instalación. Comprueba que deja de aparecer como opción al dar de alta otra actividad.
4. En **Pagos y tarifas**, selecciona a Ana Romero y consulta sus pagos pendientes. Registra el cobro de ejemplo y cambia el filtro a **pagado** para ver el resultado.
5. Reinicia el servidor y comprueba que los cambios siguen guardados.

## Ejercicio de integración con SQLite

Se ejecutó el ejemplo ESM de la [guía de integración de bases de datos de Express](https://expressjs.com/en/guide/database-integration/#sqlite) con Node.js 22.14.0. El ejercicio creó una tabla y un registro ficticio en SQLite en memoria. Una petición a `GET /users/1` devolvió el registro en JSON con código HTTP 200 y `GET /users/99` devolvió HTTP 404. Se usó un puerto temporal para probar el ejemplo de forma independiente.

El [enunciado del seminario](../info/Seminario2_DDSI_2026_2027.pdf) indica que la opción de estudiar un framework web requiere consulta previa con el profesorado. La entrega oficial también pide referenciar el tutorial utilizado y documentar las aportaciones de cada integrante.
