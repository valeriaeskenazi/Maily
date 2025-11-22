#!/bin/bash

# Script para subir archivos de Railway a tu repositorio de n8n
# Ejecuta este script desde tu máquina local

echo "🚀 Deployment de n8n a Railway - Setup Script"
echo "=============================================="
echo ""

# Colores para output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Directorio del repositorio n8n
REPO_DIR="$HOME/n8n-render"

echo -e "${BLUE}Paso 1:${NC} Clonando/actualizando repositorio..."
if [ ! -d "$REPO_DIR" ]; then
    echo "Clonando repositorio..."
    git clone https://github.com/alimentoslimay4-bit/n8n-render.git "$REPO_DIR"
else
    echo "Repositorio ya existe, actualizando..."
    cd "$REPO_DIR"
    git fetch origin
fi

cd "$REPO_DIR"

echo -e "${BLUE}Paso 2:${NC} Creando branch railway-deployment..."
git checkout -b railway-deployment 2>/dev/null || git checkout railway-deployment

echo -e "${BLUE}Paso 3:${NC} Copiando archivos de configuración..."

# Obtener el directorio donde está este script
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Copiar archivos
cp "$SCRIPT_DIR/Dockerfile" "$REPO_DIR/"
cp "$SCRIPT_DIR/.env.example" "$REPO_DIR/"
cp "$SCRIPT_DIR/railway.toml" "$REPO_DIR/"
cp "$SCRIPT_DIR/RAILWAY_DEPLOYMENT.md" "$REPO_DIR/"
cp "$SCRIPT_DIR/README.railway.md" "$REPO_DIR/"

echo -e "${GREEN}✓${NC} Archivos copiados exitosamente"

echo -e "${BLUE}Paso 4:${NC} Agregando archivos a git..."
git add Dockerfile .env.example railway.toml RAILWAY_DEPLOYMENT.md README.railway.md

echo -e "${BLUE}Paso 5:${NC} Haciendo commit..."
git commit -m "feat: Agregar configuración para deployment en Railway

- Dockerfile optimizado para n8n
- railway.toml con configuración de build y deploy
- .env.example con todas las variables necesarias
- RAILWAY_DEPLOYMENT.md con guía paso a paso completa
- README.railway.md con quick start

Incluye:
- Configuración de PostgreSQL
- Variables de entorno documentadas
- Guía de troubleshooting
- Checklist de seguridad
- Estimación de costos para 40-100 usuarios/mes"

echo -e "${BLUE}Paso 6:${NC} Subiendo a GitHub..."
git push -u origin railway-deployment

echo ""
echo -e "${GREEN}✓ ¡Deployment setup completado!${NC}"
echo ""
echo -e "${YELLOW}Próximos pasos:${NC}"
echo "1. Ve a Railway: https://railway.app"
echo "2. Crea un nuevo proyecto desde GitHub"
echo "3. Selecciona el branch 'railway-deployment'"
echo "4. Sigue la guía en RAILWAY_DEPLOYMENT.md"
echo ""
echo -e "${BLUE}Documentación completa:${NC} $REPO_DIR/RAILWAY_DEPLOYMENT.md"
