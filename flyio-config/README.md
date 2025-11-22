# n8n Deployment en Fly.io + Supabase ✅

## 🎉 Esta es la solución que FUNCIONÓ

Después de intentar con Railway, **Fly.io + Supabase** demostró ser la mejor opción para desplegar n8n.

---

## 🚀 Quick Start

### 1. Crear cuenta en Supabase (GRATIS)
- Ve a https://supabase.com
- Crea un proyecto nuevo
- Guarda la contraseña de PostgreSQL
- Copia el connection string

### 2. Instalar Fly.io CLI
```bash
curl -L https://fly.io/install.sh | sh
flyctl auth login
```

### 3. Deploy
```bash
# Copiar archivos de este directorio
mkdir n8n-deploy
cd n8n-deploy
# Copiar Dockerfile y fly.toml aquí

# Launch
flyctl launch

# Configurar variables (ver FLYIO_DEPLOYMENT.md)
flyctl secrets set DB_POSTGRESDB_HOST="tu-host-supabase"
flyctl secrets set DB_POSTGRESDB_PASSWORD="tu-password"
# ... (ver archivo .env.example para todas las variables)

# Deploy
flyctl deploy
```

### 4. Acceder
```bash
flyctl open
# O ve a: https://tu-app.fly.dev/setup
```

---

## 📁 Archivos

- **Dockerfile** - Configuración de Docker para n8n
- **fly.toml** - Configuración de Fly.io (sin health checks)
- **.env.example** - Variables de entorno necesarias
- **FLYIO_DEPLOYMENT.md** - Guía completa paso a paso

---

## 💰 Costo

- **Fly.io**: ~$3/mes
- **Supabase**: $0/mes (plan gratuito)
- **Total**: ~$3/mes ✅

---

## 📖 Documentación Completa

Lee **FLYIO_DEPLOYMENT.md** para instrucciones detalladas.

---

## ✅ Estado

- **Deployado**: https://n8n-tuapp.fly.dev
- **Funcionando**: ✅ Sí
- **Base de datos**: PostgreSQL en Supabase
- **Persistencia**: ✅ Workflows guardados

---

**¡Listo para usar!** 🚀
