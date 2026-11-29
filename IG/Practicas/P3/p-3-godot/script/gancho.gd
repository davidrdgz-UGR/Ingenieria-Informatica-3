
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
