# Manual de Conexión al Servidor MongoDB para el Máster

Este manual te guiará sobre cómo conectarte al servidor MongoDB alojado en nuestro VPS para trabajar con las bases de datos del Máster.

---

### **Datos de Conexión del Servidor MongoDB**

Aquí tienes la información clave que necesitarás para conectarte:

* **Dirección IP del Servidor (Host):** `161.132.53.129`
* **Puerto de MongoDB:** `27017`
* **Base de Datos de Autenticación:** `admin`
* **Usuario para el Máster:** `TFM_TUI`
* **Contraseña para el Máster:** `TuContraseñaSeguraParaTFM_TUI` (¡Asegúrate de que tu compañero, Oscar, te la haya proporcionado!)

---

### **Opciones para Conectarse a MongoDB**

Tienes varias formas de conectarte al servidor MongoDB, dependiendo de tu preferencia:

#### **Opción 1: Usar MongoDB Compass (Recomendado para la Mayoría)**

**MongoDB Compass** es una herramienta gráfica oficial de MongoDB que facilita la gestión y visualización de tus bases de datos.

1.  **Descargar e Instalar MongoDB Compass:**
    * Ve a la página oficial de MongoDB Compass: [https://www.mongodb.com/products/compass](https://www.mongodb.com/products/compass)
    * Descarga el instalador para tu sistema operativo (Windows, macOS, Linux) y sigue las instrucciones de instalación.

2.  **Configurar la Conexión en Compass:**
    * Abre **MongoDB Compass**.
    * Haz clic en **"New Connection"** (Nueva Conexión) en la pantalla de inicio o en el menú "File".
    * En la ventana de conexión, introduce los siguientes datos:
        * **Connection String (Cadena de Conexión):** Es la forma más sencilla. Copia y pega la siguiente línea, **sustituyendo `TuContraseñaSeguraParaTFM_TUI` por la contraseña real**:
            ```
            mongodb://TFM_TUI:TuContraseñaSeguraParaTFM_TUI@161.132.53.129:27017/admin
            ```
            *Opcional: Si prefieres rellenar los campos manualmente:*
            * **Hostname:** `161.132.53.129`
            * **Port:** `27017`
            * **Authentication:** Selecciona **`Username / Password`**
            * **Authentication Database:** `admin` (esto es importante)
            * **Username:** `TFM_TUI`
            * **Password:** La contraseña proporcionada por Oscar.
    * Haz clic en **"Connect"**.

    Si la conexión es exitosa, verás una lista de bases de datos y colecciones, ¡y estarás listo para trabajar!

#### **Opción 2: Usar `mongosh` (Shell de MongoDB para Línea de Comandos)**

**`mongosh`** es la shell interactiva de MongoDB para trabajar directamente desde la terminal (línea de comandos). Es útil para scripts o para usuarios familiarizados con la terminal.

1.  **Descargar e Instalar `mongosh`:**
    * Ve a la página de descarga de `mongosh`: [https://www.mongodb.com/try/download/shell](https://www.mongodb.com/try/download/shell)
    * Descarga el instalador para tu sistema operativo (Windows MSI, macOS TGZ, Linux TGZ).
    * Sigue las instrucciones de instalación. Asegúrate de que `mongosh` esté añadido a tu PATH para poder ejecutarlo desde cualquier directorio de tu terminal.

2.  **Conectarse desde la Terminal:**
    * Abre tu terminal (PowerShell en Windows, Terminal en macOS/Linux).
    * Ejecuta el siguiente comando, **sustituyendo `TuContraseñaSeguraParaTFM_TUI` por la contraseña real**:
        ```bash
        mongosh "mongodb://TFM_TUI:TuContraseñaSeguraParaTFM_TUI@161.132.53.129:27017/admin"
        ```
    * Alternativamente, puedes usar este formato (te pedirá la contraseña después de ejecutar el comando):
        ```bash
        mongosh --host 161.132.53.129 --port 27017 --authenticationDatabase admin -u TFM_TUI -p
        ```
    * Si la conexión es exitosa, verás el prompt de la shell de MongoDB: `admin>` o `test>`.

    **Comandos Básicos en la Shell:**
    * `show dbs`: Muestra las bases de datos existentes.
    * `use [nombre_base_de_datos]`: Cambia a una base de datos específica (o la crea si no existe al insertar el primer documento). Ejemplo: `use miBaseDeDatosTFM`
    * `db.createCollection("miColeccion")`: Crea una nueva colección.
    * `db.miColeccion.insertOne({ campo1: "valor1", campo2: 123 })`: Inserta un documento.
    * `db.miColeccion.find({})`: Busca todos los documentos en una colección.
    * `exit`: Para salir de la shell.

#### **Opción 3: Conectar desde una Aplicación (Ej. Python, Node.js, Java, etc.)**

Si estás desarrollando una aplicación, la mayoría de los drivers de MongoDB te pedirán una cadena de conexión o los parámetros separados. Aquí un ejemplo genérico de la cadena de conexión:
mongodb://TFM_TUI:TuContraseñaSeguraParaTFM_TUI@161.132.53.129:27017/admin?authSource=admin

* Asegúrate de instalar el driver de MongoDB para tu lenguaje de programación (ej. `pymongo` para Python, `mongoose` para Node.js).
* Consulta la documentación del driver específico para los detalles exactos de cómo configurar la conexión.

---

### **Consejos Adicionales**

* **Seguridad de la Contraseña:** ¡Nunca compartas la contraseña `TuContraseñaSeguraParaTFM_TUI` públicamente! Compártela solo con los miembros autorizados del equipo del Máster.
* **Preguntas:** Si tienes algún problema para conectarte, no dudes en preguntar a Oscar.

---
