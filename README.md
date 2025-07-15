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

## Git Workflow – Branch Structure

This project uses a multi-branch workflow for the development of the TFM:

### Branch Structure

```
Master ──────────────────────────────────────→ (Production)
    \
     \ Release (develop_tfm) ─────────────────→ (Main development)
          \
           \ Feature/tfm_gdl ─────────────────→ (Individual development)
```

### Main Branches:

- **`master`**: Production branch (stable code)
- **`develop_tfm`**: Main development branch (Release)
- **`feature/tfm_gdl`**: Individual development branch (GERALD DORNEVAL)

### Commands for Working with Branches

#### 1. Switch to the main development branch:
```bash
git checkout develop_tfm
```

#### 2. Create and switch to a personal feature branch:
```bash
git checkout -b feature/tfm_gdl  # personal development branch
```

#### 3. Integrate feature changes into development:
```bash
# Add changes to the staging area
git add .

# Commit with a descriptive message
git commit -m "description of the change"

# Push the feature branch to the remote repository
git push -u origin feature/your-branch

# Create a Pull Request on GitHub:
# 1. Go to https://github.com/UCM-TFM/ai-recomender
# 2. Open a Pull Request from your feature branch into develop_tfm
# 3. Request a code review
# 4. Once approved, merge through GitHub
```
### Important Notes:

- Always pull before you start working: git pull origin <branch>
- Make frequent commits with clear messages
- **Use Pull Requests:** Never merge directly — always create a PR for code review
- Test your code before pushing and opening a PR
- Feature branches can remain active for ongoing development
- Delete feature branches after a successful merge (optional)

