# Ingeniería de Servidores — Práctica 2 (L1 y L2)

Guía de comandos del laboratorio realizado: configuración de red, SSH, seguridad, utilidades SSH y servidor LAMP. Adaptada a nuestras máquinas y a las soluciones que funcionaron. No incluye las sesiones posteriores de copias de seguridad y Git, que todavía no hemos realizado.

## 0. Entorno

| Equipo | Usuario | IP de red privada |
|---|---|---|
| Windows (anfitrión) | david | 192.168.56.1 (adaptador host-only habitual) |
| Debian 13 GUI | davidra | 192.168.56.103/24 |
| AlmaLinux 10 | davidra | 192.168.56.104/24 |

- Adaptador 1 de ambas VM: NAT (`enp0s3`), DHCP; salida a Internet.
- Adaptador 2: solo-anfitrión / host-only (`enp0s8`), IP fija; comunicación entre equipos.
- Puerto SSH final: **22022/TCP**. Puerto HTTP: **80/TCP** (AlmaLinux).
- Ejecutar los cambios de red y SSH desde las consolas locales de VirtualBox para no perder acceso.
- Los bloques de configuración no son comandos: se introducen en los archivos indicados.

# L1 — Configuración de red y SSH

## 1. Configuración de VirtualBox

Con las VM apagadas, habilitar NAT en el adaptador 1 y la misma red host-only en el adaptador 2. La red privada debe ser `192.168.56.0/24`. Si está habilitado el servidor DHCP de VirtualBox, reservar las IP estáticas fuera de su rango (por ejemplo, rango DHCP `.150`–`.254`). No configurar una segunda puerta de enlace en la interfaz host-only.

## 2. Red de Debian: Netplan

Instalar Netplan y preparar su configuración desde la consola local:

```bash
sudo apt update
sudo apt install -y netplan.io
sudo mkdir -p /etc/netplan
sudo nano /etc/netplan/00-installer-config.yaml
```

Contenido (usar espacios, no tabulaciones):

```yaml
network:
  version: 2
  renderer: networkd
  ethernets:
    enp0s3:
      dhcp4: true
    enp0s8:
      dhcp4: false
      addresses: [192.168.56.103/24]
```

Activar el gestor seleccionado y evitar que otros gestores controlen las mismas interfaces. Si existen otros YAML, revisar que no tengan configuraciones contradictorias.

```bash
sudo chmod 600 /etc/netplan/00-installer-config.yaml
sudo netplan generate
sudo systemctl enable --now systemd-networkd
sudo systemctl disable --now networking.service
# Solo si NetworkManager está instalado y activo:
sudo systemctl disable --now NetworkManager.service
sudo netplan apply
ip -br addr
ip route
```

Esperado: IP privada `.103`, NAT normalmente `10.0.2.15`, ruta por defecto mediante `enp0s3` (normalmente `10.0.2.2`).

## 3. Red de AlmaLinux: NetworkManager

```bash
nmcli device status
nmcli connection show
```

En nuestro caso el perfil de `enp0s8` era `Wired connection 1`. Confirmar antes de modificarlo.

```bash
sudo nmcli connection modify "Wired connection 1" ipv4.method manual ipv4.addresses 192.168.56.104/24 ipv4.gateway "" ipv4.never-default yes connection.autoconnect yes
sudo nmcli connection up "Wired connection 1"
ip -br addr
ip route
```

Si no existe un perfil para `enp0s8`, crearlo en su lugar:

```bash
sudo nmcli con add type ethernet ifname enp0s8 con-name enp0s8 ipv4.method manual ipv4.addresses 192.168.56.104/24 ipv4.never-default yes connection.autoconnect yes
sudo nmcli con up enp0s8
```

## 4. Comprobar conectividad y persistencia

**Debian:**

```bash
ping -c 4 192.168.56.104
ping -c 4 8.8.8.8
ping -c 4 google.com
```

**AlmaLinux:**

```bash
ping -c 4 192.168.56.103
ping -c 4 8.8.8.8
ping -c 4 google.com
```

**Windows (PowerShell):**

```powershell
ping 192.168.56.103
ping 192.168.56.104
```

Reiniciar ambas VM y verificar que las IP y las rutas se mantienen:

```bash
sudo reboot
# Tras volver a iniciar:
ip -br addr
ip route
```

## 5. Instalar SSH y herramientas

**Debian:**

