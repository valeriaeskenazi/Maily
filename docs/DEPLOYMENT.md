# 🚀 Guía de Deployment - Maily

## Visión General

Este documento proporciona instrucciones paso a paso para desplegar Maily en diferentes entornos, desde desarrollo local hasta producción en la nube.

## Prerrequisitos

### Software Requerido
- Python 3.11+
- Git
- Docker (opcional, recomendado para producción)

### Cuentas de Servicio
- **OpenAI**: API key requerida
- **Pinecone**: API key (opcional, para producción)
- **Cloud Provider**: AWS/Azure/GCP (para deployment en nube)

## Deployment Local (Desarrollo)

### 1. Clonación y Setup
```bash
# Clonar repositorio
git clone <repository-url>
cd MAILY

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instalar dependencias
pip install -r requirements.txt
```

### 2. Configuración
```bash
# Copiar archivo de configuración
cp .env.example .env

# Editar configuraciones
nano .env
```

Configurar variables esenciales:
```env
OPENAI_API_KEY=sk-your-openai-api-key
ENVIRONMENT=development
DEBUG=True
LOG_LEVEL=INFO
```

### 3. Inicialización
```bash
# Crear directorios necesarios
python -c "from config.settings import settings; settings.__post_init__()"

# Verificar configuración
python -c "from config.settings import validate_settings; print('✅ Config OK' if validate_settings() else '❌ Config Error')"
```

### 4. Ejecución
```bash
# Ejecutar aplicación
streamlit run app.py

# La aplicación estará disponible en http://localhost:8501
```

## Deployment con Docker

### 1. Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements e instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar aplicación
COPY . .

# Crear directorios de datos
RUN mkdir -p data/documents data/vector_db data/templates

# Exponer puerto
EXPOSE 8501

# Comando de inicio
CMD ["streamlit", "run", "app.py", "--server.address", "0.0.0.0"]
```

### 2. Docker Compose
```yaml
# docker-compose.yml
version: '3.8'

services:
  maily:
    build: .
    ports:
      - "8501:8501"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - ENVIRONMENT=production
      - DEBUG=False
    volumes:
      - ./data:/app/data
      - ./.env:/app/.env
    restart: unless-stopped

  # Opcional: Base de datos PostgreSQL
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: maily
      POSTGRES_USER: maily_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  postgres_data:
```

### 3. Comandos Docker
```bash
# Construcción
docker build -t maily:latest .

# Ejecución simple
docker run -p 8501:8501 --env-file .env maily:latest

# Con Docker Compose
docker-compose up -d
```

## Deployment en AWS

### Opción 1: EC2 + Docker

#### 1. Lanzar instancia EC2
```bash
# Especificaciones mínimas recomendadas
# Tipo: t3.medium (2 vCPU, 4 GB RAM)
# Storage: 20 GB SSD
# Security Group: Puerto 8501 abierto
```

#### 2. Setup en EC2
```bash
# Conectar a instancia
ssh -i your-key.pem ec2-user@your-ec2-ip

# Instalar Docker
sudo yum update -y
sudo yum install -y docker
sudo service docker start
sudo usermod -a -G docker ec2-user

# Instalar Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

#### 3. Deploy aplicación
```bash
# Clonar código
git clone <repository-url>
cd MAILY

# Configurar variables
cp .env.example .env
nano .env  # Agregar API keys

# Ejecutar
docker-compose up -d
```

### Opción 2: AWS ECS Fargate

#### 1. Crear Task Definition
```json
{
  "family": "maily-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "maily",
      "image": "your-ecr-repo/maily:latest",
      "portMappings": [
        {
          "containerPort": 8501,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "ENVIRONMENT",
          "value": "production"
        }
      ],
      "secrets": [
        {
          "name": "OPENAI_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:openai-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/maily",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

#### 2. Crear ECS Service
```bash
# Crear cluster
aws ecs create-cluster --cluster-name maily-cluster

# Crear service
aws ecs create-service \
  --cluster maily-cluster \
  --service-name maily-service \
  --task-definition maily-task \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}"
```

## Deployment en Azure

### Opción 1: Azure Container Instances

```bash
# Crear resource group
az group create --name maily-rg --location eastus

# Deploy container
az container create \
  --resource-group maily-rg \
  --name maily-app \
  --image your-registry/maily:latest \
  --ports 8501 \
  --environment-variables ENVIRONMENT=production \
  --secure-environment-variables OPENAI_API_KEY=$OPENAI_API_KEY \
  --cpu 2 \
  --memory 4
```

### Opción 2: Azure App Service

```bash
# Crear App Service plan
az appservice plan create \
  --name maily-plan \
  --resource-group maily-rg \
  --sku B2 \
  --is-linux

# Crear web app
az webapp create \
  --resource-group maily-rg \
  --plan maily-plan \
  --name maily-app \
  --deployment-container-image-name your-registry/maily:latest
