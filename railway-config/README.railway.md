# n8n en Railway - Quick Start 🚀

## Deploy en 5 minutos

### 1️⃣ Click para Deploy

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new)

### 2️⃣ Configuración Rápida

Después del deploy, configura estas variables:

```bash
N8N_BASIC_AUTH_USER=admin
N8N_BASIC_AUTH_PASSWORD=tu-password-aqui
N8N_ENCRYPTION_KEY=genera-clave-con-openssl-rand-base64-32
WEBHOOK_URL=tu-url-de-railway.up.railway.app
```

### 3️⃣ Agregar PostgreSQL

En Railway:
- Click "+ New" → "Database" → "PostgreSQL"
- Listo! Railway conecta automáticamente

### 4️⃣ Acceder

Visita tu URL de Railway y usa las credenciales que configuraste.

---

## 📖 Guía Completa

Lee [RAILWAY_DEPLOYMENT.md](./RAILWAY_DEPLOYMENT.md) para instrucciones detalladas paso a paso.

---

## ⚡ Características

- ✅ n8n corriendo 24/7 en la nube
- ✅ PostgreSQL incluido
- ✅ HTTPS automático
- ✅ Escalamiento automático
- ✅ Backups de base de datos
- ✅ ~$3-5/mes para 40-100 usuarios

---

## 🔧 Variables de Entorno Necesarias

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `N8N_BASIC_AUTH_USER` | Usuario admin | `admin` |
| `N8N_BASIC_AUTH_PASSWORD` | Password admin | `MiPassword123!` |
| `N8N_ENCRYPTION_KEY` | Clave de encriptación | `generada con openssl` |
| `WEBHOOK_URL` | URL de tu app | `https://app.up.railway.app` |
| `DATABASE_URL` | PostgreSQL URL | Auto-generada por Railway |

---

## 🆘 Soporte

¿Problemas? Lee la [guía completa](./RAILWAY_DEPLOYMENT.md) o revisa:
- [Docs de n8n](https://docs.n8n.io/)
- [Docs de Railway](https://docs.railway.app/)