```bash
sudo apt update
sudo apt install -y openssh-server openssh-client ufw nmap
sudo systemctl enable --now ssh
systemctl status ssh --no-pager
```

**AlmaLinux:**

```bash
sudo dnf --setopt=ip_resolve=4 install -y openssh-server openssh-clients firewalld nmap policycoreutils-python-utils
sudo systemctl enable --now sshd firewalld
systemctl status sshd --no-pager
```

La opción `ip_resolve=4` se emplea porque en el laboratorio permitió completar descargas que se quedaban bloqueadas. No se confirmó la causa exacta de ese problema.

## 6. Probar SSH inicial (puerto 22)

Antes de endurecer SSH, comprobar las conexiones con contraseña, siempre que el firewall inicial lo permita.

```bash
# Debian → AlmaLinux
ssh davidra@192.168.56.104
# AlmaLinux → Debian
ssh davidra@192.168.56.103
# Dentro del servidor remoto:
who
exit
```

Desde Windows:

```powershell
ssh davidra@192.168.56.103
# salir con exit antes de la siguiente conexión
ssh davidra@192.168.56.104
```

## 7. Endurecer SSH: desactivar root y cambiar puerto

En **ambas VM**:

```bash
sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak-l1
sudo nano /etc/ssh/sshd_config
```

Modificar las directivas globales (antes de cualquier bloque `Match`):

```text
Port 22022
PermitRootLogin no
```

No desactivar todavía las contraseñas: primero hay que copiar las claves de L2.

### 7.1. Debian: UFW

```bash
sudo ufw allow 22022/tcp
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw enable
sudo sshd -t
sudo systemctl restart ssh
sudo ufw status numbered
```

Si aparece una regla anterior que permite `22/tcp` u `OpenSSH`, eliminar esa regla concreta después de comprobar el acceso por 22022 (`sudo ufw delete allow 22/tcp` o `sudo ufw delete allow OpenSSH`, según corresponda).

### 7.2. AlmaLinux: SELinux y Firewalld

Autorizar el puerto nuevo en SELinux antes de reiniciar SSH. Mantener SELinux en enforcing.

```bash
getenforce
sudo semanage port -l | grep ssh_port_t
# Solo si 22022 todavía no está asignado a ssh_port_t:
sudo semanage port -a -t ssh_port_t -p tcp 22022
sudo firewall-cmd --get-active-zones
sudo firewall-cmd --zone=public --add-port=22022/tcp --permanent
sudo firewall-cmd --reload
sudo sshd -t
sudo systemctl restart sshd
sudo semanage port -l | grep ssh_port_t
sudo firewall-cmd --zone=public --list-all
```

Tras confirmar que la conexión nueva funciona, retirar el servicio SSH estándar (puerto 22) si está permitido:

```bash
sudo firewall-cmd --zone=public --remove-service=ssh --permanent
sudo firewall-cmd --reload
```

En nuestras máquinas `enp0s3` y `enp0s8` pertenecían a la zona `public` de AlmaLinux.

## 8. Verificar el endurecimiento

En ambas VM:

```bash
sudo sshd -T | grep -E '^(port|permitrootlogin) '
sudo ss -tlnp
```

Esperado: `port 22022` y `permitrootlogin no`.

```bash
# Debian → AlmaLinux
ssh -p 22022 davidra@192.168.56.104
# AlmaLinux → Debian
ssh -p 22022 davidra@192.168.56.103
```

Probar root desde el equipo contrario (debe denegarse):

```bash
# Desde Debian
ssh -p 22022 root@192.168.56.104
# Desde AlmaLinux
ssh -p 22022 root@192.168.56.103
```

**Windows:**

```powershell
ssh -p 22022 davidra@192.168.56.103
ssh -p 22022 davidra@192.168.56.104
```

**Escaneo de puertos, en la red del laboratorio:**

```bash
# Debian
nmap -p 22,22022 192.168.56.104
# AlmaLinux
nmap -p 22,22022 192.168.56.103
```

Resultado observado: 22 filtrado y 22022 abierto. Un puerto cerrado también es válido si no existe un servicio escuchando y el firewall responde explícitamente.

Tomar una instantánea de cada VM en VirtualBox al acabar L1.

# L2 — SSH II, Fail2ban y servidor web

## 9. Generar claves SSH