```

## Deployment en GCP

### Google Cloud Run

```bash
# Construir y subir imagen
gcloud builds submit --tag gcr.io/PROJECT-ID/maily

# Deploy a Cloud Run
gcloud run deploy maily \
  --image gcr.io/PROJECT-ID/maily \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars ENVIRONMENT=production \
  --set-secrets OPENAI_API_KEY=openai-secret:latest
```

## Configuración de Producción

### 1. Variables de Entorno
```env
# Producción
ENVIRONMENT=production
DEBUG=False
LOG_LEVEL=WARNING

# Pinecone (recomendado para producción)
PINECONE_API_KEY=your-pinecone-key
PINECONE_ENVIRONMENT=your-pinecone-env

# Base de datos
DATABASE_URL=postgresql://user:pass@host:5432/maily

# Seguridad
SECRET_KEY=your-super-secret-key-change-this
```

### 2. Reverse Proxy (Nginx)
```nginx
# /etc/nginx/sites-available/maily
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}
```

### 3. SSL/TLS (Let's Encrypt)
```bash
# Instalar certbot
sudo apt install certbot python3-certbot-nginx

# Obtener certificado
sudo certbot --nginx -d your-domain.com

# Auto-renovación
sudo crontab -e
# Agregar: 0 12 * * * /usr/bin/certbot renew --quiet
```

## Monitoreo y Logging

### 1. Logs Centralizados
```yaml
# docker-compose.yml - agregar logging
version: '3.8'
services:
  maily:
    # ... otras configuraciones
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

### 2. Health Checks
```dockerfile
# Agregar al Dockerfile
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8501/_stcore/health || exit 1
```

### 3. Métricas con Prometheus
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'maily'
    static_configs:
      - targets: ['localhost:8501']
```

## Backup y Recovery

### 1. Backup de Datos
```bash
#!/bin/bash
# backup.sh
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups"

# Backup vector database
tar -czf $BACKUP_DIR/vector_db_$DATE.tar.gz data/vector_db/

# Backup documentos
tar -czf $BACKUP_DIR/documents_$DATE.tar.gz data/documents/

# Subir a S3 (opcional)
aws s3 cp $BACKUP_DIR/ s3://your-backup-bucket/ --recursive
```

### 2. Restore Process
```bash
#!/bin/bash
# restore.sh
BACKUP_FILE=$1

# Parar servicio
docker-compose down

# Restaurar datos
tar -xzf $BACKUP_FILE -C /

# Reiniciar servicio
docker-compose up -d
```

## Scaling y Load Balancing

### 1. Horizontal Scaling
```yaml
# docker-compose.scale.yml
version: '3.8'
services:
  maily:
    # ... configuración base
    deploy:
      replicas: 3

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - maily
```

### 2. Load Balancer Config
```nginx
# nginx.conf
upstream maily_backend {
    server maily_1:8501;
    server maily_2:8501;
    server maily_3:8501;
}

server {
    listen 80;
    location / {
        proxy_pass http://maily_backend;
        # ... otros headers
    }
}
```

## Troubleshooting Deployment

### Problemas Comunes

#### 1. Port binding errors
```bash
# Error: Port 8501 already in use
sudo netstat -tulpn | grep 8501
sudo kill -9 <PID>
```

#### 2. Memory issues
```bash
# Monitorear memoria
docker stats
# Aumentar límites en docker-compose.yml
deploy:
  resources:
    limits:
      memory: 4G
```

#### 3. Database connection errors
```bash
# Verificar conectividad
telnet db-host 5432
# Revisar logs
docker-compose logs maily
```

### Comandos de Debug
```bash
# Logs en tiempo real
docker-compose logs -f maily

# Conectar al container
docker exec -it maily_container /bin/bash

# Verificar configuración
docker exec maily_container python -c "from config.settings import settings; print(settings)"
```

## Checklist de Deployment

### Pre-deployment
- [ ] Código testeado y revisado
- [ ] Variables de entorno configuradas
- [ ] Backups de datos actuales
- [ ] Certificados SSL válidos
- [ ] Monitoreo configurado

### Deployment
- [ ] Aplicación desplegada correctamente
- [ ] Health checks pasando
- [ ] Logs sin errores críticos
- [ ] Performance dentro de SLAs
- [ ] Funcionalidades clave testeadas

### Post-deployment
- [ ] Monitoreo activo
- [ ] Backups funcionando
- [ ] Documentación actualizada
- [ ] Equipo notificado
- [ ] Rollback plan definido

## Contacto y Soporte

Para problemas con deployment:
1. Revisar logs de la aplicación
2. Consultar documentación de troubleshooting
3. Crear issue en GitHub con detalles del error
4. Contactar al equipo de DevOps

---

*Última actualización: Agosto 2025*
