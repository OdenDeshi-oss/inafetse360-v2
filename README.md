# INAFETSE 360 — Módulo 1: Autorregistro de Postulante v2

## Stack Tecnológico
- **Frontend:** React 18 + Vite + Bootstrap 5
- **Backend:** Flask (Python)
- **Base de Datos:** PostgreSQL
- **Almacenamiento:** Supabase Storage (fotos)
- **API Externa:** RENIEC vía leder-data API

## Nuevas Funcionalidades v2
- ✅ **PostgreSQL** en lugar de SQL Server
- ✅ **API RENIEC real** (leder-data) — autocompleta todos los datos del DNI
- ✅ **Foto tipo DNI** con cámara: detecta rostro, verifica posición recta, detecta lentes, remueve fondo
- ✅ **Imagen bancaria** — upload de captura/foto de cuenta bancaria
- ✅ **Ficha PDF completa** con foto incluida
- ✅ **Campos RENIEC bloqueados** — solo dirección es editable
- ✅ **Supabase Storage** para almacenar fotos/imágenes

## Instalación

### 1. PostgreSQL
```bash
# Crear base de datos
psql -U postgres -c "CREATE DATABASE rrhh_postulantes;"

# Ejecutar script de tablas
psql -U postgres -d rrhh_postulantes -f backend/sql/create_tables.sql
```

### 2. Supabase Storage
1. Crear cuenta en https://supabase.com
2. Crear proyecto → ir a Storage
3. Crear bucket `fotos-postulantes` (público)
4. Copiar URL del proyecto y anon key a `.env`

### 3. Backend
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Editar .env con tus credenciales

python app.py
```
> Flask corre en http://127.0.0.1:5000

### 4. Frontend
```bash
cd frontend
npm install
npm run dev
```
> Vite corre en http://localhost:5173

## Configuración .env

| Variable | Descripción |
|---|---|
| DB_HOST | Host de PostgreSQL (localhost) |
| DB_PORT | Puerto (5432) |
| DB_NAME | Nombre de BD (rrhh_postulantes) |
| DB_USER | Usuario PostgreSQL |
| DB_PASSWORD | Password PostgreSQL |
| RENIEC_API_URL | URL de leder-data API |
| RENIEC_TOKEN | Token de autenticación RENIEC |
| SUPABASE_URL | URL de tu proyecto Supabase |
| SUPABASE_KEY | Anon key de Supabase |
| SUPABASE_BUCKET | Nombre del bucket (fotos-postulantes) |

## Flujo del Formulario

1. **Paso 1 - Identificación:** Ingresa DNI → Valida → Consulta RENIEC → Autocompleta nombre, fecha, sexo, estado civil, dirección, grado instrucción
2. **Paso 2 - Datos Personales:** Dirección editable si no coincide con RENIEC, distrito, celular, correo
3. **Paso 3 - Tallas y Educación:** Tallas opcionales, grado instrucción (RENIEC), sistema pensionario, banco
4. **Paso 4 - Fotos y Contacto:** Captura foto DNI (validación + remoción fondo), imagen bancaria, contacto emergencia
5. **Resultado:** Descarga ficha PDF completa con foto

## Procesamiento de Foto DNI
El servidor valida:
- Detección de rostro (solo 1 persona)
- Rostro centrado y de frente
- Sin inclinación de cabeza
- Detección de lentes (pide retirarlos)
- Remoción automática de fondo

## API Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | /api/health | Health check |
| GET | /api/catalogos | Todos los catálogos |
| GET | /api/postulante/:dni | Buscar + RENIEC |
| POST | /api/postulante | Crear registro |
| PUT | /api/postulante/:id | Actualizar |
| DELETE | /api/postulante/:id | Eliminar (admin) |
| GET | /api/postulantes | Listar (admin) |
| GET | /api/postulantes/kpis | KPIs dashboard |
| GET | /api/postulantes/exportar | Excel (admin) |
| GET | /api/postulante/:id/constancia | Ficha PDF |
| POST | /api/foto/dni | Procesar foto DNI |
| POST | /api/foto/banco | Subir imagen bancaria |
| POST | /api/login | Login admin |

## Credenciales Admin
- Usuario: `admin`
- Password: `admin123`
