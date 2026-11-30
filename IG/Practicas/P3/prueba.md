Lobo_giro.gd

- Variables ( radio / vel / alt / orient extra / angulo)

- process(delta) 
  -1 angulo += velocidad * delta ( Cambio angulo en base al eje cada x frames/seg )
  -2 Calculo de position.(x/y/z) = radio * cos(a) / radio * sen(a)
  -3 AJustamos rotation.y = PI - angulo + deg_to_rad(orientacion_extra) 


subeBaja.gd

- Variables ( velocidad / recorrido auto / automatico / posicion inicial / direccion )
  
- input 
  - ( if EventKey / Event.pressed and not event.echo (Basicamente que no esta presionada todo el rato) ) -> Toggle automatico (Si) -> + Posicion inicio y direccion
  
- _process(delta)
  - Automatico -> Animacion_automatica(delta)
  - No automatico -> Cambio position.y -= / += vel * delta (calculamos posicion en base a frames pasados y su velocidad mientras se pulse la tecla)
  
- animacion_auto(delta)
  - Calculo position.y += velocidad * direccion_auto * delta
  - Camba el sentido al bajar cierta distancia	(if position.y <= posicion_inicio - recorrido_auto: -> Posicion = Posicion Inicio - Recorrido) + Cambio de Direccion ( +1 para que empiece a subir )
  - Cambia el sentido al subir a la posicion inicial -> (elif position.y >= posicion_inicio:) -> position.y = posicion inicio + direccion (-1 para que empiece a bajar)
  

giroSuperior.gd

- Variables (velocidad giro / Automatico / angulo recorrido / direccion auto) 

- input 
  - Igual ( Vemos Event Key y Event Pressed pero no Event.echo para que no se detecte mientras esta pulsado continuamente)
  - Cambio de automatico Toggle / Si auto -> Angulo = 0 y Direccion +1


- _process(delta)
  - Automatico -> Animacion_automatica(delta)
  - No Auotmatico -> rotation.y += deg_to_rad(vel_giro * delta) / rotation.y -= deg_to_rad(vel_giro * delta)


- animacion_auto(delta)
  - Se coge el paso = min(grados que gira, grados que faltan para completar vuelta) elige para no superar los 360º
  - Rotation.y += paso*direccion_auto
  - Tras completar el giro se da la vuelta, angulo = 0 y direccion *= -1 ( Se le da la vuelta )


gancho.gd 

- Variables ( velocidad / recorrido max - auto / posicion inicial / automatico / direccion / limites)
  
- input -> Exatacmente lo mismo, recogiendo de la escena las posiciones maximas y minimas y la direccion a la que empieza.

- _process(delta) 
  - if auto -> animacion_automatica(delta)
  - no auto -> position.z += / -= vel * delta
  - el CLAMPF() sirve para en darle limites a position.z

- animacion_automatica(delta)
  - Posicion calculada en Z por ser el eje LOCAL
  - pos.z = vel * direcc * delta
  - Si llega al limite z > limite max -> Cambia direccion a -1 /  Si z < limite min -> Tambien cambia direccion +1