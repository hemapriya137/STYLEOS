# Deployment preparation

The frontend builds with `npm.cmd --prefix apps/web run build`. The backend is an ASGI application with `apps/api` as its root and `app.server:app` as the entry point. CI runs the current application checks.

Hosted deployment is pending production identity and storage integration. Before adding a Vercel project and a separate FastAPI service, configure private Supabase Storage, production auth redirects, and trusted HTTPS origins. Keep backups of database and objects before migrations, exercise test restores against a separate project and deploy compatible migrations before switching application traffic. Preserve the prior build for frontend rollback and plan forward-fixes or reviewed data restores for database changes.
