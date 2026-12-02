from datetime import date, datetime
from pathlib import Path
from PIL import Image, ImageDraw

from main import (
    Campaign,
    Evidence,
    Project,
    QuickReport,
    SessionLocal,
    TestCase,
    BASE_DIR,
)


projects_data = [
    {
        "name": "Portal Administrativo",
        "description": "Aplicación web interna para gestionar usuarios, permisos, facturación y auditoría.",
    },
    {
        "name": "Tiendas Aurora",
        "description": "Comercio electrónico multiplataforma con catálogo, carrito, pagos y seguimiento de pedidos.",
    },
    {
        "name": "API Servicios Financieros",
        "description": "Servicios REST para movimientos bancarios, conciliaciones y consulta de saldos.",
    },
]

campaign_templates = {
    "Portal Administrativo": [
        ("Regresión administrativa 2.4", "Regresión", "2.4.0", "En curso"),
        ("Aceptación Usuarios", "Aceptación", "2.3.1", "Finalizada"),
    ],
    "Tiendas Aurora": [
        ("Checkout y pagos", "Testing funcional", "4.8.0", "En curso"),
        ("Retesting incidencia carrito", "Retesting", "4.7.2", "Pendiente"),
    ],
    "API Servicios Financieros": [
        ("Pruebas API v3", "Testing funcional", "3.0.0", "En curso"),
        ("Regresión de conciliaciones", "Regresión", "3.0.0", "Pendiente"),
    ],
}

