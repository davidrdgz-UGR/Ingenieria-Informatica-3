# P1 · Repaso para el examen práctico de IS

[Guía detallada con capturas y recuperación de errores](Guia-P1-Detallada.md) · [Guion general](ISE-P1-InstSOyRAID.pdf)

**Primero identifica qué te piden.** Intenta escribir la secuencia de memoria antes de mirar los comandos.

| Si el enunciado pide… | Orden que debes recordar |
|---|---|
| [P1.1](P1.1/P1-L1.pdf) · Instalar Debian con redundancia | Dos discos → dos RAID1 → arranque separado → cifrado de datos → LVM |
| [P1.2](P1.2/P1-L2.pdf) · Dar más espacio a /var | Partición → PV → **vgextend** → LV → ext4 → copiar y montar |
| [P1.3](P1.3/P1-L3.pdf) · Proteger /var ante fallo de disco y lectura sin clave | Dos particiones → RAID1 → PV → **vgcreate** → LV → LUKS → XFS → copiar y montar |

**Antes de tocar discos** toma una instantánea. P1.2 y P1.3 parten por separado de AlmaLinux base. Los ejemplos usan una consola local como root (`sudo -i`). Adapta los nombres a tu salida. Ejecuta los pasos de creación y formateo solo en dispositivos vacíos.

## 1. Reconocer el sistema en 30 segundos

```bash
lsblk -f                       # Árbol, sistemas de archivos, UUID y montajes
findmnt -T /var                # ¿Está dentro de / o en un volumen propio?
df -hT /var                    # Tipo y espacio disponible
pvs                            # PV, dispositivos que aportan espacio
vgs                            # VG, grupos y espacio libre (VFree)
lvs -o +devices                # LV, volúmenes y dispositivos que los soportan
cat /proc/mdstat               # Estado de los RAID y sincronización
```

Si te piden crear un administrador en Alma, ejecuta como root `useradd -m usuario`, `passwd usuario` y `visudo`. Añade `usuario ALL=(ALL) ALL`. Desde esa cuenta, `sudo whoami` debe devolver `root`.

## 2. P1.1 · Debian desde el instalador

1. **VirtualBox.** Dos discos de 10 GiB, NAT y solo anfitrión. Arranca la ISO y selecciona la interfaz NAT. Crea el usuario con nombre e iniciales de apellidos.
2. **Particionado manual.** En cada disco reserva 1 MiB para BIOS si usas BIOS con GPT. Crea una partición de unos 500 MB y otra con el resto. Marca ambas como volúmenes físicos para RAID.
3. **RAID por software.** Crea dos RAID1, cada uno con 2 activos y 0 de reserva. Empareja pequeña con pequeña y grande con grande.
4. **RAID pequeño.** Formatea en ext4 y monta en `/boot`.
5. **RAID grande.** Configura el cifrado, desbloquéalo y usa el dispositivo abierto como PV de LVM. Crea el VG y tres LV. Ejemplo del guion: `home` de 1 G para `/home`, `swap` de 500 M y `root` con el resto para `/`. Usa ext4 en raíz y hogar.
6. **Arranque.** Instala GRUB, retira la ISO, reinicia y desbloquea el volumen.

```bash
lsblk                         # Sigue las capas desde los discos hasta los montajes
cat /proc/mdstat              # Dos RAID1 con [UU]
findmnt /boot
findmnt /
findmnt /home
swapon --show                 # Swap activa
```

**Pregunta de interpretación.** En tu [Debian de consola](P1.1/extra/caps/cap7-1.png) aparece `raid1 → crypt → lvm` porque cifras el conjunto antes de dividirlo. En tu [Debian gráfica](P1.1/extra/caps/cap7-2.png) aparece `raid1 → lvm → crypt` porque cifras cada LV por separado.

## 3. P1.2 · Añadir un disco de 4 GiB y crear un LV de 3 GiB

**Dentro de fdisk** usa `n` para crear, Enter para aceptar los valores por defecto, `p` para revisar y `w` para guardar. Con `q` sales sin guardar.

```bash
fdisk /dev/sdb
lsblk                         # Debe existir sdb1
pvcreate /dev/sdb1
pvs
vgextend almalinux /dev/sdb1  # El grupo ya existe
vgs                           # Comprueba VFree antes de crear el LV
lvcreate -L 3G -n new_var almalinux /dev/sdb1
lvs -o +devices               # Comprueba nombre y ubicación
mkfs.ext4 /dev/almalinux/new_var
```

**Trampa de tus capturas.** El LV se llama [new_vaar](P1.2/caps/cap5.png). Si aparece «device does not exist», mira `lvs` y corrige la ruta. Termina con el apartado 5.

## 4. P1.3 · Dos discos de 2 GiB, RAID1 y cifrado

Parte de Alma base. Si faltan herramientas, instala `dnf install mdadm lvm2 cryptsetup xfsprogs`.

### A. Crear el espejo

```bash
fdisk /dev/sdb                # n → Enter según proceda → p → w
fdisk /dev/sdc                # Repite en el segundo disco
lsblk                         # Comprueba sdb1 y sdc1
mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/sdb1 /dev/sdc1
cat /proc/mdstat
mdadm --detail /dev/md0
```

Espera a que termine la sincronización. **[UU]** indica que ambos miembros están activos. **[U_]** indica un espejo degradado. Capacidad útil aproximada de dos discos de 2 GiB en RAID1: **2 GiB**.

