
extends Node3D

@export var velocidad: float = 50.0
@export var recorrido_maximo: float = 700.0

var posicion_inicial: float
var desplazamiento: float = 0.0

func _ready() -> void:
	posicion_inicial = position.z

func _process(delta: float) -> void:

	# Q: subir
	if Input.is_key_pressed(KEY_Q):
		desplazamiento += velocidad * delta

	# E: bajar
	if Input.is_key_pressed(KEY_E):
		desplazamiento -= velocidad * delta

	# Limitar el recorrido
	desplazamiento = clampf(desplazamiento, 0.0, recorrido_maximo)

	# Aplicar movimiento
	position.z = posicion_inicial + desplazamiento