test_case_templates = [
    {
        "module_page": "Inicio de sesión",
        "functionality": "Acceso con credenciales válidas",
        "test_case": "El usuario autorizado accede correctamente al portal.",
        "preconditions": "Usuario activo y entorno operativo.",
        "steps": "1. Abrir la aplicación.\n2. Introducir usuario.\n3. Introducir contraseña.\n4. Pulsar Acceder.",
        "input_data": "usuario.qa@ejemplo.local / contraseña válida",
        "expected_result": "Se muestra el panel principal y el nombre del usuario.",
        "obtained_result": "Acceso correcto, dashboard cargado en menos de dos segundos.",
        "incident_type": "",
        "category": "Autenticación",
        "status_v1": "Correcto",
        "responsible": "Equipo QA",
        "observations_v1": "Comprobado con Google Chrome y Microsoft Edge.",
        "status_v2": "Correcto",
        "observations_v2": "Sin cambios en la segunda vuelta.",
    },
    {
        "module_page": "Usuarios",
        "functionality": "Crear usuario duplicado",
        "test_case": "El sistema impide registrar dos usuarios con el mismo correo.",
        "preconditions": "Existe un usuario con correo qa.existente@ejemplo.local.",
        "steps": "1. Entrar en Usuarios.\n2. Crear usuario.\n3. Introducir el correo existente.\n4. Guardar.",
        "input_data": "qa.existente@ejemplo.local",
        "expected_result": "Se muestra un mensaje de correo duplicado y no se crea el usuario.",
        "obtained_result": "La API acepta el registro y devuelve un usuario duplicado.",
        "incident_type": "Funcional",
        "category": "Validación",
        "status_v1": "Fallido",
        "responsible": "Laura Martínez",
        "observations_v1": "Incidencia reproducible de forma consistente.",
        "verification": "Pendiente de corrección",
        "status_v2": "Fallido",
        "observations_v2": "Retesting pendiente tras desplegar la corrección.",
    },
    {
        "module_page": "Facturación",
        "functionality": "Generar factura mensual",
        "test_case": "Generar una factura para un periodo cerrado.",
        "preconditions": "Cliente activo con movimientos registrados.",
        "steps": "1. Buscar el cliente.\n2. Seleccionar periodo.\n3. Pulsar Generar factura.",
        "input_data": "Cliente 1048 / Enero 2026",
        "expected_result": "Se genera un PDF y el importe coincide con los movimientos.",
        "obtained_result": "El PDF se genera correctamente y los totales son coincidentes.",
        "incident_type": "",
        "category": "Exportación",
        "status_v1": "Correcto",
        "responsible": "Javier Ruiz",
        "observations_v1": "Validado contra el cálculo manual.",
    },
    {
        "module_page": "Carrito",
        "functionality": "Aplicar cupón vencido",
        "test_case": "Validar que un cupón fuera de plazo no aplica descuento.",
        "preconditions": "Cupón vencido disponible en la configuración.",
        "steps": "1. Añadir un producto.\n2. Abrir el carrito.\n3. Introducir el código.\n4. Aplicar.",
        "input_data": "VERANO25",
        "expected_result": "Se informa de que el cupón ha vencido.",
        "obtained_result": "El sistema aplica el descuento aunque el cupón esté vencido.",
        "incident_type": "Regla de negocio",
        "category": "Promociones",
        "status_v1": "Fallido",
        "responsible": "Ana García",
        "observations_v1": "Captura adjunta y respuesta API registrada.",
        "status_v2": "Pendiente",
    },
    {
        "module_page": "Pago",
        "functionality": "Pago con tarjeta rechazada",
        "test_case": "Comprobar el comportamiento ante un rechazo del banco.",
        "preconditions": "Pasarela de pagos activa.",
        "steps": "1. Completar los datos.\n2. Iniciar el pago.\n3. Usar tarjeta de rechazo.",
        "input_data": "4000000000000002",
        "expected_result": "Se mantiene el pedido pendiente y se muestra un mensaje claro.",
        "obtained_result": "El pedido queda pendiente y se ofrece reintentar el pago.",
        "incident_type": "",
        "category": "Pagos",
        "status_v1": "Correcto",
        "responsible": "Equipo QA",
    },
    {
        "module_page": "API /movimientos",
        "functionality": "Consultar movimientos por rango",
        "test_case": "La API devuelve movimientos dentro de las fechas solicitadas.",
        "preconditions": "Cuenta 001-ES con movimientos históricos.",
        "steps": "1. Solicitar GET /movimientos.\n2. Añadir fechas.\n3. Añadir paginación.",
        "input_data": "desde=2026-01-01&hasta=2026-01-31&pagina=1",
        "expected_result": "HTTP 200 y solo movimientos del periodo solicitado.",
        "obtained_result": "HTTP 200, 18 registros y metadatos de paginación correctos.",
        "incident_type": "",
        "category": "API",
        "status_v1": "Correcto",
        "responsible": "Carlos Soto",
        "observations_v1": "Validado también con un rango vacío.",
    },
    {
        "module_page": "API /conciliaciones",
        "functionality": "Conciliar operación duplicada",
        "test_case": "La misma operación no puede conciliarse dos veces.",
        "preconditions": "Operación ID-7845 ya conciliada.",
        "steps": "1. Enviar operación duplicada.\n2. Consultar el estado.\n3. Repetir la petición.",
        "input_data": "operacion_id=7845",
        "expected_result": "HTTP 409 o respuesta idempotente sin duplicar registros.",
        "obtained_result": "La ejecución sigue disponible y no bloquea el servidor.",
        "incident_type": "",
        "category": "API",
        "status_v1": "Bloqueado",
        "responsible": "David López",
        "observations_v1": "Dependiente de la configuración de pruebas del banco simulador.",
    },
]


quick_reports = [
    {
        "application_name": "Tiendas Aurora",
        "module": "Checkout móvil",
        "version": "4.8.0",
        "environment": "Preproducción",
        "tests_performed": "Pago con tarjeta, cupón válido, cupón vencido y navegación del checkout.",
        "result": "El flujo principal funciona, salvo el cupón vencido.",
        "incidents": "INC-024: Se aplica un cupón fuera de su fecha de validez.",
        "evidence": "Captura del carrito y respuesta de validación del cupón.",
        "observations": "Repetir el retesting después de publicar la corrección.",
        "qa_rating": "Prioridad alta.",
        "draft": True,
    },
    {
        "application_name": "Portal Administrativo",
        "module": "Usuarios",
        "version": "2.4.0",
        "environment": "Producción",
        "tests_performed": "Alta, edición, bloqueo y consulta de usuarios.",
        "result": "Las operaciones principales funcionan correctamente.",
        "incidents": "No se registraron incidencias bloqueantes.",
        "evidence": "Pantallas de alta y listado de usuarios.",
        "observations": "Comprobado con perfiles administrador y operador.",
        "qa_rating": "Resultado satisfactorio.",
        "draft": False,
    },
]


