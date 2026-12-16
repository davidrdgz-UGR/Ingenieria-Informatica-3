# IS · P1 | Instalación, LVM, RAID1 y cifrado

[Guion general](ISE-P1-InstSOyRAID.pdf) · [P1.1 Debian](P1.1/P1-L1.pdf) · [P1.2 AlmaLinux y LVM](P1.2/P1-L2.pdf) · [P1.3 AlmaLinux y RAID1](P1.3/P1-L3.pdf)

| Sesión | Punto de partida | Objetivo |
|---|---|---|
| P1.1 | Debian 13, dos discos de 10 GiB o más | Arrancar desde RAID1 y separar raíz, hogar y swap |
| P1.2 | AlmaLinux base + un disco de 4 GiB | Mover `/var` a un volumen ext4 de 3 GiB |
| P1.3 | AlmaLinux **base** + dos discos de 2 GiB | Mover `/var` a un volumen XFS cifrado sobre RAID1 |

**Si ya hiciste la práctica**, empieza por las comprobaciones del final. Los pasos de creación son para discos virtuales vacíos. Repetir `mkfs`, `luksFormat` o la creación del RAID puede destruir datos. Toma una instantánea antes de cada sesión y comprueba los nombres con `lsblk -f`.

## 1. P1.1 · Instalar Debian en VirtualBox

### 1.1. Preparar la máquina

1. Crea una VM Debian de 64 bits, selecciona la ISO y omite la instalación desatendida. Asigna al menos 2 GiB de RAM para reproducir el ejemplo con escritorio.
2. En **Almacenamiento**, conecta dos discos virtuales al controlador SATA. Tus capturas muestran 10 + 10 GiB en consola y 20 + 10 GiB en la VM gráfica. El espejo queda limitado por el disco menor.
3. Configura el adaptador 1 en NAT y el 2 en solo anfitrión. Arranca con **Install** o **Graphical install** y elige `enp0s3` como interfaz principal si corresponde al NAT.
4. Selecciona idioma, teclado y nombre de máquina. El guion pide el primer nombre y las iniciales de los apellidos para el usuario. Dejar vacía la contraseña de root en Debian permite administrar con sudo desde el primer usuario.

[VM de consola](P1.1/extra/caps/cap1.png) · [VM gráfica](P1.1/extra/caps/cap2.png) · [Interfaz de red](P1.1/extra/caps/cap3.png)

### 1.2. Particionar y crear los dos espejos

En **Particionado de discos → Manual**, crea una tabla en cada disco vacío. Para el esquema BIOS con GPT de las diapositivas 22–39, reserva 1 MiB para arranque BIOS en cada disco. Las capturas usan particiones primarias sin esa reserva. Si usas UEFI necesitarás una partición de sistema EFI.

| En cada disco | Usar como | Resultado al emparejarlas |
|---|---|---|
| Unos 500–600 MB | Volumen físico para RAID | RAID1 para `/boot` |
| Resto del disco menor, mismo tamaño en ambos | Volumen físico para RAID | RAID1 para los datos |

1. Entra en **Configurar RAID por software → Crear dispositivo MD → RAID1**.
2. Indica **2 dispositivos activos y 0 de reserva**. Selecciona las dos particiones pequeñas, una de cada disco.
3. Repite con las dos grandes. Termina la configuración de RAID.
4. Sobre el RAID pequeño selecciona **ext4** y punto de montaje `/boot`. Identifícalo por tamaño, ya que el número de MD puede variar.

[Particionado manual](P1.1/extra/caps/cap4.png) · [Dos RAID creados](P1.1/extra/caps/cap5.png)

### 1.3. Cifrar y crear los volúmenes

**Ruta del guion y de tu Debian de consola** — RAID grande → LUKS → LVM.