Crear una clave independiente en cada equipo, como usuario habitual, no con sudo. Aceptar la ruta por defecto; en el laboratorio se dejó vacía la frase de paso. No sobrescribir una clave existente que se necesite.

**Debian:**

```bash
ssh-keygen -t ed25519 -C "debian-davidra"
```

**AlmaLinux:**

```bash
ssh-keygen -t ed25519 -C "almalinux-davidra"
```

**Windows (PowerShell):**

```powershell
ssh-keygen -t ed25519 -C "windows-david"
```

La clave privada permanece en el equipo de origen; solo se copia el archivo `.pub`.

## 10. Copiar las claves públicas

**Debian → AlmaLinux:**

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub -p 22022 davidra@192.168.56.104
```

**AlmaLinux → Debian:**

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub -p 22022 davidra@192.168.56.103
```

**Windows → Debian (PowerShell):**

```powershell
scp -P 22022 "$env:USERPROFILE\.ssh\id_ed25519.pub" davidra@192.168.56.103:/tmp/windows-david.pub
ssh -p 22022 davidra@192.168.56.103 "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat /tmp/windows-david.pub >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && rm /tmp/windows-david.pub"
```

**Windows → AlmaLinux (PowerShell):**

```powershell
scp -P 22022 "$env:USERPROFILE\.ssh\id_ed25519.pub" davidra@192.168.56.104:/tmp/windows-david.pub
ssh -p 22022 davidra@192.168.56.104 "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat /tmp/windows-david.pub >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys && rm /tmp/windows-david.pub"
```

Ejecutar una sola vez por clave para evitar duplicados. SCP usa `-P` mayúscula; SSH usa `-p` minúscula.

## 11. Verificar las cuatro conexiones sin contraseña

```bash
# Debian
ssh -o BatchMode=yes -p 22022 davidra@192.168.56.104 "echo CONEXION_CORRECTA"
# AlmaLinux
ssh -o BatchMode=yes -p 22022 davidra@192.168.56.103 "echo CONEXION_CORRECTA"
```

**Windows (PowerShell):**

```powershell
ssh -o BatchMode=yes -p 22022 davidra@192.168.56.103 "echo CONEXION_CORRECTA"
ssh -o BatchMode=yes -p 22022 davidra@192.168.56.104 "echo CONEXION_CORRECTA"
```

Las cuatro deben devolver `CONEXION_CORRECTA` antes de desactivar las contraseñas.

## 12. Desactivar contraseñas y restringir usuarios

En ambas VM:

```bash
sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak-l2
sudo nano /etc/ssh/sshd_config
```

Directivas globales finales (sin duplicados):

```text
Port 22022
PermitRootLogin no
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowUsers davidra
```

`KbdInteractiveAuthentication no` es una comprobación de endurecimiento adicional, no un requisito explícito del guion. Si se aplica, evita la autenticación interactiva alternativa.

```bash
sudo sshd -t
sudo sshd -T | grep -E '^(port|permitrootlogin|pubkeyauthentication|passwordauthentication|kbdinteractiveauthentication|allowusers) '
```

Si los valores efectivos no coinciden, revisar los archivos incluidos antes de reiniciar:

```bash
sudo grep -RniE '^[[:space:]]*(Include|Match|Port|PermitRootLogin|PasswordAuthentication|PubkeyAuthentication|KbdInteractiveAuthentication|AllowUsers)[[:space:]]' /etc/ssh/sshd_config /etc/ssh/sshd_config.d/
```

```bash
# Debian
sudo systemctl restart ssh
systemctl is-active ssh
# AlmaLinux
sudo systemctl restart sshd
systemctl is-active sshd
```

Repetir las cuatro pruebas del apartado 11. Prueba negativa desde Debian (no debe permitir acceso sin clave):

```bash
ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password,keyboard-interactive -p 22022 davidra@192.168.56.104
```

## 13. Instalar EPEL y Fail2ban (AlmaLinux)

Usar directamente el procedimiento que resolvió el bloqueo de descarga en el laboratorio:

```bash
sudo dnf --setopt=ip_resolve=4 --setopt=timeout=15 --setopt=retries=1 install -y https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm
rpm -q epel-release
sudo dnf repolist
sudo dnf --setopt=ip_resolve=4 install -y fail2ban fail2ban-firewalld fail2ban-systemd
fail2ban-client --version
sudo systemctl enable --now fail2ban
systemctl is-active fail2ban
```

