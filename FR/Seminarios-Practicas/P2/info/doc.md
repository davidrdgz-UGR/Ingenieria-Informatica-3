## **DOCUMENTACIÓN PRACTICA 2 | FR**

### **1 - INTRODUCCIÓN**

En esta práctica vamos a crear una aplicación servidor-cliente mediante sockets en python, el servidor recibira peticiones del cliente sobre una lista de tareas. \
El cliente tendrá una serie de acciones posibles, y el servidor, en su propia interfaz irá mostrando todos los cambios y conexiones de la aplicación. 

Las aplicaciones cliente-servidor, se basan en  que el servidor tiene ciertos recursos que necesita el cliente para operar, y este se los ofrece y gestiona en base a lo que necesite la aplicación.


A diferencia del ejemplo proporcionado en el guion, que utiliza UDP y permite enviar datagramas sin establecer una conexión previa, nuestra aplicación utiliza TCP, que establece una conexión entre cliente y servidor y garantiza la entrega ordenada y fiable de los datos.

Ambos usan la libreria `socket` aunque en cuanto a código tenemos una serie de diferencias dependiendo del Protocolo.

**UDP** → Al crear el socket usamos `SOCK_DGRAM` y para asociar el puerto `bind()`, al ser UDP no necesitamos muchas de las funciones, como las de escucha, conexión o aceptación, ya que como dijimos antes no esta orientado a conexion, para envio de datos `sendto()` y para recepción `recvfrom()`, identifica al cliente en cada datagrama y se comunica por datagramas independientes.

**TCP** → Al crear el socket usamos `SOCK_STREAM` y asociamos el puerto de la misma forma, en este caso usamos funciones para escucha, conexión y aceptación, `listen() / connect() / accept()`. Para envío y recepción de datos `sendall() / makefile() o readline()`. Se identifica al cliente al aceptar la conexión y la comunicación se basa en el flujo continuo de bytes.


### **2 - DISEÑO DE APLICACIÓN**

Se basa en un servidor centralizado que se encarga de gestionar las tareas pendientes y atender las peticiones de los diferentes clientes conectados. La comunicación se realiza utilizando mensajes en formato JSON para el intercambio de información.

**Servidor:** responsable de recibir y procesar las peticiones, gestionar las tareas y mantener actualizado el tablero central. \
**Cliente:** proporciona una interfaz interactiva que permite al usuario publicar, consultar y completar tareas. \
**Almacenamiento:** mediante el archivo datos.json, se conservan las tareas pendientes y el contador de identificadores incluso después de reiniciar el servidor.

- 1.El servidor se inicia y queda a la espera de conexiones en el puerto 9999.
- 2.El cliente establece una conexión TCP con el servidor.
- 3.El usuario selecciona una operación mediante el menú.
- 4.El cliente envía una petición en formato JSON.
- 5.El servidor procesa la petición, realiza las modificaciones necesarias y devuelve una respuesta.
- 6.El cliente recibe la respuesta y muestra el resultado al usuario.
- 7.La conexión permanece activa hasta que el usuario decide finalizar la sesión.

He decidido por gusto propio hacer una organización y separación del código de cada apartado separando sus funcionalidades, para evitar tener un archivo con todo que fuese menos legible, incluyendo clases y funciones. Muchos de ellos son simplemente formateo de la interfaz y los mensajes entre el cliente y servidor.

![cap1](img/cap1.png)


### **3 - SERVIDOR**

El servidor es el componente principal de la aplicación. 
Se encarga de aceptar las conexiones de los clientes, procesar sus peticiones, gestionar las tareas pendientes y mantener actualizado el tablero central.

Como dijimos antes creamos un socket IPv4(AF_INET) y el protocolo TCP(SOCK_STREAM), y lo asociamos al puerto correspondiente (9999).

Primero iniciamos el servidor

```python

socketServidor = socket(AF_INET, SOCK_STREAM)

# Como dejamos el primer parametro vacio, escuchamos por todas las interfaces de IPv4.
socketServidor.bind(("", puertoServidor)) 
socketServidor.listen(colaConexiones)


# ACEPTACIÓN Y CONEXIONES
# Con accept() creamos una espera hasta que llega una nueva conexión.
# Además gracias a esta espera, el while TRUE no afecta al rendimiento y mantiene el programa vivo
conexion, IPCliente = socketServidor.accept()

# Para permitir la conexión simultánea de varios clientes, se crea un hilo de ejecución independiente para atender a cada uno de ellos.
hilo = Thread(
    target=atenderCliente,
    args=(estado, conexion, IPCliente)
)
hilo.start()

```

Y para la gestión de tareas el servidor procesa las peticiones recibidas en función de la acción indicada por el cliente. \
Publicar tareas, Completar tareas, listar tareas y accion incorrecta.

```python

# Este es el formato en JSON que tienen las tareas.
tarea = {
    "codigo": codigo,           # T-001
    "hora": hora,               # HH-MM-SS
    "texto": peticion["texto"]  # Texto de tarea
}

codigo = f"T-{estado.contador:03d}"
hora = datetime.now().strftime("%H:%M:%S")

```


