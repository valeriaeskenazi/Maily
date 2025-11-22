# 📦 Archivos Listos para Desplegar n8n en Railway

He preparado todos los archivos necesarios para desplegar tu app de n8n en Railway. Están en la carpeta `railway-config/`.

---

## 📁 Archivos Creados

1. **Dockerfile** - Configuración de Docker para n8n
2. **.env.example** - Variables de entorno necesarias
3. **railway.toml** - Configuración específica de Railway
4. **RAILWAY_DEPLOYMENT.md** - Guía completa paso a paso
5. **README.railway.md** - Quick start guide
6. **deploy-to-github.sh** - Script automático para subir a GitHub

---

## 🚀 Opción 1: Usar el Script Automático (Recomendado)

Desde tu computadora local, ejecuta:

```bash
cd railway-config
chmod +x deploy-to-github.sh
./deploy-to-github.sh
```

Este script:
- ✅ Clona/actualiza tu repositorio n8n-render
- ✅ Crea el branch railway-deployment
- ✅ Copia todos los archivos
- ✅ Hace commit y push a GitHub

---

## 🛠 Opción 2: Manual (Paso a Paso)

Si prefieres hacerlo manualmente:

### 1. Clonar tu repositorio (si no lo tienes)

```bash
git clone https://github.com/alimentoslimay4-bit/n8n-render.git
cd n8n-render
```

### 2. Crear branch

```bash
git checkout -b railway-deployment
```

### 3. Copiar archivos

Copia estos archivos de `railway-config/` a la raíz de `n8n-render/`:

- Dockerfile
- .env.example
- railway.toml
- RAILWAY_DEPLOYMENT.md
- README.railway.md

```bash
# Desde la raíz del repositorio Maily
cp railway-config/Dockerfile ~/n8n-render/
cp railway-config/.env.example ~/n8n-render/
cp railway-config/railway.toml ~/n8n-render/
cp railway-config/RAILWAY_DEPLOYMENT.md ~/n8n-render/
cp railway-config/README.railway.md ~/n8n-render/
```

### 4. Commit y push

```bash
cd ~/n8n-render
git add .
git commit -m "feat: Agregar configuración para Railway deployment"
git push -u origin railway-deployment
```

---

## 🌐 Siguiente: Desplegar en Railway

Una vez que hayas subido los archivos a GitHub:

### 1. Ir a Railway

Ve a [railway.app](https://railway.app) y crea cuenta (usa GitHub)

### 2. Crear Nuevo Proyecto

- Click en "New Project"
- Selecciona "Deploy from GitHub repo"
- Busca `alimentoslimay4-bit/n8n-render`
- **IMPORTANTE**: Selecciona el branch `railway-deployment`

### 3. Agregar PostgreSQL

- En el proyecto, click "+ New"
- Selecciona "Database" → "PostgreSQL"
- Railway conectará automáticamente

### 4. Configurar Variables de Entorno

Ve a tu servicio → Settings → Variables y agrega:

#### ⚠️ OBLIGATORIAS:

```bash
N8N_BASIC_AUTH_USER=admin
N8N_BASIC_AUTH_PASSWORD=TuPasswordSeguro123!
N8N_ENCRYPTION_KEY=genera-con-openssl-rand-base64-32
```

Para generar la encryption key:
```bash
openssl rand -base64 32
```

#### 🌐 Después del primer deploy:

```bash
WEBHOOK_URL=https://tu-app.up.railway.app
```

(Railway te dará esta URL después del deploy)

### 5. Deploy Automático

Railway detectará el Dockerfile y empezará a construir automáticamente.

### 6. Generar Dominio

- Ve a Settings → Networking
- Click "Generate Domain"
- Copia la URL y agrégala como `WEBHOOK_URL` en las variables

### 7. Acceder a n8n

Visita la URL de Railway y usa:
- **Usuario**: El de `N8N_BASIC_AUTH_USER`
- **Password**: El de `N8N_BASIC_AUTH_PASSWORD`

---

## 📊 Costos Estimados

Para tu caso (40-100 usuarios/mes):

- **Railway Starter**: $5/mes de crédito incluido
- **Uso estimado**: $3-5/mes (n8n + PostgreSQL)
- **Resultado**: Prácticamente gratis o muy económico

---

## 📚 Documentación Completa

Lee `RAILWAY_DEPLOYMENT.md` para:
- ✅ Instrucciones detalladas paso a paso
- ✅ Troubleshooting completo
- ✅ Configuración de webhooks
- ✅ Tips de seguridad
- ✅ Monitoreo y logs

---

## 🆘 ¿Problemas?

1. Revisa `RAILWAY_DEPLOYMENT.md` sección de Troubleshooting
2. Verifica que todas las variables estén configuradas
3. Revisa los logs en Railway
4. Asegúrate de estar usando el branch `railway-deployment`

---

## ✅ Checklist Rápido

Antes de empezar:

- [ ] Archivos subidos a GitHub en branch `railway-deployment`
- [ ] Cuenta creada en Railway
- [ ] PostgreSQL agregado al proyecto
- [ ] Variables de entorno configuradas
- [ ] Encryption key generada
- [ ] Dominio generado en Railway
- [ ] `WEBHOOK_URL` configurada con la URL de Railway

---

**¡Listo para desplegar!** 🚀

Si necesitas ayuda con algún paso, avísame.
