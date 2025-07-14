# AI-Recomender

## Requirements

- [Python **3.12**](https://www.python.org/downloads/release/python-3120/)
- [Conda]( https://docs.conda.io/projects/conda/en/stable/user-guide/install/index.html)

## Setup

1. Make Virtual Environment:

```bash
conda create -n mi_entorno
conda activate mi_entorno
```

2. Install Dependencies:

```bash
pip install -r requirements.txt
```

## Git Workflow - Estructura de Branches

Este proyecto sigue un flujo de trabajo con múltiples ramas para el desarrollo del TFM:

### Estructura de Ramas:

```
Master ──────────────────────────────────────→ (Producción)
    \
     \ Release (develop_tfm) ─────────────────→ (Desarrollo principal)
          \
           \ Feature/tfm_gdl ─────────────────→ (Desarrollo individual)
```

### Ramas Principales:

- **`master`**: Rama de producción (código estable)
- **`develop_tfm`**: Rama de desarrollo principal (Release)
- **`feature/tfm_gdl`**: Rama de desarrollo individual (GERALD DORNEVAL)

### Comandos para Trabajar con Branches:

#### 1. Cambiar a la rama de desarrollo principal:
```bash
git checkout develop_tfm
```

#### 2. Crear y cambiar a una rama de feature personal:
```bash
git checkout -b feature/tfm_gdl  # rama de desarrollo de una persona
```

#### 3. Integrar cambios de feature a desarrollo:
```bash
# Agregar cambios al staging area
git add .

# Hacer commit con mensaje descriptivo
git commit -m "descripción del cambio"

# Hacer push de la rama feature al repositorio remoto
git push -u origin feature/tu-rama

# Crear Pull Request en GitHub:
# 1. Ve a https://github.com/UCM-TFM/ai-recomender
# 2. Crea una Pull Request desde tu rama feature hacia develop_tfm
# 3. Solicita revisión del código
# 4. Una vez aprobada, hacer merge a través de GitHub
```
### Notas Importantes:

- Siempre hacer pull antes de empezar a trabajar: `git pull origin <rama>`
- Hacer commits frecuentes con mensajes descriptivos
- **Usar Pull Requests**: No hacer merge directo, siempre crear PR para revisión de código
- Probar el código antes de hacer push y crear PR
- Las ramas feature pueden mantenerse activas para desarrollo continuo
- Eliminar las ramas feature después del merge exitoso (opcional)