### **4 - CLIENTE**

El cliente es el componente encargado de proporcionar al usuario una interfaz interactiva para comunicarse con el servidor. Permite publicar nuevas tareas, consultar las existentes y marcarlas como completadas, sin necesidad de acceder directamente al servidor ni a su almacenamiento.

La conexión se realiza igual que en el servidor, creando un Socket y usando la función `socketCliente.connect((nombreServidor, puertoServidor))`.

Una vez iniciada la conexión tendremos un Menú de opciones, cada opción hará alguna de las funciones mencionadas anteriormente, enviando los datos necesarios al servidor con el formato correspondiente.

```python

peticion = {
    "accion": "nuevaTarea",
    "texto": texto
}

peticion = {
    "accion": "completada",
    "codigo": codigo
}

```

Después de enviar una petición, el cliente espera la respuesta del servidor, comprueba el estado de la operación y muestra al usuario el resultado correspondiente.

Una de las características principales de la aplicación es que permite realizar múltiples operaciones utilizando una misma conexión TCP.

Para ello, el menú se ejecuta dentro de un bucle que mantiene activa la sesión hasta que el usuario selecciona la opción de salir. De esta manera, se evita tener que establecer y cerrar una nueva conexión para cada petición, una vez terminamos cerramos conexion ( `socketCliente.close()` ).


Debido a que los sockets transmiten datos en forma de bytes, es necesario convertir los diccionarios de Python a texto JSON y posteriormente codificarlos mediante UTF-8.

Para evitar duplicar código entre el cliente y el servidor, se ha creado el archivo común protocolo.py, que contiene las funciones encargadas de realizar estas operaciones.

```python

def codificarMensaje(mensaje):
    return (json.dumps(mensaje) + "\n").encode("utf-8")

def decodificarMensaje(mensaje):
    return json.loads(mensaje.decode("utf-8"))
    
def enviarMensaje(conexion, mensaje):
    conexion.sendall(codificarMensaje(mensaje))

# Con esta funcion, el receptor puede identificar dónde termina cada petición o respuesta, para controlar el flujo de bytes
with conexion.makefile("rb") as entrada:
    mensaje = entrada.readline(maxMensaje + 1)
```



### **5 - MEJORAS**

Durante el desarrollo de la práctica se han incorporado funcionalidades adicionales a las solicitadas en el enunciado, con el objetivo de mejorar la organización, la robustez y la usabilidad de la aplicación.

Se ha incorporado un sistema de almacenamiento mediante el archivo datos.json, que permite conservar las tareas pendientes y el contador de identificadores tras finalizar o reiniciar el servidor.

Mediante el uso de hilos de ejecución (Thread), el servidor puede atender a varios clientes simultáneamente. \
Además, se utiliza un mecanismo de exclusión mutua (Lock) para evitar conflictos cuando varios clientes acceden o modifican los datos compartidos.

El código se ha dividido en diferentes archivos y módulos, separando las responsabilidades de cada componente. \
Esta organización permite mejorar la legibilidad, facilitar el mantenimiento y reutilizar funciones comunes entre el cliente y el servidor.

Se han incorporado mecanismos para gestionar diferentes situaciones inesperadas y un cierre controlado con Ctrl+C.

Y un modo Debug para darnos más información del flujo que siguen las conexiones y los cambios que van ocurriendo en el servidor.

### **6 - ESTRUCTURA**

**Archivos principales**

- **servidor.py** -> 	Inicialización, ejecución y cierre del servidor.
- **cliente.py** -> 	Inicio del cliente y gestión del menú principal.
- **config.py** -> 	    Configuración centralizada de los parámetros de la aplicación.
- **protocolo.py** -> 	Codificación, decodificación y envío de mensajes JSON.
- **datos.json** -> 	Almacenamiento persistente de las tareas y del contador.

**/server/**

- /server/**estado.py** ->  	    Gestión del estado compartido del servidor.
- /server/**almacenamiento.py** ->  Carga, validación y guardado de datos.
- /server/**acciones.py** ->    	Procesamiento de las peticiones y gestión de tareas.
- /server/**conexiones.py** ->  	Atención a clientes y registro de su actividad.
- /server/**interfaz.py** ->    	Visualización del tablero, conexiones e historial.

**/client/**

- /client/**comunicacion.py** ->    Recepción y validación de respuestas y consulta de tareas.
- /client/**interfaz.py** ->    	Visualización del menú y de la tabla de tareas pendientes.



### **7 - PRUEBAS / IMAGENES**

A continuación tenemos un ejemplo del funcionamiento, conectandonos con el servidor desde 2 terminales a la vez, viendo como avanzan tanto la interfaz del servidor como la de los clientes.

![alt text](img/cap2.png)
![alt text](img/cap3.png)
![alt text](img/cap4.png)
![alt text](img/cap5.png)