Alternativa si no hay problema de descarga: `sudo dnf install -y epel-release` (no es necesario ejecutar ambos métodos).

## 14. Configurar la cárcel SSH de Fail2ban

En AlmaLinux:

```bash
sudo cp -n /etc/fail2ban/jail.conf /etc/fail2ban/jail.local
sudo nano /etc/fail2ban/jail.local
```

Buscar `[sshd]` y modificar sus opciones, sin crear un segundo bloque ni duplicar claves:

```ini
[sshd]
enabled = true
port = 22022
backend = systemd
banaction = firewallcmd-rich-rules
maxretry = 3
findtime = 600
bantime = 300
```

- `backend = systemd`: lee el journal del sistema.
- `banaction = firewallcmd-rich-rules`: integra el bloqueo con Firewalld. Fue la solución que permitió bloquear efectivamente Debian.
- Tres fallos en diez minutos pueden provocar un bloqueo de cinco minutos. Valores elegidos para la demostración, no obligatorios en el guion.

```bash
sudo firewall-cmd --state
sudo fail2ban-client -t
sudo systemctl restart fail2ban
sudo fail2ban-client status sshd
sudo fail2ban-client get sshd actions
```

## 15. Demostrar bloqueo y desbloqueo

Solo contra nuestras VM del laboratorio. Desde **Debian**, repetir tres veces o hasta que se alcance el umbral:

```bash
ssh -p 22022 chewbacca@192.168.56.104
```

Desde la **consola local de AlmaLinux**, comprobar inmediatamente:

```bash
sudo fail2ban-client status sshd
sudo firewall-cmd --zone=public --list-rich-rules
```

Debe figurar `192.168.56.103` en `Banned IP list` y una regla de bloqueo en Firewalld. Desde Debian, intentar una conexión nueva:

```bash
ssh -o ConnectTimeout=5 -p 22022 davidra@192.168.56.104
```

Debe fallar incluso con el usuario correcto. Capturar el resultado antes de que transcurran los cinco minutos.

Desbloquear desde AlmaLinux:

```bash
sudo fail2ban-client set sshd unbanip 192.168.56.103
sudo fail2ban-client status sshd
```

Volver a probar desde Debian:

```bash
ssh -p 22022 davidra@192.168.56.104
```

## 16. SSHFS

En **AlmaLinux**, como `davidra`:

```bash
sudo dnf provides sshfs
sudo dnf --setopt=ip_resolve=4 install -y fuse-sshfs
mkdir -p ~/debian_remoto
sshfs -p 22022 davidra@192.168.56.103:/home/davidra ~/debian_remoto
ls -la ~/debian_remoto
df -h ~/debian_remoto
touch ~/debian_remoto/prueba_sshfs.txt
```

En **Debian**, comprobar que el archivo se ha creado realmente:

```bash
ls -l ~/prueba_sshfs.txt
```

En AlmaLinux, desmontar:

```bash
fusermount3 -u ~/debian_remoto
```

## 17. X11 Forwarding

En AlmaLinux:

```bash
sudo dnf --setopt=ip_resolve=4 install -y xorg-x11-xauth xterm
sudo nano /etc/ssh/sshd_config
```

Establecer la directiva global:

```text
X11Forwarding yes
```

```bash
sudo sshd -t
sudo systemctl restart sshd
```

Desde una terminal del escritorio gráfico de Debian:

```bash
ssh -X -p 22022 davidra@192.168.56.104
echo $DISPLAY
xterm
```

Debe abrirse una ventana gráfica en Debian de un programa que se ejecuta en AlmaLinux. Cerrar la ventana y salir con `exit`.

## 18. Screen y Tmux

### 18.1. Instalación y configuración de Screen

En AlmaLinux:

```bash
sudo dnf --setopt=ip_resolve=4 install -y screen tmux
```

Para evitar el problema de permisos del directorio global `/run/screen`, crear uno privado como usuario `davidra` (sin sudo):

```bash
mkdir -p ~/.screen
chmod 700 ~/.screen
export SCREENDIR="$HOME/.screen"
grep -qxF 'export SCREENDIR="$HOME/.screen"' ~/.bashrc || echo 'export SCREENDIR="$HOME/.screen"' >> ~/.bashrc
```

No es necesario aplicar `chmod 777` al directorio global.

### 18.2. Prueba de Screen

Desde PowerShell:

```powershell
ssh -p 22022 davidra@192.168.56.104
```