def create_evidence(test_case: TestCase, version: str, label: str):
    evidence_dir = BASE_DIR / "projects" / "evidencias" / f"test-case-{test_case.id}" / version
    evidence_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{label}.png"
    path = evidence_dir / filename
    image = Image.new("RGB", (800, 450), "#101311")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((40, 40, 760, 410), radius=18, fill="#171e19", outline="#29372d", width=2)
    draw.text((80, 95), "CeroFallos - Evidencia de demostracion", fill="#34d399")
    draw.text((80, 160), f"Caso #{test_case.id}", fill="#e8eee9")
    draw.text((80, 205), test_case.functionality[:70], fill="#e8eee9")
    draw.text((80, 250), f"Estado: {test_case.status_v1}", fill="#9ca3af")
    image.save(path, format="PNG")
    relative_path = path.relative_to(BASE_DIR).as_posix()
    return Evidence(
        test_case_id=test_case.id,
        version=version,
        filename=filename,
        relative_path=relative_path,
    )


def seed():
    with SessionLocal() as db:
        for evidence in db.query(Evidence).filter(Evidence.filename.like("%_evidencia-v%.svg")).all():
            old_path = BASE_DIR / evidence.relative_path
            test_case = db.get(TestCase, evidence.test_case_id)
            if not test_case:
                continue
            converted = create_evidence(
                test_case,
                evidence.version,
                f"evidencia-{evidence.version.lower().replace('.', '')}",
            )
            evidence.filename = converted.filename
            evidence.relative_path = converted.relative_path
            if old_path.exists():
                old_path.unlink()

        for project_data in projects_data:
            project = db.query(Project).filter(Project.name == project_data["name"]).first()
            if project is None:
                project = Project(**project_data)
                db.add(project)
                db.flush()

            for name, campaign_type, version, status in campaign_templates[project.name]:
                campaign = db.query(Campaign).filter(
                    Campaign.project_id == project.id,
                    Campaign.name == name,
                ).first()
                if campaign is None:
                    campaign = Campaign(
                        project_id=project.id,
                        name=name,
                        description=f"Campaña de demostración para {project.name}.",
                        campaign_type=campaign_type,
                        version=version,
                        status=status,
                        start_date=date(2026, 11, 20),
                        end_date=None if status != "Finalizada" else date(2026, 11, 28),
                    )
                    db.add(campaign)
                    db.flush()

                existing_count = db.query(TestCase).filter(
                    TestCase.campaign_id == campaign.id
                ).count()
                if existing_count == 0:
                    for index, template in enumerate(test_case_templates):
                        template_copy = dict(template)
                        template_copy["test_date"] = date(2026, 11, 20 + (index % 8))
                        template_copy.setdefault("status_v2", "")
                        template_copy.setdefault("observations_v2", "")
                        template_copy.setdefault("status_v2_date_observations", "")
                        template_copy.setdefault("verification", "")
                        template_copy.setdefault("verification_date_observations", "")
                        test_case = TestCase(
                            campaign_id=campaign.id,
                            project_id=project.id,
                            **template_copy,
                        )
                        db.add(test_case)
                        db.flush()

                        if template_copy["status_v1"] in {"Fallido", "Correcto"}:
                            db.add(create_evidence(
                                test_case,
                                "V.1",
                                "evidencia-v1",
                            ))

                        if template_copy["status_v2"] in {"Correcto", "Fallido"}:
                            db.add(create_evidence(
                                test_case,
                                "V.2",
                                "evidencia-v2",
                            ))

        if db.query(QuickReport).count() == 0:
            for report_data in quick_reports:
                report_values = dict(report_data)
                is_draft = report_values.pop("draft")
                db.add(QuickReport(
                    **report_values,
                    draft="true" if is_draft else "false",
                ))

        db.commit()

    print("Datos de demostración cargados en SQLite.")


if __name__ == "__main__":
    seed()
