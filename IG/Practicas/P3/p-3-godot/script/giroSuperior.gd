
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