Dentro de AlmaLinux:

```bash
screen
screen -list
ping 8.8.8.8
```

Cerrar directamente PowerShell con la X. Abrir otra ventana y volver a conectar:

```powershell
ssh -p 22022 davidra@192.168.56.104
```

```bash
screen -list
screen -d -r
```

Si hay varias sesiones, añadir el identificador que muestra `screen -list`. Debe recuperarse el ping en ejecución. Detenerlo con `Ctrl+C` y cerrar Screen con `exit`.

### 18.3. Prueba de Tmux

Dentro de una conexión SSH a AlmaLinux:

```bash
tmux new -s prueba
ping 8.8.8.8
```

Desvincular con `Ctrl+B`, soltar y pulsar `D`.

```bash
tmux ls
tmux attach -t prueba
```

Detener el ping con `Ctrl+C` y cerrar la sesión de Tmux con `exit`. Esta prueba complementa el ejemplo de Screen del guion.

# L2 — Instalación del servidor web LAMP

## 19. Instalar Apache, PHP y MariaDB

Todo este apartado se realiza en **AlmaLinux**, salvo cuando se indique Windows.

```bash
sudo dnf --setopt=ip_resolve=4 install -y httpd php mariadb mariadb-server php-mysqlnd
```

Apache (`httpd`) sirve la web; PHP ejecuta el código; MariaDB almacena datos; `php-mysqlnd` permite conectar PHP con la base de datos.

## 20. Configurar Apache y Firewalld

```bash
sudo systemctl enable --now httpd
sudo systemctl status httpd --no-pager
curl http://127.0.0.1
```

Antes de abrir el puerto, probar desde el navegador de Windows `http://192.168.56.104` (normalmente fallará por el firewall).

```bash
sudo firewall-cmd --zone=public --add-port=80/tcp --permanent
sudo firewall-cmd --reload
sudo firewall-cmd --zone=public --list-ports
```

Volver a abrir `http://192.168.56.104` desde Windows. Debe aparecer la página de bienvenida de Apache. No es necesario abrir el puerto 3306 de MariaDB.

## 21. Comprobar PHP

```bash
php -v
php -a
```

En el intérprete interactivo:

```php
echo "PHP funciona correctamente";
```

Salir con `exit`.

## 22. Iniciar y securizar MariaDB

```bash
sudo systemctl enable --now mariadb
sudo systemctl status mariadb --no-pager
mysql -u root
```

El último comando comprueba el acceso inicial; si entra, salir con `exit;`. Si se deniega, puede deberse al método de autenticación local.

```bash
sudo mariadb-secure-installation
```

Responder según las preguntas que aparezcan:

| Pregunta | Respuesta para el laboratorio |
|---|---|
| Contraseña actual de root (instalación nueva) | Enter |
| Cambiar a autenticación unix_socket | N |
| Establecer/cambiar contraseña de root | Y |
| Nueva contraseña | `practicas,ise` (indicada por el guion) |
| Eliminar usuarios anónimos | Y |
| Impedir root remoto | Y |
| Eliminar BD de prueba | Y |
| Recargar privilegios | Y |

En versiones que no ofrecen alguna pregunta, no forzar cambios adicionales si la prueba final funciona.

## 23. Crear la base de datos

```bash
mysql -u root -p
```

Introducir la contraseña del guion. Dentro de MariaDB:

```sql
CREATE DATABASE myDB;
SHOW DATABASES;
exit;
```

## 24. Configurar Apache para servir PHP

```bash
sudo nano /etc/httpd/conf/httpd.conf
```

Verificar las directivas existentes:

```apache
DocumentRoot "/var/www/html"
DirectoryIndex index.html index.php
```

Se usa el nombre explícito `index.php` en vez del comodín `*.php` del guion.

```bash
sudo apachectl configtest
sudo systemctl restart httpd
```

## 25. Crear la página de prueba

```bash
sudo nano /var/www/html/index.php
```

Contenido del ejercicio:

```php
<?php
$servername = "localhost";
$username = "root";
$password = "practicas,ise";

try {
    $conn = new PDO("mysql:host=$servername;dbname=myDB", $username, $password);
    $conn->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    echo "Connected successfully";
} catch(PDOException $e) {
    echo "Connection failed: " . $e->getMessage();
}
?>
```

