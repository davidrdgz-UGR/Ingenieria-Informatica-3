## PRACTICA 3 - IG  

Esta práctica se basa en construir una escena con modelos jerarquicos de forma que los nodos hijos actuen en base a los nodos padres y sus aplicaciones.

En mi caso he implementado un modelo de grúa externo de una página web, al que más tarde le hemos hecho ciertos cambios para cumplir los requisitos de la práctica.

También he incluido un modelo de un lobo corriendo alrededor de la grúa, fue un fallo buscando un modelo, ya que no contaba con articulaciones como tal, era un modelo entero, pero lo he dejado por ahi.

Otro detalle curioso, al descargar el modelo de la grúa, esta no contaba con la articulacion del gancho, por lo que tuve que modificar el modelo manualmente mediante Blender, modificando la estructura real de este. ( De hecho en la escena hay una grua no visible, esa es la original, mientras que la gruaV2, cuenta con 2 hijos extras, que son la cuerda y el propio gancho como tal). 

![cap1](caps/cap1.png)

### 1 - Diseño y grafo de Escena

Para organizar la escena he utilizado una estructura jerárquica de nodos en Godot, manteniendo los elementos de las prácticas anteriores, como la cámara orbital, la iluminación y los ejes de coordenadas.

El modelo principal es una grúa formada por diferentes piezas. Para poder controlar sus movimientos, he agrupado los elementos móviles mediante nodos Node3D, sobre los que se aplican las transformaciones.

La movilidad de la grua se separa en 3 partes, movimiento veritcal de la grua general  ( usando W/S ), tras esto el brazo superior con movimiento horizontal ( usando A/D ), y finalmente el movimiento de gancho el cual sube y baja con cierto límite ( usando teclas Q/E ), cada uno con su script correspondiente para el movimiento.

Por lo que la estructura, sin entrar demasiado en detalle quedaria tal que así:

![cap2](caps/cap2.png)


### 2 - Grua

Como antes he explicado la grua se compone de muchos nodos pequeños, para la base y torre, y la parte superior se divide en unos 3-4 nodos como tal, además he separado el gancho para poder cumplir los requisitos.


Primero agrupamos los nodos de la torre menos la base (dentro de SubeBaja), para que al subir o bajar de la sensacion de que se mete bajo tierra sin meter la base.

![cap3](caps/cap3.png)
![cap4](caps/cap4.png)


Despuúes la parte superior, llega a un nodo(Box021) que parece como una rotadora, por lo que nos aprovechamos de eso, que es basicamente el final de la torre y en base a eso giramos horizontalmente la parte superior de la torre. Metemos todos los nodos superiores, ya que giran juntos dentro de GiroSuperior.

![cap5](caps/cap5.png)


Finalmente como hemos comentado antes separamos la cuerda y el gancho (Box69 y despues GanchoNodo), y finalmente le ponemos la articulacion al gancho.

![cap6](caps/cap6.png)


### 3 - Articulaciones, animaciones y Scripts

Contamos con 3 scripts (subeBaja.gd, giroSuperior.gd y gancho.gd) , añadidos a los nodos SubeBaja, GiroSuperior y GanchoNodo respectivamente.


**SubeBaja.gd**

Este script es de lo más simple, simplemente añadimos una velocidad para nuestra tecla / animacion, y ciertos parámetros como posicion inicial, automatico que al hacer un input nos detecta que tecla pulsamos y en base a esta se usa la animacion automática ( Tecla -> 2 ) o la manual ( Teclas W/S ).

Simplemente se hace una transformación en base al eje Y. 

```gdscript


extends Node3D

@export var velocidad: float = 80.0
@export var recorrido_auto: float = 400.0

var automatico: bool = false
var posicion_inicio: float = 0.0
var direccion_auto: float = -1.0


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_2:
			automatico = !automatico

			if automatico:
				posicion_inicio = position.y
				direccion_auto = -1.0


func _process(delta: float) -> void:
	if automatico:
		animacion_automatica(delta)
	else:
		if Input.is_key_pressed(KEY_W):
			position.y += velocidad * delta

		if Input.is_key_pressed(KEY_S):
			position.y -= velocidad * delta


func animacion_automatica(delta: float) -> void:
	position.y += velocidad * direccion_auto * delta

	# Cuando baja la distancia indicada, empieza a subir
	if position.y <= posicion_inicio - recorrido_auto:
		position.y = posicion_inicio - recorrido_auto
		direccion_auto = 1.0

	# Cuando regresa al inicio, vuelve a bajar
	elif position.y >= posicion_inicio:
		position.y = posicion_inicio
		direccion_auto = -1.0

```


