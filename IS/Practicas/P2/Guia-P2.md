# IS · Práctica 2 — Instalación y configuración de servicios

Marca cada punto cuando puedas demostrar que funciona. El orden sigue [P2-L1](P2.1/P2-L1.pdf) y [P2-L2](P2.2/P2-L2.pdf), cuya portada dice P2-L3. Los apartados 5 y 6 recogen tareas adicionales del [guion general](ISE-P2-InstServ.pdf). Las IP y el puerto son los ejemplos de clase.

## 1. Conectar las dos máquinas · L1, págs. 7–24

- [ ] Toma una instantánea inicial. En VirtualBox configura en ambas máquinas un adaptador NAT con DHCP para Internet y otro de solo anfitrión en la misma red.
- [ ] Identifica las interfaces con `ip a`. Prueba primero las IP manualmente y después hazlas permanentes. La red de ejemplo es 192.168.56.0/24 y el anfitrión usa 192.168.56.1.
- [ ] **Debian 13 — 192.168.56.105/24.** Desde la consola de la VM, instala netplan.io, prepara /etc/netplan/00-installer-config.yaml según la pág. 20, habilita systemd-networkd, deshabilita networking y aplica con `netplan apply`.
- [ ] **AlmaLinux 10 — 192.168.56.110/24.** Revisa la nota sobre iptables de la pág. 14. Configura la interfaz privada con nmcli y activa el perfil de NetworkManager.
- [ ] Reinicia ambas. Comprueba que conservan las IP, se alcanzan entre sí y desde el anfitrión, y siguen teniendo Internet por NAT. Revisa `ip route` si falla Internet.

## 2. Configurar SSH y los cortafuegos · L1, págs. 32–51

- [ ] Comprueba cliente y servidor OpenSSH en ambas VM. Instala lo que falte, inicia el servicio y prueba el acceso como usuario normal desde el anfitrión.
- [ ] Guarda una copia de /etc/ssh/sshd_config antes de editarlo. Mantén abierta la consola de VirtualBox hasta probar una conexión nueva.
- [ ] En ambos servidores configura `PermitRootLogin no` y `Port 22022`.
- [ ] En Debian permite 22022/tcp en UFW antes de activarlo. En Alma autoriza ese puerto para ssh_port_t en SELinux con semanage y abre el puerto de forma permanente con firewall-cmd. Recarga las reglas.
- [ ] Valida con `sudo sshd -t`, reinicia el servicio correspondiente (ssh en Debian, sshd en Alma) y revisa la escucha con `ss -tln`.
- [ ] Prueba `ssh -p 22022 usuario@192.168.56.105` y repite con la IP de Alma y su usuario. Verifica que root no entra y que SSH ya no escucha en el 22.
- [ ] Practica abrir y cerrar un puerto. Contrasta las reglas locales con la comprobación externa mediante nmap que pide el guion general (pág. 5), limitada a tus VM. Toma una instantánea.

## 3. Completar SSH · L2, págs. 4–34

- [ ] Configura las cuatro conexiones con clave pública. Desde el anfitrión entra a Debian y a Alma. Desde Debian entra a Alma y desde Alma entra a Debian.
- [ ] En cada origen genera una clave con `ssh-keygen` si hace falta. Copia solo la pública con `ssh-copy-id -p 22022 usuario@IP` o añádela a ~/.ssh/authorized_keys del destino. Mantén el acceso por contraseña hasta probar todas las claves.
- [ ] En cada servidor configura `AllowUsers` con los usuarios autorizados y `PasswordAuthentication no`. Valida, reinicia y repite las cuatro conexiones. Comprueba que se rechaza un usuario excluido.
- [ ] En Alma instala EPEL y Fail2ban. Activa la sección [sshd] en /etc/fail2ban/jail.local con `enabled = true` y `port = 22022`. Habilita y reinicia el servicio.
- [ ] Comprueba el bloqueo de prueba de Debian desde la consola de Alma con `sudo fail2ban-client status sshd`. Retíralo con `sudo fail2ban-client set sshd unbanip 192.168.56.105` y verifica que vuelve a entrar.
- [ ] Desde Alma monta una carpeta de Debian con SSHFS, comprueba los archivos y desmonta. Prueba el reenvío gráfico con `ssh -X` si dispones de servidor X.
- [ ] Inicia una tarea en screen, cierra la conexión, vuelve a entrar y recupera la sesión con `screen -ls` y `screen -d -r ID`. Conoce también tmux.

## 4. Montar y demostrar LAMP en Alma · L2, págs. 36–56

- [ ] Instala con `sudo dnf install httpd php mariadb mariadb-server php-mysqlnd`. Identifica la función de cada paquete.
- [ ] Habilita e inicia httpd y mariadb. Permite HTTP en firewalld, recarga y abre http://192.168.56.110/ desde el anfitrión.
- [ ] Comprueba PHP con `php -a`. Ejecuta mysql_secure_installation o mariadb-secure-installation, revisa las opciones y comprueba el acceso a MariaDB.
- [ ] Crea la base con `CREATE DATABASE myDB;`. Prepara /var/www/html/index.php siguiendo el ejemplo PDO de la pág. 53. Usa preferiblemente un usuario de prueba con permisos sobre myDB y evita subir contraseñas a Git.
- [ ] Abre de nuevo la web desde el anfitrión. Debe aparecer **Connected successfully**. Si falla, revisa el controlador PHP, las credenciales y SELinux (pág. 55). Toma una instantánea.

El escenario menciona WordPress. La demostración que pide el guion es un script servido por Apache que conecte con MariaDB. No se especifica una instalación de WordPress.

## 5. Otros objetivos del guion general · págs. 4–7

- [ ] Practica buscar, consultar, instalar y eliminar paquetes con apt, dnf y apk (Alpine). Repasa cómo añadir repositorios y para qué sirven las firmas. De Flatpak y Snap basta conocer su finalidad.
- [ ] Ejecuta rkhunter y revisa los avisos para explicar si hay indicios de amenaza.
- [ ] Instala y deja operativos **Webmin y Cockpit**. Entra en ambos desde el navegador y prepara una comparación con SSH sobre facilidad de uso, automatización y servicios expuestos.

## 6. Copias de seguridad y Git · guion general, págs. 7–8

- [ ] Crea el script **backup_cliente** en Bash, Python u otro lenguaje y controla su desarrollo con Git. Haz commits y practica recuperar una versión anterior.
- [ ] Haz que el script genere un volcado de MariaDB y lo comprima con tar junto con ~/.bash_history y ~/.mysql_history del usuario. Comprueba que ambos historiales existen. Guarda el archivo en /home/USUARIO/ con acceso restringido.
- [ ] Revisa el contenido con `tar -tzf archivo.tar.gz` y prueba a extraerlo en un directorio temporal. Mantén los historiales y el volcado fuera de Git.
- [ ] Instala rsync en ambos extremos. Prueba primero con un directorio y deja escrito el comando para descargar la copia desde el cliente. Adapta este ejemplo al nombre real del archivo y del usuario.

```bash
rsync -av -e "ssh -p 22022" usuario@192.168.56.110:/home/usuario/archivo.tar.gz ./
```

## Bitácora sugerida

Los tres documentos no fijan una lista de capturas obligatorias. Como evidencia, guarda las IP tras reiniciar, las conexiones SSH, el estado de Fail2ban, la web conectada a MariaDB, ambos paneles, el listado del tar, la descarga y el historial de Git. Oculta claves, contraseñas y datos privados.
