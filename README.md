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
git checkout develop_tfm
git merge feature/tfm_gdl  # Merge sin eliminar la feature si continúas trabajando en ella
```

#### 4. Integrar cambios de desarrollo a producción:
```bash
git checkout master
git merge develop_tfm
```

### Flujo de Trabajo Recomendado:

1. **Desarrollo Individual**: Trabaja en `feature/tfm_gdl` para cambios específicos
2. **Integración**: Merge periódico a `develop_tfm` para integrar cambios
3. **Release**: Merge a `master` cuando el código esté listo para producción

### Notas Importantes:

- Siempre hacer pull antes de empezar a trabajar: `git pull origin <rama>`
- Hacer commits frecuentes con mensajes descriptivos
- Probar el código antes de hacer merge a `develop_tfm`
- La rama `feature/tfm_gdl` puede mantenerse activa para desarrollo continuo