1. Marca el RAID grande como **volumen físico para cifrado**. En **Configurar los volúmenes cifrados**, créalo y guarda la frase de paso fuera de la bitácora.
2. Usa el dispositivo desbloqueado como **volumen físico para LVM**. En **Configurar el gestor de volúmenes lógicos**, crea un grupo llamado, por ejemplo, `vg_crypt_raid1`.
3. Crea primero `home` y `swap`, y deja el espacio restante para `root`. La diapositiva 39 propone 1 G para hogar y 500 M para swap. Tus capturas usan tamaños distintos.
4. Asigna ext4 a `root` con montaje en `/` y a `home` con montaje en `/home`. Configura `swap` como área de intercambio.

**Variante de tu Debian gráfica** — RAID grande → LVM → LUKS por volumen. Crea el grupo sobre el RAID, crea los tres volúmenes y cifra cada uno por separado. Asigna los sistemas de archivos y la swap a los dispositivos desbloqueados. Elige una sola ruta.

[Comparación en el instalador](P1.1/extra/caps/cap6.png)

### 1.4. Terminar y comprobar

Finaliza el particionado, revisa el resumen y confirma la escritura. Selecciona las utilidades estándar y, para la variante gráfica, el escritorio. Instala GRUB en el disco de arranque, retira la ISO y reinicia. Introduce la frase de paso cuando se solicite.

```bash
lsblk -f
cat /proc/mdstat
findmnt /
findmnt /boot
findmnt /home
swapon --show
```

Comprueba que ambos RAID muestran `[UU]`, que los tres montajes están activos y que aparece la swap. Un espejo sano por sí solo no garantiza que GRUB esté instalado en ambos discos.

[Resultado en consola](P1.1/extra/caps/cap7-1.png) · [Resultado con escritorio](P1.1/extra/caps/cap7-2.png)

## 2. P1.2 · Ampliar AlmaLinux con LVM

### 2.1. Preparar la base común a P1.2 y P1.3

Instala AlmaLinux mínimo con particionado automático LVM. Si falta el usuario administrador, entra como root y sustituye `usuario` por tu nombre de cuenta.

```bash
useradd -m usuario
passwd usuario
visudo
```

Añade en el editor la línea `usuario ALL=(ALL) ALL`. Entra con esa cuenta y comprueba que `sudo whoami` devuelve `root`. Asegúrate de poder entrar como root en modo rescate. Guarda ahora la instantánea **Alma base**, antes de añadir discos.

En AlmaLinux los bloques siguientes se ejecutan como root desde la consola de VirtualBox. Entra con `sudo -i` al iniciar cada sesión.

### 2.2. Añadir y particionar el disco de 4 GiB

Apaga la VM y añade un disco SATA de 4 GiB. Tu [captura inicial](P1.2/caps/cap1.png) muestra el sistema en `sda` de 10 GiB y el disco nuevo en `sdb`.

```bash
sudo -i
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
pvs
vgs
lvs
fdisk /dev/sdb
```

Dentro de fdisk pulsa `n`, acepta los valores por defecto para usar el disco entero, revisa con `p` y guarda con `w`. Si te has equivocado, sal con `q` antes de guardar. Comprueba con `lsblk` que existe [sdb1](P1.2/caps/cap2.png).

### 2.3. Crear el volumen y formatearlo

**PV** es el dispositivo que aporta espacio, **VG** es el grupo que lo reúne y **LV** es el volumen que utilizarás. Aquí amplías el grupo existente `almalinux`.

```bash
pvcreate /dev/sdb1
pvs
vgextend almalinux /dev/sdb1
vgs
lvcreate -n new_var -L 3G almalinux /dev/sdb1
lvs -o vg_name,lv_name,lv_size,devices
```

**Atención a tu VM**. En la [captura 5](P1.2/caps/cap5.png) aparece `new_vaar`, con dos aes. Por eso falla el primer formateo de la [captura 6](P1.2/caps/cap6.png). La guía usa `new_var` como el PDF. Si retomas la VM, usa el nombre que muestre `lvs` también en fstab.

Solo para el LV recién creado y vacío, ejecuta lo siguiente.