### B. Crear LVM sobre el espejo

```bash
pvcreate /dev/md0             # Un único PV sobre el RAID
vgcreate vg_raid1 /dev/md0    # Grupo nuevo
lvcreate -L 1.8G -n new_var vg_raid1
lvs -o +devices
```

### C. Cifrar → abrir → formatear → configurar el desbloqueo

```bash
cryptsetup luksFormat /dev/vg_raid1/new_var
cryptsetup luksOpen /dev/vg_raid1/new_var vg_raid1-new_var_crypt
cryptsetup status vg_raid1-new_var_crypt
mkfs.xfs /dev/mapper/vg_raid1-new_var_crypt
cryptsetup luksUUID /dev/vg_raid1/new_var
vi /etc/crypttab
```

Añade esta línea sustituyendo `UUID_LUKS` por el valor anterior. Conserva las demás entradas.

```text
vg_raid1-new_var_crypt UUID=UUID_LUKS none luks
```

**Regla de examen.** El LV contiene LUKS. El dispositivo abierto en `/dev/mapper/` contiene XFS. Aplicar `mkfs` al LV directamente destruiría el cifrado. Para volver a abrir un volumen existente basta con `luksOpen`.

## 5. Final común de P1.2 y P1.3 · Migrar /var

**Memoriza** rescate → montaje temporal → copia → desmontaje → fstab → cambio de directorio → montaje → verificación.

1. Desde la consola local ejecuta `du -shx /var` y `systemctl isolate rescue.target`. Vuelve a entrar como root si lo pide. Ejecuta `cd /` y `mkdir -p /new_var`.
2. Elige solo el montaje de tu ejercicio.

| Ejercicio | Comando |
|---|---|
| P1.2 | `mount /dev/almalinux/new_var /new_var` |
| P1.3 | `mount /dev/mapper/vg_raid1-new_var_crypt /new_var` |

3. Comprueba con `findmnt /new_var` y `df -h /new_var` que el volumen correcto está montado y tiene espacio. Copia el contenido, incluidos los ocultos, conservando permisos y atributos.

```bash
cp -a /var/. /new_var/
ls -laZ /new_var
diff -qr /var /new_var        # Revisa diferencias antes de seguir
umount /new_var
cp -a /etc/fstab /etc/fstab.pre-var
vi /etc/fstab
```

4. Añade **una** línea a fstab según el ejercicio. En vi usa `i` para editar, Esc y `:wq` para guardar.

| Ejercicio | Línea de /etc/fstab |
|---|---|
| P1.2 | `/dev/mapper/almalinux-new_var /var ext4 defaults 0 0` |
| P1.3 | `/dev/mapper/vg_raid1-new_var_crypt /var xfs defaults 0 0` |

5. Ejecuta `systemctl daemon-reload` y `findmnt --verify --verbose`. Continúa solo si la tabla es válida, `findmnt --mountpoint /var` no muestra un montaje propio y `/var_old` no existe. Ejecuta cada orden por separado y detente si falla.

```bash
cd /
mv /var /var_old
mkdir /var
mount /var                    # Lee la entrada de fstab
findmnt /var                  # Verifica origen y tipo antes de seguir
restorecon -RFv /var          # Restaura los contextos SELinux
df -hT /var
```

6. Reinicia y repite `lsblk -f` y `findmnt /var`. Conserva `/var_old` hasta validar los datos y el arranque. En P1.3 comprueba también `cat /proc/mdstat`. En tu [captura final](P1.3/caps/cap10.png) el RAID aparece como `md127`. Usa su nombre actual con `mdadm --detail`.

## 6. Simulacro rápido · Tapa las respuestas

1. ¿Cómo averiguas si /var ocupa espacio en la raíz o tiene un LV propio?
2. ¿Qué orden cambia entre ampliar un grupo existente y crear uno nuevo?
3. ¿Sobre qué dispositivo ejecutas pvcreate en cada ejercicio de Alma?
4. ¿Qué diferencia hay entre crypttab y fstab?
5. ¿Por qué se usa `cp -a /var/.` en modo rescate?
6. ¿Qué comprobarías si tras reiniciar no aparece md0?
7. ¿Qué pasa si borras un fichero de un RAID1? ¿Lo recuperas del otro disco?

<details>
<summary>Ver respuestas</summary>

1. `findmnt -T /var` identifica el montaje que contiene la ruta. Si TARGET es `/`, comparte la raíz. Si es `/var`, consulta SOURCE y `lsblk` para identificar el dispositivo.
2. `vgextend` añade un PV a un VG existente. `vgcreate` crea el VG.
3. P1.2 usa `/dev/sdb1`. P1.3 usa el espejo completo `/dev/md0`.
4. `crypttab` desbloquea LUKS y crea el dispositivo abierto. `fstab` monta el sistema de archivos en su directorio.
5. Rescate reduce las escrituras mientras copias. `-a` conserva atributos y `/var/.` copia el contenido, incluidos los ocultos, sin anidar otro directorio var.
6. `cat /proc/mdstat`, `lsblk` y `mdadm --detail` sobre el nombre actual. Comprueba los miembros antes de concluir que falta el RAID.
7. El borrado se replica en ambos discos. Para recuperar el fichero necesitas una copia previa.

</details>
