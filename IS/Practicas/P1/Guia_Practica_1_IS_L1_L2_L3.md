# Ingeniería de Servidores — Práctica 1 (L1, L2 y L3)

**Guía de comandos, configuración y repaso de opciones** · UGR · Curso 2026–2027

Basada en los tres guiones, el guion general y las transcripciones de los tres vídeos proporcionados. Los comandos se han ordenado para reproducir los ejercicios sin repetir los errores de las demostraciones. No es un registro de ejecución ni se han probado en tus máquinas en esta sesión.

## Índice

- [L1 — Debian, RAID1, LVM y cifrado](#l1--debian-raid1-lvm-y-cifrado)
- [L2 — AlmaLinux: nuevo volumen para /var](#l2--almalinux-nuevo-volumen-para-var)
- [L3 — AlmaLinux: /var en RAID1 cifrado](#l3--almalinux-var-en-raid1-cifrado)
- [Red y usuarios](#red-y-usuarios)
- [Resumen de comandos y opciones](#resumen-de-comandos-y-opciones)
- [Fuentes](#fuentes)

## 0. Preparación y conceptos

> **Importante:** trabajar sobre máquinas virtuales nuevas o instantáneas de la práctica 1, no sobre las máquinas ya configuradas de la práctica 2. `fdisk`, `pvcreate`, `mdadm --create`, `mkfs` y `cryptsetup luksFormat` pueden destruir datos si se elige un dispositivo incorrecto. Comprobar nombres y tamaños antes de cada operación. Ejecutar los cambios de almacenamiento desde la consola local de VirtualBox, no por SSH.

### Descargas

- VirtualBox: https://www.virtualbox.org/
- Debian 13 (ISO indicada por el guion): http://atcproyectos.ugr.es/esriie/debian-13.0.0-amd64-netinst.iso
- AlmaLinux 10 (ISO indicada por el guion): http://atcproyectos.ugr.es/esriie/AlmaLinux-10.0-x86_64-minimal.iso
- Alternativas oficiales: https://www.debian.org/distrib/ y https://almalinux.org/get-almalinux/

Los enlaces de la UGR se reproducen del guion; no se ha verificado su disponibilidad actual. Se recomienda comprobar la integridad de las ISO con las sumas oficiales.

| Concepto | Significado |
|---|---|
| RAID0 | Distribuye datos entre discos; sin redundancia. |
| RAID1 | Espejo de datos en varios discos; capacidad aproximada del miembro más pequeño, no la suma. No sustituye a un backup. |
| PV | Physical Volume: dispositivo inicializado para LVM. |
| VG | Volume Group: conjunto de PV que aporta capacidad. |
| LV | Logical Volume: volumen creado dentro de un VG. |
| LUKS | Formato de cifrado de dispositivos de bloques; se gestiona con cryptsetup. |
| GRUB | Cargador de arranque. |
| ext4 / XFS | Sistemas de archivos; ext4 permite reducción offline, XFS no se puede reducir con las herramientas habituales. |
| swap | Espacio de intercambio; puede contener datos sensibles procedentes de RAM. |
| Snapshot | Instantánea de VM para recuperar un estado anterior. |

# L1 — Debian, RAID1, LVM y cifrado

Fuente: P1-L1, pp. 19–41; vídeo 1, especialmente 9:19–41:15 y 43:41–51:49.

## 1. Crear la máquina virtual

- Crear VM Debian 64 bits, seleccionar ISO y omitir instalación desatendida.
- Añadir dos discos virtuales de igual tamaño, 10 GB cada uno como en el guion (ampliarlos si se necesita escritorio o más servicios).
- Adaptador 1 NAT, adaptador 2 solo anfitrión; misma red privada en todas las VM.
- Para reproducir el esquema de GRUB del vídeo, utilizar arranque BIOS tradicional (EFI desactivado). Si se usa UEFI, requiere un diseño adicional con particiones EFI.
- Arrancar con `Graphical install` o `Install`: ambos permiten el particionado manual. El tipo de instalador no obliga a instalar escritorio.
- Seleccionar idioma, teclado, zona horaria, interfaz primaria `enp0s3` y usuario `davidra` (adaptado a tu laboratorio). Dejar la contraseña de root en blanco si se desea que el primer usuario tenga sudo. La contraseña docente del guion es `practicas,ise`; no reutilizarla fuera del laboratorio.

## 2. Crear particiones y RAID1 desde el instalador

Seleccionar particionado manual. Crear tabla de particiones en cada disco nuevo y dos particiones simétricas:

| Disco | Partición | Tamaño | Destino |
|---|---|---|---|
| sda | sda1 | 500 MB (guion) o 600 MB (vídeo) | RAID de arranque |
| sdb | sdb1 | Igual a sda1 | RAID de arranque |
| sda | sda2 | Espacio restante | RAID de datos |
| sdb | sdb2 | Espacio restante | RAID de datos |

En el esquema BIOS/MBR del vídeo se crean como primarias y se marca el arranque en las primeras particiones; si el instalador usa GPT en BIOS, reservar una partición BIOS Boot según sus indicaciones (los nombres pueden cambiar). Dejar inicialmente sin sistema de archivos o seleccionar uso como volumen físico para RAID según el instalador.

En **Configurar RAID por software**:

1. Crear dispositivo MD, nivel RAID1, 2 dispositivos activos y 0 de reserva.
2. Seleccionar sda1 y sdb1 → `/dev/md0`.
3. Configurar md0 como ext4 con punto de montaje `/boot`.
4. Crear segundo MD RAID1 con sda2 y sdb2 → `/dev/md1`.

`/boot` queda sin cifrar en el diseño mostrado, pero con redundancia. El resto puede cifrarse de dos formas; elegir **una**, no hacer ambas seguidas.

## 3. Opción A: LVM sobre LUKS (esquema principal del guion)

```text
sda1 + sdb1 -> RAID1 md0 -> ext4 -> /boot
sda2 + sdb2 -> RAID1 md1 -> LUKS -> PV -> VG vgraid1
                                              |-- LV raiz -> ext4 -> /
                                              |-- LV hogar -> ext4 -> /home
                                              `-- LV swap -> swap
```

En el instalador:

1. Configurar volúmenes cifrados y seleccionar únicamente md1. No seleccionar md0.
2. Mantener opciones de cifrado por defecto e introducir la frase de paso. El vídeo omite el borrado inicial para ahorrar espacio y tiempo en discos virtuales nuevos; no trasladar automáticamente esa decisión a discos usados.
3. Configurar LVM utilizando el dispositivo cifrado abierto como PV. Crear VG `vgraid1`.
4. Crear los tres LV. El guion (p. 39, según el esquema final) muestra swap de 1 GB, hogar de 500 MB y raíz con el espacio restante. Ajustar si se requiere más espacio.
5. Asignar ext4 a raíz (`/`) y hogar (`/home`); asignar área de intercambio al LV swap.
6. Revisar el diseño antes de escribir cambios y terminar instalación.

Ventaja: una frase de paso desbloquea el contenedor que contiene los tres LV. La swap queda dentro del cifrado.

## 4. Opción B: LUKS sobre LVM (alternativa del vídeo 1)

```text
sda1 + sdb1 -> RAID1 md0 -> ext4 -> /boot
sda2 + sdb2 -> RAID1 md1 -> PV -> VG vgraid1
                                      |-- LV raiz -> LUKS -> ext4 -> /
                                      |-- LV hogar -> LUKS -> ext4 -> /home
                                      `-- LV swap -> LUKS -> swap
```

1. Crear VG directamente sobre md1, sin cifrar md1 primero.
2. Crear los tres LV (ejemplo del vídeo gráfico: raíz 7 GB, hogar 1 GB, swap 200 MB; ajustar a necesidades reales y capacidad disponible).
3. Configurar volúmenes cifrados y seleccionar los tres LV.
4. Introducir las frases de paso y asignar los sistemas de archivos y puntos de montaje sobre los dispositivos **abiertos**, no sobre los LV cifrados directamente.

Ventaja: permite decidir qué LV cifrar y usar claves distintas. Puede requerir varias frases de paso en el arranque. Ninguna de las dos alternativas cifra absolutamente todo el disco: `/boot` queda fuera.

## 5. Finalizar Debian y comprobar

Seleccionar los paquetes necesarios. Para tu Debian GUI conservar el escritorio; para un servidor sin interfaz gráfica, desmarcarlo. Instalar GRUB en `/dev/sda` cuando el instalador pregunte. Retirar ISO y reiniciar.

En BIOS tradicional, instalar también el cargador en el segundo disco para no depender solo del primero:

```bash
sudo grub-install /dev/sdb
sudo update-grub
```

Si GRUB devuelve un error, revisar modo de arranque y tabla de particiones antes de insistir. Comprobaciones:

```bash
lsblk
lsblk -f
cat /proc/mdstat
sudo mdadm --detail /dev/md0
sudo mdadm --detail /dev/md1
sudo pvs
sudo vgs
sudo lvs
findmnt /boot
findmnt /
findmnt /home
swapon --show
```

`lsblk` permite verificar la jerarquía disco → partición → RAID → cifrado → LVM (o el orden alternativo). `[UU]` en `/proc/mdstat` significa que los dos miembros están operativos; esperar a que finalice la sincronización. No simular fallos de disco sin una instantánea y un plan de recuperación.

Si faltan herramientas de consulta:

```bash
sudo apt update
sudo apt install -y mdadm lvm2 cryptsetup
```

Tomar instantánea `P1-L1-Debian`.

# L2 — AlmaLinux: nuevo volumen para /var

Fuente: P1-L2, pp. 4–40; vídeo 2. En el vídeo antiguo se usa CentOS y VG `cl`; el guion de AlmaLinux usa `almalinux`. Comprobar el nombre real con `vgs`.

## 6. Instalación inicial y nuevo disco

Instalar AlmaLinux en una VM nueva mediante particionado automático, preferentemente instalación mínima. Crear usuario administrador. El ejemplo del guion parte de un disco de 8 GB con `/boot`, LV root y LV swap; el nombre exacto de las particiones depende del instalador. Si la versión actual necesita más espacio, aumentar el tamaño del disco.

```bash
lsblk
sudo pvs
sudo vgs
sudo lvs
sudo du -sh /var
df -hT /var
```

Tomar instantánea inicial. Apagar (`sudo poweroff`) y añadir un disco virtual de 4 GB (o mayor si /var lo requiere). Arrancar y comprobar:

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
sudo dnf --setopt=ip_resolve=4 install -y lvm2 e2fsprogs
```

La opción IPv4 es una adaptación de la solución que funcionó en P2; no es un requisito del vídeo.

## 7. Particionar el disco nuevo

Verificar que `/dev/sdb` es el disco vacío añadido y no el disco del sistema.

```bash
sudo fdisk /dev/sdb
```

En el menú interactivo (no son comandos de Bash):

| Tecla | Acción |
|---|---|
| m | Mostrar ayuda. |
| p | Ver tabla actual. |
| n | Nueva partición; primaria si lo pregunta, número 1, sectores inicial y final por defecto. |
| t | Cambiar tipo de partición, opcional: Linux LVM si se desea identificar su uso. |
| w | Escribir cambios y salir. |
| q | Salir sin guardar. |

Comprobar con `lsblk` que existe `/dev/sdb1`.

## 8. Crear PV, ampliar VG y crear LV

```bash
sudo pvcreate /dev/sdb1
sudo pvs
sudo pvdisplay
sudo vgextend almalinux /dev/sdb1
sudo vgs
sudo vgdisplay
sudo lvcreate -n new_var -L 3G almalinux /dev/sdb1
sudo lvs -o +devices
sudo lvdisplay
```

El último argumento de `lvcreate` restringe la asignación al nuevo PV; es una mejora sobre el ejemplo básico del guion, que utiliza `lvcreate -n new_var -L 3G almalinux`. El tamaño de 3 GiB es orientativo: comprobar que caben los datos de `/var` y hay espacio libre suficiente. `-n` indica nombre y `-L` tamaño absoluto.

```text
sda (sistema) -> PV --+
                    +--> VG almalinux -> root, swap, new_var
sdb1 -> PV ---------+                  new_var -> ext4 -> /var
```

## 9. Formatear y montar provisionalmente

Solo sobre el LV nuevo y vacío:

```bash
sudo mkfs -t ext4 /dev/almalinux/new_var
sudo mkdir -p /new_var
sudo mount /dev/almalinux/new_var /new_var
findmnt /new_var
df -hT /new_var
```

`mkfs -t ext4` crea el sistema de archivos, `mount` lo hace accesible. No se monta el PV ni el VG directamente.

## 10. Copiar /var en modo mantenimiento

El guion pide una copia consistente. `cp -a` conserva permisos, propietarios, fechas, enlaces y, cuando es posible, atributos extendidos/contextos. No garantiza por sí solo atomicidad: hay que evitar escrituras concurrentes.

Desde la **consola local** (el modo rescue puede cerrar SSH y solicitar contraseña de root):

```bash
sudo systemctl isolate rescue.target
```

Autenticarse en la consola de mantenimiento como root. Si root no está disponible, resolver ese acceso antes de entrar en rescue. Los siguientes comandos se ejecutan como root (sin sudo):

```bash
systemctl status
findmnt /new_var
# Si no está montado, montar de nuevo:
# mount /dev/almalinux/new_var /new_var
cp -a /var/. /new_var/
sync
ls -laZ /var
ls -laZ /new_var
du -sh /var /new_var
```

Comprobar que no hay procesos de aplicaciones escribiendo en `/var` ni montajes internos inesperados (`findmnt -R /var` cuando /var es un punto de montaje, o revisar `findmnt` completo). Si la copia falla o falta espacio, no continuar.

## 11. Hacer el montaje permanente y conservar respaldo

En lugar de montar dos veces el mismo volumen como en parte de la demostración, se hace el cambio una sola vez. Esto evita ocultar accidentalmente el `/var` antiguo.

Como root, todavía en mantenimiento:

```bash
cp -a /etc/fstab /etc/fstab.p1-l2.bak
umount /new_var
# Comprobar que /var NO es ya un punto de montaje independiente:
mountpoint /var
# Si lo es, detenerse y adaptar la migración al diseño existente.
# Comprobar también que /var_old no existe antes de continuar.
mv /var /var_old
mkdir /var
vi /etc/fstab
```

Añadir una única línea para `/var` (sin duplicarla):

```fstab
/dev/mapper/almalinux-new_var /var ext4 defaults 0 0
```

En `vi`: pulsar `i` para insertar, `Esc` para modo normal y `:wq` para guardar y salir.

```bash
systemctl daemon-reload
findmnt --verify --verbose
mount -a
findmnt /var
lsblk -f
restorecon -RFv /var
ls -laZ /var
sync
reboot
```

Si falla `mount -a`, no reiniciar. Corregir fstab o restaurar el montaje antiguo siguiendo el anexo. `restorecon` ajusta los contextos SELinux; no desactivar SELinux.

## 12. Validación final de L2

```bash
findmnt /var
df -hT /var
lsblk
sudo lvs -o +devices
sudo ls -laZ /var
systemctl --failed
```

El origen de `/var` debe ser el LV nuevo de `almalinux`, no la raíz. Conservar `/var_old` hasta verificar funcionamiento y guardar una copia/instantánea. Solo después, si se necesita espacio, borrar exclusivamente el respaldo antiguo (no `/var`):

```bash
# Opcional y destructivo: verificar antes el respaldo y el montaje.
# sudo rm -rf -- /var_old
```

Guardar instantánea `P1-L2-Alma-LVM`.

# L3 — AlmaLinux: /var en RAID1 cifrado

Fuente: P1-L3, pp. 4–52; vídeo 3. Partir de instalación automática limpia, o restaurar la instantánea anterior a los cambios de L2. No añadir estas órdenes directamente sobre la L2 terminada sin planificar una nueva migración.

## 13. Diseño final

```text
sda -> sistema original (root, swap, /boot)

sdb1 ----+
         +-> md0 (RAID1) -> PV -> VG vg_raid1 -> LV new_var
sdc1 ----+                                        |
                                                 LUKS
                                                  |
                                    vg_raid1-new_var_crypt
                                                  |
                                                 XFS -> /var
```

Crear VG independiente garantiza que `/var` se aloje en el RAID y no en un PV del disco original. El vídeo y guion muestran por qué ampliar el VG `almalinux` no garantiza esa ubicación por sí mismo.

## 14. Añadir dos discos y descargar herramientas

Apagar la VM y añadir dos discos iguales, vacíos. El guion propone 2 GB por disco y LV de 1.8 GiB; aumentar ambos si los datos de `/var` no caben. Arrancar:

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
ip addr
ping -c 4 8.8.8.8
ping -c 4 google.com
sudo dnf search cryptsetup
sudo dnf --setopt=ip_resolve=4 install -y mdadm lvm2 cryptsetup xfsprogs
```

Si la interfaz NAT está desactivada, comprobar `nmcli device status` y activar con `sudo nmcli device connect enp0s3`. No cambiar la configuración de red si ya funciona.

## 15. Particionar los discos

```bash
sudo fdisk /dev/sdb
sudo fdisk /dev/sdc
```

En cada menú: `p`, `n`, aceptar número y sectores por defecto (primaria si se pregunta), `p`, `w`. Opcionalmente marcar tipo Linux RAID con `t` según la tabla de particiones. Comprobar:

```bash
lsblk
```

Deben existir sdb1 y sdc1; no tocar sda.

## 16. Crear RAID1 con mdadm

```bash
sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/sdb1 /dev/sdc1
cat /proc/mdstat
sudo mdadm --detail /dev/md0
```

Aceptar la confirmación solo si los miembros son los discos nuevos. `--create` crea el array, `--level=1` selecciona mirroring y `--raid-devices=2` indica dos miembros activos. Esperar a que termine la sincronización.

Comprobar información de ensamblado persistente:

```bash
sudo mdadm --detail --scan
sudo cat /etc/mdadm.conf
```

Si el archivo no existe o no contiene el array, añadir la línea `ARRAY` real que devuelve el primer comando, sin sobrescribir ni duplicar otras entradas. Esta comprobación de persistencia es un refuerzo de la guía; en el vídeo se verifica finalmente el montaje tras reiniciar.

## 17. Crear LVM sobre el RAID

```bash
sudo pvcreate /dev/md0
sudo pvs
sudo vgcreate vg_raid1 /dev/md0
sudo vgs
sudo lvcreate -n new_var -L 1.8G vg_raid1
sudo lvs -o +devices
```

A diferencia de `vgextend` (L2), `vgcreate` crea un grupo nuevo. El tamaño de 1.8G es el del guion; comprobar espacio antes de usarlo y ampliarlo si es insuficiente.

## 18. Cifrar y abrir el LV

El vídeo menciona `shred` como sobrescritura previa de datos, pero lo omite en la demostración. No es necesario ejecutarlo para reproducir este laboratorio sobre discos nuevos. En discos usados y almacenamiento virtual/SSD, una sobrescritura no garantiza eliminación de todas las copias anteriores.

```bash
sudo cryptsetup luksFormat /dev/vg_raid1/new_var
```

Es destructivo. Confirmar con `YES` cuando lo solicite, introducir la frase de paso y repetirla. No escribir claves directamente en la línea de comandos.

```bash
sudo cryptsetup luksOpen /dev/vg_raid1/new_var vg_raid1-new_var_crypt
sudo cryptsetup status vg_raid1-new_var_crypt
lsblk -f
```

El dispositivo abierto aparece como `/dev/mapper/vg_raid1-new_var_crypt`. **Formatear únicamente este dispositivo abierto**, no `/dev/vg_raid1/new_var`, pues se dañaría LUKS.

## 19. Configurar crypttab para el arranque

Obtener el UUID LUKS (no el UUID del sistema de archivos XFS):

```bash
sudo cryptsetup luksUUID /dev/vg_raid1/new_var
sudo blkid /dev/vg_raid1/new_var
sudo blkid | grep crypto
```

El guion muestra `blkid | grep crypto > /etc/crypttab` como paso intermedio antes de editar. No usar esa redirección: sobrescribiría otras entradas y su salida no es directamente válida como crypttab.

```bash
sudo nano /etc/crypttab
```

Añadir la línea, sustituyendo `UUID_REAL_LUKS` por el UUID obtenido:

```crypttab
vg_raid1-new_var_crypt UUID=UUID_REAL_LUKS none luks
```

`none` indica que no se suministra archivo de clave; el sistema solicitará la frase de paso. `luks` explicita el formato. No duplicar entradas.

## 20. Crear XFS y montar temporalmente

```bash
sudo mkfs -t xfs /dev/mapper/vg_raid1-new_var_crypt
sudo mkdir -p /new_var
sudo mount /dev/mapper/vg_raid1-new_var_crypt /new_var
findmnt /new_var
df -hT /new_var
```

El guion de L3 utiliza XFS; L2 utiliza ext4. Si el tamaño del volumen es demasiado pequeño para XFS o para los datos, ampliar el almacenamiento antes de continuar.

## 21. Migrar /var y configurar fstab

Desde consola local:

```bash
sudo systemctl isolate rescue.target
```

Autenticarse como root; comprobar acceso al volumen abierto y que sigue montado. Si no está abierto, abrirlo con `cryptsetup luksOpen` como antes; si no está montado, montarlo en `/new_var`.

```bash
systemctl status
findmnt /new_var
cp -a /var/. /new_var/
sync
ls -laZ /var
ls -laZ /new_var
du -sh /var /new_var
cp -a /etc/fstab /etc/fstab.p1-l3.bak
umount /new_var
mountpoint /var
```

Continuar únicamente si `/var` pertenece a la raíz, no hay montajes internos que interfieran y `/var_old` no existe:

```bash
mv /var /var_old
mkdir /var
vi /etc/fstab
```

Añadir:

```fstab
/dev/mapper/vg_raid1-new_var_crypt /var xfs defaults 0 0
```

```bash
systemctl daemon-reload
findmnt --verify --verbose
mount -a
findmnt /var
restorecon -RFv /var
sync
reboot
```

Introducir la frase de paso de LUKS en el arranque. No reiniciar si la validación del montaje falla.

## 22. Comprobar RAID, cifrado y montaje

```bash
lsblk -f
cat /proc/mdstat
sudo mdadm --detail /dev/md0
sudo pvs
sudo vgs
sudo lvs -o +devices
sudo cryptsetup status vg_raid1-new_var_crypt
findmnt /var
df -hT /var
systemctl --failed
```

Debe verse `/var` en XFS sobre un dispositivo `crypt`, sobre `new_var`, en `vg_raid1`, sobre RAID1. El arranque del sistema original sigue dependiendo de sda: solo /var está replicado y cifrado.

### 22.1. Advertencia sobre swap y respaldo antiguo

El vídeo 3 termina advirtiendo que swap no cifrada puede recibir información sensible. Para comprobarla:

```bash
swapon --show
free -h
```

Como opción de laboratorio, si hay RAM suficiente y se acepta perder capacidad de intercambio, `sudo swapoff -a` desactiva la swap activa. Para hacerlo permanente habría que revisar también las entradas swap de `/etc/fstab` y otras fuentes de activación. La alternativa es configurar swap cifrada. Desactivarla no borra los datos previamente escritos.

Asimismo, `/var_old` puede conservar datos sin cifrar. Mantenerlo durante la validación y gestionar su eliminación y las copias de seguridad de forma segura una vez comprobado el nuevo montaje. El cifrado de `/var` por sí solo no garantiza cumplimiento normativo ni cifra todos los datos del sistema.

Guardar instantánea `P1-L3-Alma-RAID1-LUKS`.

# Red y usuarios

Fuente: ISE-P1-InstSOyRAID, pp. 6–8. La configuración de IP se adapta a la utilizada posteriormente en P2.

## 23. Red de VirtualBox y Debian

Adaptador 1 NAT (DHCP); adaptador 2 host-only, anfitrión `192.168.56.1/24`. Reservar IP estáticas fuera del rango DHCP. En Debian GUI usar `.103`; en Alma `.104`. Si se crean otras VM, asignar direcciones diferentes.

Desde la consola local Debian:

```bash
lspci | grep Ether
ip -br addr
sudo apt update
sudo apt install -y netplan.io
sudo mkdir -p /etc/netplan
sudo nano /etc/netplan/00-installer-config.yaml
```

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

```bash
sudo chmod 600 /etc/netplan/00-installer-config.yaml
sudo netplan generate
sudo systemctl enable --now systemd-networkd
# Si gestionan esas mismas interfaces, desactivar los servicios anteriores:
sudo systemctl disable --now networking
# Solo si NetworkManager está instalado y se ha decidido sustituirlo:
# sudo systemctl disable --now NetworkManager
sudo netplan apply
ip -br addr
ip route
```

Revisar antes otros YAML de `/etc/netplan` para evitar conflictos. No asignar puerta de enlace a enp0s8: NAT proporciona la ruta exterior. Si se usa NetworkManager para otras interfaces, no desactivarlo indiscriminadamente.

## 24. Red de AlmaLinux

```bash
nmcli device status
nmcli connection show
```

Si la conexión de enp0s8 se llama `Wired connection 1` (como en P2):

```bash
sudo nmcli connection modify "Wired connection 1" ipv4.method manual ipv4.addresses 192.168.56.104/24 ipv4.gateway "" ipv4.never-default yes connection.autoconnect yes
sudo nmcli connection up "Wired connection 1"
```

Si no existe un perfil para esa interfaz, crear uno en lugar del paso anterior:

```bash
sudo nmcli connection add type ethernet ifname enp0s8 con-name enp0s8 ipv4.method manual ipv4.addresses 192.168.56.104/24 ipv4.never-default yes connection.autoconnect yes
sudo nmcli connection up enp0s8
```

Comprobar en ambos:

```bash
ip addr
ip route
ping -c 4 192.168.56.1
ping -c 4 8.8.8.8
ping -c 4 google.com
```

Desde Debian probar `ping -c 4 192.168.56.104`; desde Alma `ping -c 4 192.168.56.103`. Desde PowerShell: `ping 192.168.56.103` y `ping 192.168.56.104`. Si Windows no responde a ICMP entrante, revisar su cortafuegos sin desactivarlo entero.

## 25. Crear usuario y dar permisos

Si no se creó durante la instalación, como root:

```bash
useradd -m davidra
passwd davidra
```

AlmaLinux:

```bash
usermod -aG wheel davidra
visudo
```

Debian (si es necesario):

```bash
usermod -aG sudo davidra
```

En Alma, comprobar primero si `wheel` ya está autorizado en sudoers; normalmente basta pertenecer a ese grupo. El guion también presenta la autorización explícita `davidra ALL=(ALL) ALL` mediante `visudo` (no editar sudoers directamente con un editor sin validación). Cerrar sesión y volver a entrar para aplicar cambios de grupos:

```bash
id
sudo -l
```

Si falta `/usr/sbin` en PATH (mencionado en el guion de Debian):

```bash
export PATH="$PATH:/usr/sbin"
```

# Resumen de comandos y opciones

## 26. Inspección y administración

| Comando / opción | Función |
|---|---|
| `man comando` | Manual del comando. |
| `man 5 fstab` / `man 5 crypttab` | Formato de archivos de configuración (sección 5). |
| `lsblk` | Árbol de dispositivos de bloques. |
| `lsblk -f` | Sistemas de archivos, UUID y montajes. |
| `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS` | Seleccionar columnas de salida. |
| `ls -l` | Listado detallado. |
| `ls -a` | Incluye entradas ocultas. |
| `ls -Z` | Contextos de seguridad SELinux. |
| `ls -laZ /var` | Combina las tres opciones. |
| `ls -R` | Listado recursivo. |
| `blkid` | Identificadores y tipos de dispositivos. |
| `grep crypto` | Filtra líneas que contienen crypto. |
| `>` | Redirige salida y sobrescribe el archivo. |
| `>>` | Añade salida al final de un archivo. |
| `\|` | Tubería: pasa stdout al siguiente comando. |
| `df -hT` | Capacidad y uso de sistemas de archivos, formato legible y tipo. |
| `du -sh /var` | Estimación resumida y legible del espacio ocupado. |
| `findmnt /var` | Comprueba el montaje de /var. |
| `mountpoint /var` | Indica si es un punto de montaje (código 0 si lo es). |
| `sudo` | Ejecuta con privilegios según sudoers. |
| `sudo -l` | Lista privilegios sudo. |
| `systemctl status` | Estado del sistema o unidad indicada. |
| `systemctl isolate rescue.target` | Cambia a modo mantenimiento. Puede cerrar conexiones. |
| `systemctl daemon-reload` | Recarga configuración de unidades y generadores. |
| `systemctl --failed` | Unidades fallidas. |
| `poweroff` / `reboot` | Apaga / reinicia. |

## 27. Particionado, LVM y RAID

| Comando / opción | Función |
|---|---|
| `fdisk /dev/sdb` | Editor interactivo de particiones. |
| `m`, `n`, `p`, `w`, `q` | Ayuda, nueva, imprimir, guardar, salir sin cambios. |
| `lvm` | Consola interactiva LVM; también pueden ejecutarse órdenes por separado. |
| `pvs`, `vgs`, `lvs` | Resumen de PV, VG y LV respectivamente. |
| `pvdisplay`, `vgdisplay`, `lvdisplay` | Información detallada de cada capa. |
| `pvcreate /dev/sdb1` | Inicializa una partición como PV. |
| `vgextend almalinux /dev/sdb1` | Añade un PV a un VG existente. |
| `vgcreate vg_raid1 /dev/md0` | Crea un nuevo VG sobre el RAID. |
| `lvcreate -n new_var -L 3G almalinux` | Crea LV llamado new_var de 3 GiB. |
| `lvcreate -n` | Nombre del LV. |
| `lvcreate -L` | Tamaño absoluto en bytes o unidades (p. ej. G). |
| `lvcreate -l` | Tamaño en extensiones lógicas; admite porcentajes, p. ej. `100%FREE`. |
| `lvcreate -s` | Crea snapshot (opción comentada en vídeo 2, no necesaria en P1). |
| `lvs -o +devices` | Añade columna de dispositivos físicos al listado. |
| `mdadm --create` | Crea un array MD nuevo. |
| `mdadm --level=1` | Define RAID1. |
| `mdadm --raid-devices=2` | Número de miembros activos. |
| `mdadm --detail /dev/md0` | Muestra estado detallado del array. |
| `mdadm --detail --scan` | Genera información de arrays detectados para configuración. |
| `cat /proc/mdstat` | Estado de RAID software y sincronización. |

## 28. Sistemas de archivos y migración

| Comando / opción | Función |
|---|---|
| `mkfs -t ext4 dispositivo` | Formatea como ext4. |
| `mkfs -t xfs dispositivo` | Formatea como XFS. |
| `mkdir -p directorio` | Crea directorio y padres necesarios. |
| `mount dispositivo directorio` | Monta el sistema de archivos. |
| `mount -a` | Intenta montar entradas de fstab aplicables. No desmonta montajes anteriores. |
| `umount /new_var` | Desmonta el punto indicado. |
| `cp -a /var/. /new_var/` | Copia el contenido completo conservando atributos; incluye ocultos. |
| `cp -a` | Modo archivo: recursión y preservación de atributos. |
| `mv /var /var_old` | Renombra el directorio antiguo (si no está montado). |
| `restorecon -RFv /var` | R: recursivo; F: fuerza restauración completa del contexto; v: detallado. |
| `sync` | Solicita escritura de datos pendientes al almacenamiento. |
| `findmnt --verify --verbose` | Revisa la tabla de montajes y muestra detalles. |
| `rm -rf -- /var_old` | Eliminación recursiva forzada del respaldo; solo tras verificar y guardar copia. |
| `vi`, `i`, `Esc`, `:wq`, `:q!` | Editor, insertar, modo normal, guardar/salir, salir sin guardar. |

### Los seis campos de `/etc/fstab`

Ejemplo: `/dev/mapper/almalinux-new_var /var ext4 defaults 0 0`

| Campo | Función |
|---|---|
| 1. Dispositivo | Ruta o UUID del sistema de archivos. |
| 2. Punto de montaje | Directorio donde se accede a él. |
| 3. Tipo | ext4, xfs, swap, etc. |
| 4. Opciones | `defaults` utiliza opciones habituales de montaje. |
| 5. dump | 0 = no incluir mediante dump. |
| 6. pass | Orden de comprobación fsck al arranque; 0 = no comprobar mediante ese mecanismo. |

El guion utiliza `0 0` para ambos casos. No confundir los dos últimos campos con prioridades genéricas de backup: el sexto corresponde a fsck.

## 29. Cifrado y swap

| Comando / opción | Función |
|---|---|
| `cryptsetup luksFormat dispositivo` | Inicializa contenedor LUKS; destruye el contenido anterior. |
| `cryptsetup luksOpen dispositivo nombre` | Desbloquea el contenedor y crea el mapper. |
| `cryptsetup luksClose nombre` | Cierra el mapper (solo cuando ya no está en uso). |
| `cryptsetup luksUUID dispositivo` | Muestra el UUID del contenedor cifrado. |
| `cryptsetup status nombre` | Estado del dispositivo desbloqueado. |
| `shred` | Sobrescritura; comentada, no ejecutada en el vídeo 3. Limitaciones en SSD, VM y almacenamiento con snapshots. |
| `swapon --show` | Lista áreas de intercambio activas. |
| `swapoff -a` | Desactiva todas las áreas de intercambio activas; requiere RAM suficiente. |

### Campos de `/etc/crypttab`

`vg_raid1-new_var_crypt UUID=UUID_REAL_LUKS none luks`

1. Nombre del mapper que se crea.
2. Identificador del dispositivo cifrado original (UUID LUKS).
3. Archivo de clave, o `none` para pedir contraseña.
4. Opciones, aquí `luks`.

**Diferencia esencial:** crypttab abre el contenedor cifrado; fstab monta el sistema de archivos del dispositivo abierto. El UUID LUKS no es el UUID del XFS interior.

## 30. Red, usuarios y paquetes

| Comando / opción | Función |
|---|---|
| `ip addr`, `ip -br addr` | Direcciones; `-br` formato breve. |
| `ip route` | Tabla de rutas. |
| `ping -c 4 destino` | Envía cuatro peticiones ICMP en Linux. |
| `lspci` | Dispositivos PCI. |
| `nmcli connection show` | Perfiles de NetworkManager. |
| `nmcli connection modify` / `up` | Modifica perfil / activa perfil. |
| `netplan generate` / `apply` | Genera configuración / la aplica. |
| `useradd -m` | Crea usuario y directorio personal. |
| `passwd usuario` | Establece contraseña. |
| `usermod -aG grupo usuario` | Añade a grupo suplementario sin quitar los anteriores. |
| `visudo` | Edita sudoers validando sintaxis. |
| `apt update` | Actualiza índices de paquetes Debian. |
| `apt install -y paquete` | Instala y responde afirmativamente a confirmaciones. |
| `dnf search paquete` | Busca paquetes en repositorios. |
| `dnf install -y paquete` | Instala paquetes en AlmaLinux. |
| `dnf --setopt=ip_resolve=4 install ...` | Fuerza IPv4 para descargas DNF. Adaptación de P2. |
| `grub-install /dev/sdb` | Instala cargador en segundo disco (esquema BIOS). |
| `update-grub` | Regenera configuración de GRUB en Debian. |

## 31. Repaso: diferencias entre lecciones

| Característica | L1 | L2 | L3 |
|---|---|---|---|
| Sistema | Debian | AlmaLinux | AlmaLinux |
| RAID | Dos RAID1 | No se añade RAID | RAID1 para /var |
| LVM | Tres LV | Amplía VG existente | Nuevo VG independiente |
| Cifrado | LVM sobre LUKS o alternativa inversa | No | LUKS sobre LV |
| Sistema de archivos nuevo | ext4 y swap | ext4 | XFS |
| Archivos clave | Configurados por instalador | fstab | crypttab y fstab |
| Comprobación | lsblk, mdstat | findmnt /var | mdstat, cryptsetup status, findmnt /var |

## 32. Recuperación si falla la migración de /var

Si falla el montaje y aún se está en consola de mantenimiento, no reiniciar. Si `/var_old` contiene el directorio original, verificar primero `findmnt /var` y desmontar `/var` si está montado. Restaurar el fstab respaldado correspondiente a la lección, retirar el punto de montaje vacío con `rmdir /var` (si no está vacío, detenerse e investigar), y mover `/var_old` de nuevo a `/var`. Validar con `findmnt --verify --verbose` y `restorecon -RFv /var`. En L3 revisar también crypttab; no eliminar entradas ajenas. Si el arranque falla y no se puede recuperar de forma segura, restaurar la instantánea inicial. No ejecutar `mkfs` para arreglar un montaje fallido.

# Fuentes

- `ISE-P1-InstSOyRAID.pdf`: guion general 2026–2027; pp. 5–9 (instalación, red, usuarios y escenarios).
- `P1-L1.pdf`: pp. 19–41 (diseño RAID, LVM, cifrado, comprobación y snapshots).
- `P1-L2.pdf`: pp. 5–7 (usuarios), 8–30 (particionado y LVM), 31–40 (migración de /var).
- `P1-L3.pdf`: pp. 5–35 (RAID y LVM), 36–45 (cifrado), 46–52 (migración y comprobación).
- [Vídeo 1](https://www.youtube.com/watch?v=-IJnMOTmGSQ): transcripción aportada `Texto pegado.txt`; dos diseños de cifrado, instalación y GRUB.
- [Vídeo 2](https://www.youtube.com/watch?v=_mzjkO7fM_8): transcripción aportada `Texto pegado (2).txt`; fdisk, LVM, ext4, rescue, copia y fstab.
- [Vídeo 3](https://www.youtube.com/watch?v=VYPEty85QKw&t=36s): transcripción aportada `Texto pegado (3).txt`; mdadm, LUKS, XFS, crypttab, swap.

Las transcripciones automáticas contienen errores de reconocimiento de nombres y opciones. Se han contrastado con los PDF; no se afirma haber visto la pantalla de los vídeos ni haber probado los comandos de nuevo. Los pasos de comprobación, seguridad y recuperación añadidos están diferenciados del procedimiento docente cuando modifican su ejecución. Consultar `man` en la distribución instalada para verificar opciones dependientes de versión.