```bash
mkfs.ext4 /dev/almalinux/new_var
lsblk -f
```

[PV](P1.2/caps/cap3.png) · [Grupo ampliado](P1.2/caps/cap4.png). **Continúa en el apartado 4** para trasladar los datos y terminar P1.2.

## 3. P1.3 · Proteger /var con RAID1 y LUKS

### 3.1. Volver a la base y preparar dos discos

Conserva una instantánea del resultado de P1.2. Restaura **Alma base** o usa otra instalación limpia. En la [captura inicial](P1.3/caps/cap1.png) solo hay un disco de sistema de 8 GiB. Comprueba con `findmnt -T /var` que pertenece a la raíz. Si ya tiene un montaje independiente, revisa la instantánea antes de seguir.

Con la VM apagada, añade **dos discos de 2 GiB**. Tras arrancar, confirma que son sdb y sdc y que están vacíos.

```bash
sudo -i
dnf install mdadm lvm2 cryptsetup xfsprogs
lsblk -f
fdisk /dev/sdb
fdisk /dev/sdc
lsblk
```

En cada fdisk repite `n` → valores por defecto → `p` → `w`. Debes obtener [sdb1 y sdc1](P1.3/caps/cap2.png).

### 3.2. Crear el espejo y un grupo LVM independiente

```bash
mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/sdb1 /dev/sdc1
cat /proc/mdstat
mdadm --detail /dev/md0
```

Espera a que termine la sincronización. Debes ver dos miembros activos, `[UU]` y unos 2 GiB útiles porque ambos discos guardan los mismos datos.

```bash
pvcreate /dev/md0
pvs
vgcreate vg_raid1 /dev/md0
vgs
lvcreate -n new_var -L 1.8G vg_raid1
lvs -o vg_name,lv_name,lv_size,devices
```

[Espejo](P1.3/caps/cap3.png) · [PV sobre md0](P1.3/caps/cap4.png) · [Grupo y volumen](P1.3/caps/cap5.png)

### 3.3. Cifrar el LV y crear XFS dentro de LUKS

Ejecuta `luksFormat` una sola vez sobre el LV vacío. Confirma con `YES` si lo solicita y guarda la frase de paso. Al abrirlo se crea el [dispositivo descifrado](P1.3/caps/cap6.png).

```bash
cryptsetup luksFormat /dev/vg_raid1/new_var
cryptsetup luksOpen /dev/vg_raid1/new_var vg_raid1-new_var_crypt
ls /dev/mapper/
cryptsetup status vg_raid1-new_var_crypt
```

Comprueba que está activo. Crea XFS **dentro del dispositivo abierto**. Formatear directamente el LV destruiría la cabecera LUKS.

```bash
mkfs.xfs /dev/mapper/vg_raid1-new_var_crypt
cryptsetup luksUUID /dev/vg_raid1/new_var
vi /etc/crypttab
```

Añade esta línea sustituyendo `UUID_LUKS` por la salida anterior. Conserva las demás entradas. La [captura 8](P1.3/caps/cap8.png) muestra cómo localizar el UUID, pero redirigir la salida completa de blkid con `>` sobrescribiría el archivo y dejaría un formato incorrecto.

```text
vg_raid1-new_var_crypt UUID=UUID_LUKS none luks
```

**crypttab** indica qué volumen desbloquear al arrancar. **fstab** indica dónde montar el sistema de archivos una vez abierto. Completa ahora el apartado 4.

## 4. Trasladar /var · Repetir al final de P1.2 y P1.3

### 4.1. Copiar con los servicios detenidos

Desde la consola local, comprueba el espacio usado y entra en rescate. Esto puede cerrar la sesión. Vuelve a identificarte como root cuando se solicite.

```bash
du -shx /var
findmnt -T /var
systemctl isolate rescue.target
```

En la consola de rescate ejecuta `cd /` y `mkdir -p /new_var`. Elige **solo el comando de tu sesión**.

