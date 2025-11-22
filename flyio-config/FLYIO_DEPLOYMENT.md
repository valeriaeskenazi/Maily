# 🚀 Deployment de n8n en Fly.io + Supabase (SOLUCIÓN EXITOSA)

## ✅ Por qué esta solución

Después de probar Railway (muy complejo) y otras opciones, **Fly.io + Supabase** resultó ser la mejor opción:

- **Costo total**: ~$3/mes (muy por debajo del límite de $5/mes)
- **Fly.io**: ~$3/mes por la app
- **Supabase**: GRATIS (PostgreSQL con 500MB)
- **Configuración**: Simple y directa
- **Resultado**: ✅ FUNCIONANDO en https://n8n-tuapp.fly.dev

---

## 📋 Pre-requisitos

1. Cuenta en [Fly.io](https://fly.io) (crear con GitHub)
2. Cuenta en [Supabase](https://supabase.com) (crear con GitHub)
3. `flyctl` CLI instalado
4. Método de pago agregado en Fly.io

---

## 🗄️ Paso 1: Crear Base de Datos en Supabase (GRATIS)

### 1.1 Crear proyecto
1. Ve a https://supabase.com
2. Click "New Project"
3. Completa:
   - **Name**: `n8n-database` (o el nombre que prefieras)
   - **Database Password**: Guarda esta contraseña (ej: `AliLimay1234`)
   - **Region**: Elige el más cercano (ej: `South America`)
   - **Plan**: FREE (500MB - suficiente para 40-100 usuarios/mes)

### 1.2 Obtener cadena de conexión
1. En tu proyecto Supabase, ve a "Settings" → "Database"
2. Busca "Connection string" → "URI"
3. Copia la URI completa, se verá así:
   ```
   postgresql://postgres:TU_PASSWORD@db.xxxxxxxx.supabase.co:5432/postgres
   ```
4. Guárdala - la necesitarás después

---

## 🚀 Paso 2: Deployment en Fly.io

### 2.1 Instalar Fly.io CLI

```bash
# En Linux/Mac
curl -L https://fly.io/install.sh | sh

# En Windows (PowerShell)
iwr https://fly.io/install.ps1 -useb | iex
```

### 2.2 Login en Fly.io

```bash
flyctl auth login
```

Esto abrirá tu navegador para autenticarte.

### 2.3 Crear directorio y archivos

```bash
mkdir n8n-deploy
cd n8n-deploy
```

Copia los archivos de esta carpeta (`flyio-config/`):
- `Dockerfile`
- `fly.toml`

### 2.4 Deploy inicial

```bash
flyctl launch
```

Responde las preguntas:
- **App name**: Elige un nombre único (ej: `n8n-tuapp`)
- **Region**: Elige el más cercano
- **PostgreSQL**: **NO** (ya tienes Supabase)
- **Redis**: **NO**
- **Deploy now**: **NO** (primero configuras variables)

### 2.5 Configurar variables de entorno

Desde la URI de Supabase (`postgresql://postgres:PASSWORD@db.xxxxx.supabase.co:5432/postgres`), extrae:
- **Host**: `db.xxxxx.supabase.co`
- **Password**: Tu password de Supabase
- **User**: `postgres`
- **Database**: `postgres`

Ejecuta estos comandos UNO POR UNO:

```bash
# Base de datos
flyctl secrets set DB_POSTGRESDB_HOST="db.xxxxx.supabase.co"
flyctl secrets set DB_POSTGRESDB_PORT="5432"
flyctl secrets set DB_POSTGRESDB_USER="postgres"
flyctl secrets set DB_POSTGRESDB_PASSWORD="TU_PASSWORD_SUPABASE"
flyctl secrets set DB_POSTGRESDB_DATABASE="postgres"
flyctl secrets set DB_TYPE="postgresdb"

# n8n básico
flyctl secrets set N8N_HOST="0.0.0.0"
flyctl secrets set WEBHOOK_URL="https://TU-APP.fly.dev"

# Autenticación (CÁMBIALA)
flyctl secrets set N8N_BASIC_AUTH_USER="admin"
flyctl secrets set N8N_BASIC_AUTH_PASSWORD="TuPasswordSeguro123"

# Encriptación (genera una con: openssl rand -base64 32)
flyctl secrets set N8N_ENCRYPTION_KEY="tu-clave-unica-aqui"
```

**IMPORTANTE**:
- Reemplaza `db.xxxxx.supabase.co` con tu host real de Supabase
- Reemplaza `TU_PASSWORD_SUPABASE` con la password real
- Reemplaza `TU-APP` con el nombre de tu app en Fly.io
- NO uses comillas extra alrededor del password

### 2.6 Deploy final

```bash
flyctl deploy
```

Espera 2-3 minutos. Verás:
```
✓ Machine created
✓ Deployment successful
```

### 2.7 Verificar

```bash
flyctl status
```

Deberías ver tu app corriendo.

### 2.8 Abrir n8n

```bash
flyctl open
```

O ve directamente a: `https://TU-APP.fly.dev/setup`

---

## ✅ Primer uso de n8n

1. Ve a `https://TU-APP.fly.dev/setup`
2. Completa el formulario:
   - **Email**: Tu email
   - **First Name**: Tu nombre
   - **Last Name**: Tu apellido
   - **Password**: Una contraseña segura (guárdala)
3. Click "Next" o "Get started"
4. ¡Listo! Ya puedes usar n8n

---

## 🔧 Comandos útiles

### Ver logs en tiempo real
```bash
flyctl logs
```

### Ver estado de la app
```bash
flyctl status
```

### Reiniciar la app
```bash
flyctl apps restart TU-APP
```

### Ver variables configuradas
```bash
flyctl secrets list
```

### Agregar/cambiar una variable
```bash
flyctl secrets set NOMBRE_VARIABLE="valor"
```

---

## 💰 Costos Reales

- **Fly.io**: ~$3/mes (1 CPU compartida, 1GB RAM)
- **Supabase**: $0/mes (plan gratuito hasta 500MB)
- **Total**: ~$3/mes ✅ (muy por debajo del límite de $5/mes)

---

## 🐛 Troubleshooting

### Error: "Cannot connect to database"

**Solución**: Verifica que configuraste TODAS las variables de base de datos:
```bash
flyctl secrets list
```

Debe aparecer:
- `DB_POSTGRESDB_HOST`
- `DB_POSTGRESDB_PORT`
- `DB_POSTGRESDB_USER`
- `DB_POSTGRESDB_PASSWORD`
- `DB_POSTGRESDB_DATABASE`
- `DB_TYPE`

### Error: "Cannot GET /"

**Solución**: Ve a `/setup` en lugar de la raíz:
```
https://TU-APP.fly.dev/setup
```

### La app se reinicia sola

**Solución**: Es normal. Fly.io optimiza recursos. Si no hay tráfico por un tiempo, puede pausar y reiniciar al recibir una petición.

### Health check timeout

**Solución**: El archivo `fly.toml` ya NO tiene health checks (fueron removidos porque causaban problemas).

---

## 📊 Diferencias clave vs Railway

| Aspecto | Railway | Fly.io + Supabase |
|---------|---------|-------------------|
| Costo | $5-15/mes | ~$3/mes |
| PostgreSQL | $5/mes extra | GRATIS (Supabase) |
| Complejidad | Alta (monorepo issues) | Baja |
| Configuración | GUI complicada | CLI simple |
| **Resultado** | ❌ Falló | ✅ **FUNCIONÓ** |

---

## ⚠️ Lecciones Aprendidas (Errores Comunes)

### ❌ NO hacer:
1. NO uses `CMD ["n8n", "start"]` en el Dockerfile (da error "command not found")
2. NO uses `DATABASE_URL` con comillas extra (da error SASL)
3. NO uses health checks muy estrictos (causan timeouts)
4. NO uses `::1` o localhost para PostgreSQL (usa el host remoto de Supabase)

### ✅ SÍ hacer:
1. Usa la imagen base sin modificar el CMD
2. Usa variables individuales para PostgreSQL (no `DATABASE_URL`)
3. Quita health checks del `fly.toml`
4. Usa `N8N_HOST="0.0.0.0"` para escuchar en todas las interfaces

---

## 📚 Recursos

- [Fly.io Docs](https://fly.io/docs/)
- [Supabase Docs](https://supabase.com/docs)
- [n8n Docs](https://docs.n8n.io/)
- [n8n Community](https://community.n8n.io/)

---

## ✅ Estado Final

- **URL**: https://n8n-tuapp.fly.dev
- **Status**: ✅ FUNCIONANDO
- **Costo**: ~$3/mes
- **Base de datos**: PostgreSQL en Supabase (GRATIS)
- **Persistencia**: ✅ Sí (workflows y credenciales se guardan)

---

**¡Deployment exitoso! 🎉**
