# CeroFallos

CeroFallos es una aplicación local para que QA gestione sus proyectos y casos con una plantilla compatible con Excel, mida la cobertura y convierta notas de pruebas en informes para desarrollo.

## Arquitectura

- Frontend: Next.js, React y TypeScript.
- Backend: FastAPI.
- Base de datos: SQLite.
- Estilos: Tailwind CSS.
- Exportación: OpenPyXL, python-docx y ReportLab.
- Almacenamiento local: proyectos, evidencias, exportaciones y copias de seguridad.

```text
CeroFallos/
├── frontend/          Aplicación web Next.js
├── backend/           API FastAPI, pruebas y datos de demostración
├── database/          Base de datos SQLite
├── projects/          Evidencias y archivos de proyectos
├── exports/           Informes y archivos exportados
└── backups/           Copias de seguridad
```

## Requisitos

- Windows
- Python 3.11 o superior
- Node.js 20 o superior

## Inicio rápido

### 1. Preparar el backend

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install fastapi uvicorn sqlalchemy pydantic openpyxl python-docx reportlab python-multipart
```

### 2. Iniciar el backend

Desde la raíz del proyecto:

```powershell
.\\.venv\\Scripts\\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

La API estará disponible en `http://127.0.0.1:8000` y su documentación interactiva en `http://127.0.0.1:8000/docs`.

### 3. Iniciar el frontend

```powershell
cd frontend
npm install
npm run dev
```

Abrir `http://localhost:3000`.

## Cargar datos de demostración

Con el backend cerrado o detenido, ejecutar desde la raíz:

```powershell
.\\.venv\\Scripts\\python.exe backend\seed_data.py
```

El proceso es idempotente: no elimina datos existentes y solo crea proyectos, campañas, casos e informes que todavía no existan.

Los datos de demostración incluyen:

- Proyectos administrativos, comerciales y de servicios financieros.
- Casos relacionados directamente con proyectos. Las campañas de la base de datos anterior se conservan solo para compatibilidad histórica.
- Casos correctos, fallidos, bloqueados y pendientes.
- Evidencias V.1 y V.2 de ejemplo.
- Informes rápidos finales y borradores.

## Funcionalidades

- Dashboard conectado a SQLite.
- Gestión CRUD de proyectos.
- Gestión de proyectos con su propia plantilla de casos.
- Importación de plantillas `.xlsx` y exportación de casos por proyecto.
- Cobertura que cuenta Correcto, Fallido y No aplica; Pendiente y Bloqueado no cuentan.
- Evidencias locales V.1 y V.2.
- Importación de plantillas Excel `.xlsx`.
- Exportación Excel, PDF y Word.
- Importación de notas desde Word, corrección ortográfica local y resumen editable para desarrollo.
- Informes rápidos descargables en PDF y Word con evidencias e imagenes adjuntas.
- Copias de seguridad manuales y restauración.
- Programación de copias automáticas.
- Datos privados sin servicios cloud externos.

## Scripts principales

### Frontend

```powershell
cd frontend
npm run dev
npm run build
npm test
```

### Backend

```powershell
.\.venv\Scripts\python.exe -m py_compile backend\main.py backend\seed_data.py
```

## Organización de datos

- SQLite conserva proyectos, casos, informes y referencias a evidencias. Los modelos antiguos de campañas se mantienen para no romper datos existentes.
- Las imágenes y evidencias se almacenan bajo `projects/evidencias/`.
- Las exportaciones se generan bajo `exports/`.
- Las copias de seguridad se crean como archivos ZIP bajo `backups/`.

## Desarrollo local

Mantener ambos procesos ejecutándose en terminales independientes:

1. FastAPI en el puerto 8000.
2. Next.js en el puerto 3000.

CeroFallos está pensado para uso local privado. La corrección ortográfica se ejecuta localmente y no envía textos a servicios externos.
