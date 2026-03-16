# Despliegue de Pruebas

Esta es la ruta recomendada para este proyecto:

- Frontend: Cloudflare Pages
- Backend: Render Free Web Service
- Base de datos y archivos: Supabase Free

## 1. Empieza por Supabase

Primero crea el proyecto en Supabase, porque de ahi salen dos cosas que el backend necesita:

- la cadena `DATABASE_URL`
- `SUPABASE_URL`, `SUPABASE_KEY` y el bucket publico `fotos-postulantes`

Cuando copies la cadena de conexion, usa la version completa para SQLAlchemy/Postgres.

## 2. Despliega el backend en Render

El repo ya trae [render.yaml](/c:/Users/HP/Downloads/inafetse360-v2/render.yaml) para el servicio Python.

Variables minimas en Render:

- `DATABASE_URL`: cadena de conexion de Supabase Postgres
- `SECRET_KEY`
- `JWT_SECRET_KEY`
- `RENIEC_TOKEN`
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `SUPABASE_BUCKET=fotos-postulantes`
- `CORS_ORIGINS=https://tu-proyecto.pages.dev`
- `PUBLIC_API_BASE_URL=https://tu-backend.onrender.com`

Si luego usas dominio propio en Cloudflare, agregalo tambien en `CORS_ORIGINS`, separado por comas.

## 3. Despliega el frontend en Cloudflare Pages

En Cloudflare Pages:

- Root directory: `frontend`
- Build command: `npm run build`
- Build output directory: `dist`

Variable minima:

- `VITE_API_URL=https://tu-backend.onrender.com`

El frontend ya agrega `/api` automaticamente y el archivo `_redirects` permite refrescar rutas como `/admin/login` y `/admin/dashboard` sin pantalla 404.

## 4. Verificaciones rapidas

- Backend saludando en `https://tu-backend.onrender.com/api/health`
- Frontend cargando en `https://tu-proyecto.pages.dev`
- Login admin funcionando
- Formulario publico guardando
- Subida de foto devolviendo URL publica

## Notas

- Si Supabase Storage no esta configurado o falla, el backend puede devolver archivos locales por `/api/uploads/...`. Para que eso funcione bien desde un frontend en otro dominio, deja configurado `PUBLIC_API_BASE_URL`.
- En free tier de Render el backend puede dormirse despues de inactividad y tardar en responder el primer request.