| Sesión | Montaje temporal |
|---|---|
| P1.2 | `mount /dev/almalinux/new_var /new_var` |
| P1.3 | `mount /dev/mapper/vg_raid1-new_var_crypt /new_var` |

```bash
findmnt /new_var
df -h /new_var
```

Si no aparece el dispositivo esperado o no cabe el contenido, detente. En caso contrario, copia incluyendo archivos ocultos, permisos, propietarios y contextos SELinux.

```bash
cp -a /var/. /new_var/
ls -laZ /new_var
diff -qr /var /new_var
```

Revisa cualquier error de copia o diferencia antes de seguir. En ext4 puede aparecer un directorio adicional `lost+found`. [Copia en P1.2](P1.2/caps/cap7.png) · [Copia en P1.3](P1.3/caps/cap7.png)

### 4.2. Configurar el montaje permanente

```bash
umount /new_var
cp -a /etc/fstab /etc/fstab.pre-var
vi /etc/fstab
```

En vi pulsa `i` para editar, luego Esc y `:wq` para guardar. Añade **una única entrada** para `/var`. Si ya existe una, revisa el origen antes de continuar.

**P1.2 · ext4** (ajusta el nombre si en tu máquina figura `new_vaar`)

```text
/dev/mapper/almalinux-new_var /var ext4 defaults 0 0
```

**P1.3 · XFS**

```text
/dev/mapper/vg_raid1-new_var_crypt /var xfs defaults 0 0
```

```bash
systemctl daemon-reload
findmnt --verify --verbose
findmnt --mountpoint /var
ls -ld /var_old
```

Continúa solo si fstab es válido, `/var` todavía no es un montaje independiente y `/var_old` no existe. Ejecuta paso a paso desde `/` y para si hay errores.

```bash
cd /
mv /var /var_old
mkdir /var
mount /var
findmnt /var
```

Si el montaje es correcto, comprueba los datos y restaura las etiquetas de SELinux.

```bash
restorecon -RFv /var
ls -laZ /var
df -hT /var
reboot
```

**Si falla el montaje**, sigue en rescate. Si `findmnt /var` confirma que no está montado y el directorio nuevo está vacío, ejecuta `rmdir /var` y después `mv /var_old /var`. Restaura fstab con `cp -a /etc/fstab.pre-var /etc/fstab` y ejecuta `systemctl daemon-reload`. Si falla el arranque por el cifrado, revisa también crypttab o recupera la instantánea.

[Montaje de prueba](P1.2/caps/cap8.png) · [Montaje definitivo](P1.2/caps/cap9.png)

## 5. Comprobación final en AlmaLinux

En P1.3 introduce la frase de paso al arrancar. Ya dentro del sistema, ejecuta en ambas prácticas lo siguiente.

```bash
lsblk -f
findmnt -no SOURCE,FSTYPE,TARGET /var
df -hT /var
sudo pvs
sudo vgs
sudo lvs -o vg_name,lv_name,lv_size,devices
systemctl --failed
```

- [ ] **P1.2** muestra `sdb1 → almalinux → new_var → ext4 → /var` y un LV de 3 GiB.
- [ ] **P1.3** muestra `sdb1 + sdc1 → RAID1 → vg_raid1 → new_var → LUKS → XFS → /var`. Comprueba con `cat /proc/mdstat` y `sudo cryptsetup status vg_raid1-new_var_crypt`.
- [ ] En tus capturas de P1.3 el RAID pasa de `md0` a [md127](P1.3/caps/cap9.png) tras reiniciar. Usa el nombre actual en `sudo mdadm --detail /dev/md127`. Si coinciden los miembros y el montaje, no recrees el RAID. [Árbol final](P1.3/caps/cap10.png).
- [ ] Verifica que siguen disponibles los datos de `/var` y guarda una instantánea. El antiguo `/var_old` sigue ocupando espacio en la raíz. Retíralo solo después de comprobar el arranque, el montaje y la copia de seguridad.

