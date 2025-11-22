# 🚀 Guía de Deployment de n8n en Railway

Esta guía te llevará paso a paso para desplegar tu instancia de n8n en Railway.

## 📋 Pre-requisitos

- [ ] Cuenta en Railway ([railway.app](https://railway.app))
- [ ] Cuenta de GitHub con acceso a este repositorio
- [ ] Este repositorio en tu cuenta de GitHub

---

## 🎯 Paso 1: Preparar Railway

### 1.1 Crear cuenta en Railway

1. Ve a [railway.app](https://railway.app)
2. Haz clic en "Start a New Project"
3. Inicia sesión con GitHub

### 1.2 Crear nuevo proyecto

1. En Railway dashboard, haz clic en "New Project"
2. Selecciona "Deploy from GitHub repo"
3. Busca y selecciona el repositorio `n8n-render`
4. Railway detectará automáticamente el `Dockerfile`

---

## 🗄️ Paso 2: Configurar Base de Datos PostgreSQL

n8n necesita una base de datos para guardar workflows y datos.

### 2.1 Agregar PostgreSQL

1. En tu proyecto de Railway, haz clic en "+ New"
2. Selecciona "Database" → "Add PostgreSQL"
3. Railway creará automáticamente la base de datos
4. Railway agregará automáticamente la variable `DATABASE_URL`

### 2.2 Verificar conexión

- Railway conectará automáticamente tu app con PostgreSQL
- La variable `DATABASE_URL` estará disponible

---

## ⚙️ Paso 3: Configurar Variables de Entorno

### 3.1 Variables OBLIGATORIAS

Ve a tu servicio n8n → **Variables** y agrega:

```bash
# Configuración básica
N8N_PORT=5678
N8N_PROTOCOL=https
DB_TYPE=postgresdb

# URL de webhooks (Railway te da esta URL)
# Formato: https://tu-app.up.railway.app
WEBHOOK_URL=https://TU-APP-URL.up.railway.app

# Seguridad - AUTENTICACIÓN (¡CÁMBIALA!)
N8N_BASIC_AUTH_ACTIVE=true
N8N_BASIC_AUTH_USER=admin
N8N_BASIC_AUTH_PASSWORD=TuPasswordSeguro123!

# Encriptación - GENERA UNA CLAVE ÚNICA
# Puedes usar: openssl rand -base64 32
N8N_ENCRYPTION_KEY=tu-clave-de-encriptacion-unica-aqui

# Timezone
GENERIC_TIMEZONE=America/Mexico_City
TZ=America/Mexico_City
```

### 3.2 ¿Cómo obtener la URL de tu app?

1. En Railway, ve a tu servicio n8n
2. Haz clic en "Settings" → "Networking"
3. Haz clic en "Generate Domain"
4. Copia la URL generada (ejemplo: `https://n8n-production-abc123.up.railway.app`)
5. Úsala en `WEBHOOK_URL`

### 3.3 Generar clave de encriptación

Opción 1 - En tu terminal local:
```bash
openssl rand -base64 32
```

Opción 2 - Online:
- Ve a [randomkeygen.com](https://randomkeygen.com/)
- Copia una "CodeIgniter Encryption Key"

### 3.4 Variables OPCIONALES

```bash
# Logs
N8N_LOG_LEVEL=info
N8N_LOG_OUTPUT=console

# Ejecuciones
EXECUTIONS_MODE=regular
EXECUTIONS_PROCESS=main

# Email (si quieres notificaciones)
N8N_EMAIL_MODE=smtp
N8N_SMTP_HOST=smtp.gmail.com
N8N_SMTP_PORT=587
N8N_SMTP_USER=tu-email@gmail.com
N8N_SMTP_PASS=tu-password-app
N8N_SMTP_SENDER=tu-email@gmail.com
```

---

## 🚀 Paso 4: Desplegar

### 4.1 Deploy automático

1. Railway detectará los cambios en el branch `railway-deployment`
2. Iniciará el build automáticamente
3. Espera 3-5 minutos

### 4.2 Verificar deployment

1. Ve a "Deployments" en Railway
2. Verifica que el estado sea "Success" ✅
3. Revisa los logs si hay errores

---

## 🌐 Paso 5: Acceder a tu n8n

### 5.1 Abrir n8n

1. En Railway, haz clic en tu servicio n8n
2. Haz clic en la URL generada (ej: `https://n8n-production-abc123.up.railway.app`)
3. Se abrirá n8n en tu navegador

### 5.2 Iniciar sesión

- **Usuario**: El que configuraste en `N8N_BASIC_AUTH_USER`
- **Password**: El que configuraste en `N8N_BASIC_AUTH_PASSWORD`

---

## 🔧 Paso 6: Configuración Post-Deployment

### 6.1 Crear primer workflow

1. Haz clic en "Add Workflow"
2. Arrastra un nodo (ejemplo: "Schedule Trigger")
3. Guarda el workflow

### 6.2 Probar webhooks

1. Crea un workflow con "Webhook" trigger
2. Activa el workflow
3. n8n te dará una URL de webhook
4. Prueba con curl o Postman

---

## 📊 Monitoreo y Mantenimiento

### Ver logs en Railway

1. Ve a tu servicio n8n
2. Haz clic en "Deployments"
3. Selecciona el deployment activo
4. Haz clic en "View Logs"

### Reiniciar servicio

1. Ve a "Deployments"
2. Haz clic en "⋮" (tres puntos)
3. Selecciona "Restart"

---

## 💰 Costos Estimados en Railway

Para tu caso (40-100 usuarios/mes):

- **Starter Plan**: $5/mes
  - $5 de crédito incluido
  - n8n + PostgreSQL ≈ $3-5/mes
  - **Suficiente para tu caso de uso**

### Optimizar costos:

- Railway cobra por tiempo de ejecución
- Con poco tráfico, estarás en el free tier o muy bajo costo

---

## 🔒 Seguridad - Checklist

- [ ] Cambiar `N8N_BASIC_AUTH_PASSWORD` por una contraseña fuerte
- [ ] Generar `N8N_ENCRYPTION_KEY` única
- [ ] NO compartir tus variables de entorno
- [ ] Activar autenticación de dos factores en Railway
- [ ] Usar HTTPS (Railway lo proporciona automáticamente)

---

## 🐛 Troubleshooting

### Error: "Application failed to start"

**Causa**: Variables de entorno faltantes

**Solución**:
1. Verifica que todas las variables obligatorias estén configuradas
2. Revisa los logs en Railway
3. Verifica que `DATABASE_URL` esté presente

### Error: "Cannot connect to database"

**Causa**: PostgreSQL no configurado

**Solución**:
1. Verifica que PostgreSQL esté en el mismo proyecto
2. Railway debe conectar automáticamente
3. Verifica variable `DATABASE_URL`

### Error: "Webhook not working"

**Causa**: `WEBHOOK_URL` incorrecta

**Solución**:
1. Verifica que `WEBHOOK_URL` sea la URL de Railway
2. Debe incluir `https://`
3. No debe tener `/` al final

### La app es muy lenta

**Causa**: Instancia pequeña

**Solución**:
- Railway escala automáticamente
- Con 40-100 usuarios/mes, no deberías tener problemas
- Si es necesario, contacta soporte de Railway

---

## 📚 Recursos Adicionales

- [Documentación de n8n](https://docs.n8n.io/)
- [Railway Docs](https://docs.railway.app/)
- [Comunidad n8n](https://community.n8n.io/)
- [Templates de workflows](https://n8n.io/workflows/)

---

## ✅ Checklist Final

Antes de considerar el deployment completo:

- [ ] PostgreSQL configurado y conectado
- [ ] Todas las variables de entorno configuradas
- [ ] URL de Railway generada y configurada en `WEBHOOK_URL`
- [ ] n8n accesible en la URL de Railway
- [ ] Login funcionando con credenciales configuradas
- [ ] Primer workflow creado y guardado
- [ ] Webhook probado y funcionando

---

## 🆘 ¿Necesitas ayuda?

Si tienes problemas:

1. Revisa los logs en Railway
2. Verifica todas las variables de entorno
3. Consulta la documentación de n8n
4. Busca en el foro de la comunidad

---

**¡Listo! Tu n8n está corriendo en la nube 24/7** 🎉