**giroSuperior.gd**

La teoría es la misma, damos una velocidad, en este caso un angulo de rotacion en base al eje Y para el giro, y ciertas variables para que al detectar una tecla se decida si la animación es automática ( Tecla 1 ) o manual ( Teclas A/D ).

```gdscript


extends Node3D

@export var velocidad_giro: float = 30.0

var automatico: bool = false
var angulo_recorrido: float = 0.0
var direccion_auto: float = 1.0


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_1:
			automatico = !automatico

			if automatico:
				angulo_recorrido = 0.0
				direccion_auto = 1.0


func _process(delta: float) -> void:
	if automatico:
		animacion_automatica(delta)
	else:
		if Input.is_key_pressed(KEY_A):
			rotation.y += deg_to_rad(velocidad_giro * delta)

		if Input.is_key_pressed(KEY_D):
			rotation.y -= deg_to_rad(velocidad_giro * delta)


func animacion_automatica(delta: float) -> void:
	var paso: float = minf(
		velocidad_giro * delta,
		360.0 - angulo_recorrido
	)

	rotation.y += deg_to_rad(paso * direccion_auto)
	angulo_recorrido += paso

	# Tras completar 360 grados, invertir el giro
	if angulo_recorrido >= 360.0:
		angulo_recorrido = 0.0
		direccion_auto *= -1.0


```


**gancho.gd**

Este añade un par de detalles más, con limites incluso para el movimiento manual, los anteriores incluyen un recorrido por defecto para la animacion automática, aqui juntamos los nodos de la cuerda y gancho, y como en el primer script le aplicamos una transformación al eje Y (visualmente, ya que en principio es el Eje Z local), y dependiendo de la variable de dirección subira o bajará.

Al igual tenemos animación automática (Tecla -> 3) y manual ( Teclas -> Q/E )


```gdscript


extends Node3D

@export var velocidad: float = 50.0
@export var recorrido_maximo: float = 300.0
@export var recorrido_auto: float = 250.0

var posicion_inicial: float
var automatico: bool = false
var direccion_auto: float = 1.0

var limite_auto_min: float
var limite_auto_max: float


func _ready() -> void:
	posicion_inicial = position.z


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_3:
			automatico = !automatico

			if automatico:
				var maximo: float = posicion_inicial + recorrido_maximo

				limite_auto_min = maxf(
					posicion_inicial,
					position.z - recorrido_auto
				)

				limite_auto_max = minf(
					maximo,
					limite_auto_min + recorrido_auto
				)

				direccion_auto = 1.0
				if position.z >= limite_auto_max:
					direccion_auto = -1.0


func _process(delta: float) -> void:
	if automatico:
		animacion_automatica(delta)
	else:
		if Input.is_key_pressed(KEY_Q):
			position.z += velocidad * delta

		if Input.is_key_pressed(KEY_E):
			position.z -= velocidad * delta

		position.z = clampf(
			position.z,
			posicion_inicial,
			posicion_inicial + recorrido_maximo
		)


func animacion_automatica(delta: float) -> void:
	position.z += velocidad * direccion_auto * delta

	if position.z >= limite_auto_max:
		position.z = limite_auto_max
		direccion_auto = -1.0

	elif position.z <= limite_auto_min:
		position.z = limite_auto_min
		direccion_auto = 1.0


```


### 4 - Extra

**Dependencias y animaciones**

La grúa cuenta con tres articulaciones: SubeBaja es independiente, mientras que GiroSuperior depende de ella y GanchoNodo depende de ambas, heredando las transformaciones de sus nodos padres.

Cada articulación dispone de movimiento manual y animación automática, que puede activarse o desactivarse mediante las teclas 1, 2 y 3, permitiendo ejecutar los tres movimientos simultáneamente.


Bueno, hay muchos detalles no explicados, pero son de prácticas anteriores, como la cámara, a la que además he adaptado para que empiece desde el punto en la que la dejamos en el inspector, ejes, iluminación, plataforma y entorno para que sea más amena la visualización de la práctica.

Como mencioné antes también hay un lobo, con animación propia al que se le ha añadido un simple script para que vaya girando mientras hace la animación ( la cuál se podía activar desde el Importador Avanzado y la propia Interfaz Gráfica).

En esta práctica es mas complejo la busqueda y adaptación del modelo que los propios scripts, hay que tener muchos detalles en cuenta, como su distribución de nodos y piezas y como gestionarlos.


![cap7](caps/cap7.png)