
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