**Solo para esta práctica aislada:** el guion utiliza root y una contraseña de laboratorio en el código PHP. En producción se debe usar un usuario de base de datos limitado, secretos fuera del directorio web y evitar mostrar excepciones al visitante.

## 26. Comprobación final de LAMP

Desde Windows, abrir `http://192.168.56.104/index.php`.

Resultado esperado y obtenido en el laboratorio:

```text
Connected successfully
```

Comprobación adicional desde AlmaLinux:

```bash
curl http://127.0.0.1/index.php
systemctl is-active httpd mariadb sshd fail2ban firewalld
```

SELinux se mantuvo activo. Si apareciera una denegación relacionada con una conexión de Apache a la base de datos por red, el guion contempla revisar los booleanos:

```bash
getsebool -a | grep httpd
```

Solo si se confirma que el problema requiere permitir esa conexión de red:

```bash
sudo setsebool -P httpd_can_network_connect_db on
```

Este ajuste no fue necesario en nuestra prueba exitosa; no aplicarlo preventivamente.

# 27. Instantáneas finales y entregas

Apagar ambas VM desde su consola:

```bash
sudo poweroff
```

En VirtualBox, abrir Instantáneas → Tomar, para cada VM. Nombres propuestos:

- `P2-L2-Debian-Completada`
- `P2-L2-AlmaLinux-Completada`

Evidencias útiles para las tres entregas de Moodle:

| Entrega | Qué demostrar |
|---|---|
| SSH II | Cuatro conexiones con clave, puerto 22022, root y contraseñas deshabilitados, AllowUsers. Utilidades SSH según requisitos de la entrega. |
| Fail2ban | Cárcel sshd activa, tres fallos, IP bloqueada, conexión legítima rechazada durante el bloqueo y recuperación tras unbanip. |
| LAMP | Apache y MariaDB activos, PHP instalado, puerto 80 y página `Connected successfully`. |

Consultar las instrucciones específicas de cada vídeo en Moodle: no estaban disponibles en los guiones revisados. La prueba de Tmux se incluye como procedimiento, aunque no se confirmó por separado su resultado.

## Anexo: descarga alternativa y diagnóstico rápido (solo si hace falta)

Si DNF se bloquea, no lanzar otro DNF mientras el anterior sigue activo. Consultar el PID que indique el mensaje (2018 fue el de nuestro caso):

```bash
ps -p 2018 -o pid,ppid,stat,etime,cmd
# Solo si se confirma que es una descarga bloqueada, no una transacción RPM:
sudo kill -CONT 2018
sudo kill -TERM 2018
```

Si es preciso, reiniciar cuando no haya una transacción de paquetes en curso. Comprobar DNS y HTTPS (el ping a una IP no basta):

```bash
ping -c 4 8.8.8.8
ping -c 4 google.com
curl -4 -I --connect-timeout 10 --max-time 20 https://dl.fedoraproject.org
```

Si la descarga de EPEL desde AlmaLinux no funciona, descargar el RPM oficial en Windows desde:

<https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm>

PowerShell:

```powershell
scp -P 22022 "$env:USERPROFILE\Downloads\epel-release-latest-10.noarch.rpm" davidra@192.168.56.104:/tmp/
```

AlmaLinux:

```bash
sudo dnf --setopt=ip_resolve=4 install -y /tmp/epel-release-latest-10.noarch.rpm
```

Si Fail2ban no arranca:

```bash
sudo fail2ban-client -t
sudo journalctl -u fail2ban -n 30 --no-pager
```

Si registra una IP bloqueada pero sigue permitiendo conexiones nuevas, revisar la acción y las reglas de Firewalld (apartado 14).

## Fuentes y alcance

- `P2-L1.pdf` — Juan Luis Jiménez Laredo, Configuración de red y SSH: apartados 1, 3, 4 y recordatorio de instantáneas.
- `P2-L2.pdf` — Juan Luis Jiménez Laredo, SSH e Instalación Servidor Web (rotulado P2-L3 en el propio PDF): apartados 1–3 y recordatorio de instantáneas.
- `ISE-P2-InstServ.pdf` — Ingeniería de Servidores, UGR, curso 2026–2027: guion general de la práctica 2.
- Configuración y resultados del laboratorio realizado en esta conversación. Las opciones IPv4, acción rich-rules, directorio privado de Screen, parámetros de la cárcel y algunas verificaciones son adaptaciones prácticas; no deben confundirse con requisitos literales del profesor.
