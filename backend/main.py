
from datetime import datetime, date
import io
import json
import zipfile
import threading
import time
import difflib
from pathlib import Path
import re
from typing import Literal
from tempfile import NamedTemporaryFile

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import (
    create_engine,
    String,
    Text,
    DateTime,
    Date,
    ForeignKey,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker,
)
from spellchecker import SpellChecker

spanish_spellchecker = SpellChecker(language="es")


# --------------------------------------------------
# 1. CONFIGURACIÓN DE LA BASE DE DATOS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)
PROJECTS_DIR = BASE_DIR / "projects"
BACKUPS_DIR = BASE_DIR / "backups"
EXPORTS_DIR = BASE_DIR / "exports"
EVIDENCE_DIR = BASE_DIR / "projects" / "evidencias"
for directory in (PROJECTS_DIR, BACKUPS_DIR, EXPORTS_DIR, EVIDENCE_DIR):
    directory.mkdir(parents=True, exist_ok=True)

DATABASE_URL = f"sqlite:///{DATABASE_DIR / 'cerofallos.db'}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


# --------------------------------------------------
# 2. MODELOS DE BASE DE DATOS
# --------------------------------------------------

class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Proyecto al que pertenece esta campaña
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id"),
        nullable=False,
        index=True
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")

    campaign_type: Mapped[str] = mapped_column(
        String(50),
        default="Testing funcional"
    )

    version: Mapped[str] = mapped_column(
        String(50),
        default=""
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="Pendiente"
    )

    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    campaign_id: Mapped[int] = mapped_column(
        ForeignKey("campaigns.id"),
        nullable=False,
        index=True,
    )
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id"),
        nullable=True,
        index=True,
    )
    module_page: Mapped[str] = mapped_column(String(255), default="")
    functionality: Mapped[str] = mapped_column(String(255), default="")
    test_case: Mapped[str] = mapped_column(Text, default="")
    preconditions: Mapped[str] = mapped_column(Text, default="")
    steps: Mapped[str] = mapped_column(Text, default="")
    input_data: Mapped[str] = mapped_column(Text, default="")
    expected_result: Mapped[str] = mapped_column(Text, default="")
    obtained_result: Mapped[str] = mapped_column(Text, default="")
    incident_type: Mapped[str] = mapped_column(String(100), default="")
    category: Mapped[str] = mapped_column(String(100), default="")
    status_v1: Mapped[str] = mapped_column(String(30), default="Pendiente")
    responsible: Mapped[str] = mapped_column(String(150), default="")
    test_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    observations_v1: Mapped[str] = mapped_column(Text, default="")
    img_v1: Mapped[str] = mapped_column(Text, default="")
    verification: Mapped[str] = mapped_column(Text, default="")
    verification_date_observations: Mapped[str] = mapped_column(Text, default="")
    status_v2: Mapped[str] = mapped_column(String(30), default="")
    observations_v2: Mapped[str] = mapped_column(Text, default="")
    status_v2_date_observations: Mapped[str] = mapped_column(Text, default="")
    img_v2: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )


class Evidence(Base):
    __tablename__ = "evidences"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    test_case_id: Mapped[int] = mapped_column(
        ForeignKey("test_cases.id"),
        nullable=False,
        index=True,
    )
    version: Mapped[str] = mapped_column(String(10), default="V.1")
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class QuickReport(Base):
    __tablename__ = "quick_reports"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    application_name: Mapped[str] = mapped_column(String(255), default="")
    module: Mapped[str] = mapped_column(String(255), default="")
    version: Mapped[str] = mapped_column(String(50), default="")
    environment: Mapped[str] = mapped_column(String(100), default="")
    tests_performed: Mapped[str] = mapped_column(Text, default="")
    result: Mapped[str] = mapped_column(Text, default="")
    incidents: Mapped[str] = mapped_column(Text, default="")
    evidence: Mapped[str] = mapped_column(Text, default="")
    observations: Mapped[str] = mapped_column(Text, default="")
    qa_rating: Mapped[str] = mapped_column(Text, default="")
    developer_summary: Mapped[str] = mapped_column(Text, default="")
    source_document: Mapped[str] = mapped_column(String(500), default="")
    draft: Mapped[str] = mapped_column(String(10), default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )


class QuickReportEvidence(Base):
    __tablename__ = "quick_report_evidences"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("quick_reports.id"),
        nullable=False,
        index=True,
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


# Crear las tablas si todavía no existen.
# La tabla projects existente y sus datos se conservan.
Base.metadata.create_all(bind=engine)

with engine.begin() as connection:
    test_case_columns = {
        row[1] for row in connection.exec_driver_sql("PRAGMA table_info(test_cases)")
    }
    if "project_id" not in test_case_columns:
        connection.exec_driver_sql("ALTER TABLE test_cases ADD COLUMN project_id INTEGER")
    connection.exec_driver_sql(
        """
        UPDATE test_cases
        SET project_id = (
            SELECT project_id FROM campaigns WHERE campaigns.id = test_cases.campaign_id
        )
        WHERE project_id IS NULL
        """
    )

    quick_report_columns = {
        row[1] for row in connection.exec_driver_sql("PRAGMA table_info(quick_reports)")
    }
    for column in ("developer_summary", "source_document"):
        if column not in quick_report_columns:
            column_type = "TEXT" if column == "developer_summary" else "VARCHAR(500)"
            connection.exec_driver_sql(
                f"ALTER TABLE quick_reports ADD COLUMN {column} {column_type} DEFAULT ''"
            )


# --------------------------------------------------
# 3. ESQUEMAS DE DATOS: PROYECTOS
# --------------------------------------------------

class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=5000)


class ProjectUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=5000)


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


# --------------------------------------------------
# 4. ESQUEMAS DE DATOS: CAMPAÑAS
# --------------------------------------------------

CampaignType = Literal[
    "Testing funcional",
    "Regresión",
    "Retesting",
    "Aceptación",
    "Exploratorio",
    "Otro"
]

CampaignStatus = Literal[
    "Pendiente",
    "En curso",
    "Finalizada",
    "Cancelada"
]


class CampaignCreate(BaseModel):
    project_id: int
    name: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=5000)
    campaign_type: CampaignType = "Testing funcional"
    version: str = Field(default="", max_length=50)
    status: CampaignStatus = "Pendiente"
    start_date: date | None = None
    end_date: date | None = None


class CampaignUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str = Field(default="", max_length=5000)
    campaign_type: CampaignType = "Testing funcional"
    version: str = Field(default="", max_length=50)
    status: CampaignStatus = "Pendiente"
    start_date: date | None = None
    end_date: date | None = None


class CampaignResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    name: str
    description: str
    campaign_type: str
    version: str
    status: str
    start_date: date | None
    end_date: date | None
    created_at: datetime
    updated_at: datetime


TestCaseStatus = Literal["Correcto", "Fallido", "Bloqueado", "Pendiente", "No aplica"]


class TestCaseBase(BaseModel):
    campaign_id: int | None = None
    project_id: int | None = None
    module_page: str = Field(default="", max_length=255)
    functionality: str = Field(default="", max_length=255)
    test_case: str = ""
    preconditions: str = ""
    steps: str = ""
    input_data: str = ""
    expected_result: str = ""
    obtained_result: str = ""
    incident_type: str = Field(default="", max_length=100)
    category: str = Field(default="", max_length=100)
    status_v1: TestCaseStatus = "Pendiente"
    responsible: str = Field(default="", max_length=150)
    test_date: date | None = None
    observations_v1: str = ""
    img_v1: str = ""
    verification: str = ""
    verification_date_observations: str = ""
    status_v2: str = ""
    observations_v2: str = ""
    status_v2_date_observations: str = ""
    img_v2: str = ""


class TestCaseCreate(TestCaseBase):
    pass


class TestCaseUpdate(TestCaseBase):
    pass


class TestCaseResponse(TestCaseBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    test_case_id: int
    version: str
    filename: str
    relative_path: str
    created_at: datetime


class QuickReportCreate(BaseModel):
    application_name: str = Field(default="", max_length=255)
    module: str = Field(default="", max_length=255)
    version: str = Field(default="", max_length=50)
    environment: str = Field(default="", max_length=100)
    tests_performed: str = ""
    result: str = ""
    incidents: str = ""
    evidence: str = ""
    observations: str = ""
    qa_rating: str = ""
    developer_summary: str = ""
    source_document: str = ""
    draft: bool = True


class QuickReportResponse(QuickReportCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


class ReportEvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    report_id: int
    filename: str
    relative_path: str
    created_at: datetime


# --------------------------------------------------
# 5. CONFIGURACIÓN DE FASTAPI
# --------------------------------------------------

app = FastAPI(
    title="CeroFallos API",
    description="API de gestión de calidad y testing",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def run_backup_scheduler():
    while True:
        try:
            schedule_path = BACKUPS_DIR / "schedule.json"
            if schedule_path.exists():
                schedule = json.loads(schedule_path.read_text(encoding="utf-8"))
                if schedule.get("enabled"):
                    interval_hours = max(1, int(schedule.get("interval_hours", 24)))
                    backups = sorted(BACKUPS_DIR.glob("*.zip"), reverse=True)
                    should_create = True
                    if backups:
                        latest = datetime.utcfromtimestamp(backups[0].stat().st_mtime)
                        should_create = datetime.utcnow() - latest >= __import__("datetime").timedelta(hours=interval_hours)
                    if should_create:
                        create_backup()
        except Exception:
            pass
        time.sleep(60)


@app.on_event("startup")
def start_backup_scheduler():
    thread = threading.Thread(target=run_backup_scheduler, daemon=True)
    thread.start()


# --------------------------------------------------
# 6. RUTAS GENERALES
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "application": "CeroFallos",
        "message": "API funcionando correctamente"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "application": "CeroFallos",
        "version": "1.0.0"
    }


# --------------------------------------------------
# 7. GESTIÓN DE PROYECTOS
# --------------------------------------------------

@app.get("/api/projects", response_model=list[ProjectResponse])
def get_projects():
    with SessionLocal() as db:
        return db.query(Project).order_by(
            Project.created_at.desc()
        ).all()


@app.post(
    "/api/projects",
    response_model=ProjectResponse,
    status_code=201
)
def create_project(project_data: ProjectCreate):
    name = project_data.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="El nombre del proyecto no puede estar vacío."
        )

    with SessionLocal() as db:
        project = Project(
            name=name,
            description=project_data.description.strip()
        )

        db.add(project)
        db.commit()
        db.refresh(project)

        return project


@app.get(
    "/api/projects/{project_id}",
    response_model=ProjectResponse
)
def get_project(project_id: int):
    with SessionLocal() as db:
        project = db.get(Project, project_id)

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Proyecto no encontrado."
            )

        return project


@app.put(
    "/api/projects/{project_id}",
    response_model=ProjectResponse
)
def update_project(project_id: int, project_data: ProjectUpdate):
    name = project_data.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="El nombre del proyecto no puede estar vacío."
        )

    with SessionLocal() as db:
        project = db.get(Project, project_id)

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Proyecto no encontrado."
            )

        project.name = name
        project.description = project_data.description.strip()

        db.commit()
        db.refresh(project)

        return project


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: int):
    with SessionLocal() as db:
        project = db.get(Project, project_id)

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Proyecto no encontrado."
            )

        test_cases_exist = db.query(TestCase).filter(
            TestCase.project_id == project_id
        ).first()
        campaigns = db.query(Campaign).filter(
            Campaign.project_id == project_id
        ).all()
        legacy_campaigns = [
            campaign for campaign in campaigns
            if campaign.name != "Casos del proyecto"
        ]

        if test_cases_exist or legacy_campaigns:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede eliminar este proyecto porque contiene casos "
                    "u otros datos relacionados. Elimina o traslada esa información primero."
                )
            )

        for campaign in campaigns:
            db.delete(campaign)
        db.delete(project)
        db.commit()

        return {
            "message": "Proyecto eliminado correctamente.",
            "id": project_id
        }


# --------------------------------------------------
# 8. GESTIÓN DE CAMPAÑAS
# --------------------------------------------------

@app.get(
    "/api/projects/{project_id}/campaigns",
    response_model=list[CampaignResponse]
)
def get_project_campaigns(project_id: int):
    with SessionLocal() as db:
        project = db.get(Project, project_id)

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Proyecto no encontrado."
            )

        return db.query(Campaign).filter(
            Campaign.project_id == project_id
        ).order_by(Campaign.created_at.desc()).all()


@app.get(
    "/api/campaigns",
    response_model=list[CampaignResponse]
)
def get_campaigns():
    with SessionLocal() as db:
        return db.query(Campaign).order_by(
            Campaign.created_at.desc()
        ).all()


@app.post(
    "/api/campaigns",
    response_model=CampaignResponse,
    status_code=201
)
def create_campaign(campaign_data: CampaignCreate):
    name = campaign_data.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="El nombre de la campaña no puede estar vacío."
        )

    if (
        campaign_data.start_date
        and campaign_data.end_date
        and campaign_data.end_date < campaign_data.start_date
    ):
        raise HTTPException(
            status_code=422,
            detail="La fecha de finalización no puede ser anterior a la de inicio."
        )

    with SessionLocal() as db:
        project = db.get(Project, campaign_data.project_id)

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="El proyecto seleccionado no existe."
            )

        campaign = Campaign(
            project_id=campaign_data.project_id,
            name=name,
            description=campaign_data.description.strip(),
            campaign_type=campaign_data.campaign_type,
            version=campaign_data.version.strip(),
            status=campaign_data.status,
            start_date=campaign_data.start_date,
            end_date=campaign_data.end_date
        )

        db.add(campaign)
        db.commit()
        db.refresh(campaign)

        return campaign


@app.get(
    "/api/campaigns/{campaign_id}",
    response_model=CampaignResponse
)
def get_campaign(campaign_id: int):
    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)

        if campaign is None:
            raise HTTPException(
                status_code=404,
                detail="Campaña no encontrada."
            )

        return campaign


@app.put(
    "/api/campaigns/{campaign_id}",
    response_model=CampaignResponse
)
def update_campaign(
    campaign_id: int,
    campaign_data: CampaignUpdate
):
    name = campaign_data.name.strip()

    if not name:
        raise HTTPException(
            status_code=422,
            detail="El nombre de la campaña no puede estar vacío."
        )

    if (
        campaign_data.start_date
        and campaign_data.end_date
        and campaign_data.end_date < campaign_data.start_date
    ):
        raise HTTPException(
            status_code=422,
            detail="La fecha de finalización no puede ser anterior a la de inicio."
        )

    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)

        if campaign is None:
            raise HTTPException(
                status_code=404,
                detail="Campaña no encontrada."
            )

        campaign.name = name
        campaign.description = campaign_data.description.strip()
        campaign.campaign_type = campaign_data.campaign_type
        campaign.version = campaign_data.version.strip()
        campaign.status = campaign_data.status
        campaign.start_date = campaign_data.start_date
        campaign.end_date = campaign_data.end_date

        db.commit()
        db.refresh(campaign)

        return campaign


@app.delete("/api/campaigns/{campaign_id}")
def delete_campaign(campaign_id: int):
    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)

        if campaign is None:
            raise HTTPException(
                status_code=404,
                detail="Campaña no encontrada."
            )

        test_case_exists = db.query(TestCase).filter(
            TestCase.campaign_id == campaign_id
        ).first()

        if test_case_exists:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede eliminar esta campaña porque contiene "
                    "casos de prueba. Elimina primero sus casos."
                )
            )

        db.delete(campaign)
        db.commit()

        return {
            "message": "Campaña eliminada correctamente.",
            "id": campaign_id
        }


# --------------------------------------------------
# 9. GESTIÓN DE CASOS DE PRUEBA
# --------------------------------------------------

@app.get(
    "/api/campaigns/{campaign_id}/test-cases",
    response_model=list[TestCaseResponse],
)
def get_campaign_test_cases(campaign_id: int):
    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)
        if campaign is None:
            raise HTTPException(status_code=404, detail="Campaña no encontrada.")
        return db.query(TestCase).filter(
            TestCase.campaign_id == campaign_id
        ).order_by(TestCase.id.asc()).all()


@app.post(
    "/api/test-cases",
    response_model=TestCaseResponse,
    status_code=201,
)
def create_test_case(test_case_data: TestCaseCreate):
    with SessionLocal() as db:
        values = test_case_data.model_dump()
        if test_case_data.project_id is not None:
            project = db.get(Project, test_case_data.project_id)
            if project is None:
                raise HTTPException(status_code=404, detail="El proyecto seleccionado no existe.")
            campaign = get_project_case_campaign(db, project.id)
            values["campaign_id"] = campaign.id
        elif test_case_data.campaign_id is not None:
            campaign = db.get(Campaign, test_case_data.campaign_id)
            if campaign is None:
                raise HTTPException(status_code=404, detail="La campaña seleccionada no existe.")
            values["project_id"] = campaign.project_id
        else:
            raise HTTPException(status_code=422, detail="Selecciona un proyecto para el caso.")

        test_case = TestCase(**values)
        db.add(test_case)
        db.commit()
        db.refresh(test_case)
        return test_case


@app.put(
    "/api/test-cases/{test_case_id}",
    response_model=TestCaseResponse,
)
def update_test_case(test_case_id: int, test_case_data: TestCaseUpdate):
    with SessionLocal() as db:
        test_case = db.get(TestCase, test_case_id)
        if test_case is None:
            raise HTTPException(status_code=404, detail="Caso de prueba no encontrado.")

        values = test_case_data.model_dump()
        if test_case_data.project_id is not None:
            if db.get(Project, test_case_data.project_id) is None:
                raise HTTPException(status_code=404, detail="El proyecto seleccionado no existe.")
            campaign = get_project_case_campaign(db, test_case_data.project_id)
            values["campaign_id"] = campaign.id
        elif test_case_data.campaign_id is not None:
            campaign = db.get(Campaign, test_case_data.campaign_id)
            if campaign is None:
                raise HTTPException(status_code=404, detail="La campaña seleccionada no existe.")
            values["project_id"] = campaign.project_id
        else:
            raise HTTPException(status_code=422, detail="Selecciona un proyecto para el caso.")

        for field, value in values.items():
            setattr(test_case, field, value)

        db.commit()
        db.refresh(test_case)
        return test_case


@app.delete("/api/test-cases/{test_case_id}")
def delete_test_case(test_case_id: int):
    with SessionLocal() as db:
        test_case = db.get(TestCase, test_case_id)
        if test_case is None:
            raise HTTPException(status_code=404, detail="Caso de prueba no encontrado.")

        evidence_exists = db.query(Evidence).filter(
            Evidence.test_case_id == test_case_id
        ).first()
        if evidence_exists:
            raise HTTPException(
                status_code=409,
                detail="Elimina primero las evidencias asociadas a este caso.",
            )

        db.delete(test_case)
        db.commit()
        return {"message": "Caso de prueba eliminado correctamente.", "id": test_case_id}


def get_project_case_campaign(db, project_id: int) -> Campaign:
    campaign = db.query(Campaign).filter(
        Campaign.project_id == project_id
    ).order_by(Campaign.id.asc()).first()
    if campaign is None:
        campaign = Campaign(
            project_id=project_id,
            name="Casos del proyecto",
            description="Agrupación interna para compatibilidad con datos antiguos.",
            campaign_type="Otro",
            status="En curso",
        )
        db.add(campaign)
        db.flush()
    return campaign


@app.get(
    "/api/projects/{project_id}/test-cases",
    response_model=list[TestCaseResponse],
)
def get_project_test_cases(project_id: int):
    with SessionLocal() as db:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        return db.query(TestCase).filter(
            TestCase.project_id == project_id
        ).order_by(TestCase.id.asc()).all()


@app.post(
    "/api/projects/{project_id}/test-cases",
    response_model=TestCaseResponse,
    status_code=201,
)
def create_project_test_case(project_id: int, data: TestCaseCreate):
    with SessionLocal() as db:
        if db.get(Project, project_id) is None:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        campaign = get_project_case_campaign(db, project_id)
        values = data.model_dump(exclude={"campaign_id", "project_id"})
        test_case = TestCase(
            **values,
            campaign_id=campaign.id,
            project_id=project_id,
        )
        db.add(test_case)
        db.commit()
        db.refresh(test_case)
        return test_case


@app.get("/api/projects/{project_id}/test-cases/template")
def download_project_test_case_template(project_id: int):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    with SessionLocal() as db:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Casos de prueba"
    sheet.append(TEST_CASE_HEADERS)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="166534")
    filename = f"plantilla-casos-proyecto-{project_id}.xlsx"
    path = EXPORTS_DIR / filename
    workbook.save(path)
    return FileResponse(
        path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.post("/api/projects/{project_id}/test-cases/import-excel")
async def import_project_test_cases(project_id: int, file: UploadFile = File(...)):
    from openpyxl import load_workbook

    with SessionLocal() as db:
        if db.get(Project, project_id) is None:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        campaign = get_project_case_campaign(db, project_id)
        campaign_id = campaign.id
        db.commit()

    contents = await file.read()
    try:
        workbook = load_workbook(io.BytesIO(contents), data_only=True)
    except Exception as error:
        raise HTTPException(status_code=422, detail="El archivo no es un Excel .xlsx válido.") from error

    sheet = workbook.active
    header_positions = {
        str(sheet.cell(1, column).value or "").strip(): column
        for column in range(1, sheet.max_column + 1)
    }
    if not any(header in header_positions for header in TEST_CASE_HEADERS[1:]):
        raise HTTPException(status_code=422, detail="No se reconocen las columnas de la plantilla CeroFallos.")

    def cell_value(row: int, header: str) -> str:
        column = header_positions.get(header)
        value = sheet.cell(row, column).value if column else None
        return "" if value is None else str(value).strip()

    imported = 0
    errors = []
    with SessionLocal() as db:
        for row in range(2, sheet.max_row + 1):
            if not any(sheet.cell(row, column).value for column in range(1, sheet.max_column + 1)):
                continue
            status = cell_value(row, "Estado V.1") or "Pendiente"
            if status not in {"Correcto", "Fallido", "Bloqueado", "Pendiente", "No aplica"}:
                errors.append(f"Fila {row}: estado desconocido «{status}»; se asignó Pendiente.")
                status = "Pendiente"
            test_case = TestCase(
                campaign_id=campaign_id,
                project_id=project_id,
                module_page=cell_value(row, "Módulo / Página"),
                functionality=cell_value(row, "Funcionalidad"),
                test_case=cell_value(row, "Caso de Prueba"),
                preconditions=cell_value(row, "Precondiciones"),
                steps=cell_value(row, "Pasos a Seguir"),
                input_data=cell_value(row, "Datos de Entrada"),
                expected_result=cell_value(row, "Resultado Esperado"),
                obtained_result=cell_value(row, "Resultado Obtenido"),
                incident_type=cell_value(row, "Tipo de Incidencia"),
                category=cell_value(row, "Categoría"),
                status_v1=status,
                responsible=cell_value(row, "Responsable"),
                observations_v1=cell_value(row, "Observaciones V.1"),
                img_v1=cell_value(row, "IMG V.1"),
                verification=cell_value(row, "Verificación"),
                verification_date_observations=cell_value(row, "Observaciones Fecha Verificación"),
                status_v2=cell_value(row, "Estado V.2"),
                observations_v2=cell_value(row, "Observaciones V.2"),
                status_v2_date_observations=cell_value(row, "FECHA ESTADO V.2 y OBSERVACIONES"),
                img_v2=cell_value(row, "IMG V.2"),
            )
            db.add(test_case)
            imported += 1
        db.commit()
    return {"imported": imported, "errors": errors}


@app.get("/api/dashboard")
def get_dashboard():
    with SessionLocal() as db:
        test_cases = db.query(TestCase).all()
        incidents = sum(
            1 for test_case in test_cases
            if test_case.status_v1 == "Fallido"
            or bool(test_case.incident_type)
        )
        executed = sum(
            1 for test_case in test_cases
            if test_case.status_v1 in {"Correcto", "Fallido", "No aplica"}
        )
        status_counts = {
            status: sum(1 for test_case in test_cases if test_case.status_v1 == status)
            for status in ("Correcto", "Fallido", "Bloqueado", "Pendiente", "No aplica")
        }
        resolved_test_cases = status_counts["Correcto"] + status_counts["Fallido"]
        total = len(test_cases)
        status_percentages = {
            status: round((count / total * 100) if total else 0, 1)
            for status, count in status_counts.items()
        }
        return {
            "projects": db.query(Project).count(),
            "test_cases": len(test_cases),
            "executed": executed,
            "incidents": incidents,
            "coverage_percentage": round((executed / total * 100) if total else 0, 1),
            "success_percentage": round(
                (status_counts["Correcto"] / resolved_test_cases * 100)
                if resolved_test_cases else 0,
                1,
            ),
            "failure_percentage": round(
                (status_counts["Fallido"] / resolved_test_cases * 100)
                if resolved_test_cases else 0,
                1,
            ),
            "status_counts": status_counts,
            "status_percentages": status_percentages,
            "recent_projects": [
                {
                    "id": project.id,
                    "name": project.name,
                    "description": project.description,
                    "created_at": project.created_at,
                    "updated_at": project.updated_at,
                }
                for project in db.query(Project).order_by(Project.created_at.desc()).limit(5).all()
            ],
        }


# --------------------------------------------------
# 10. EVIDENCIAS
# --------------------------------------------------

@app.post(
    "/api/test-cases/{test_case_id}/evidences",
    response_model=EvidenceResponse,
)
async def upload_evidence(
    test_case_id: int,
    version: str = Form("V.1"),
    file: UploadFile = File(...),
):
    if version not in {"V.1", "V.2"}:
        raise HTTPException(status_code=422, detail="La versión debe ser V.1 o V.2.")

    with SessionLocal() as db:
        test_case = db.get(TestCase, test_case_id)
        if test_case is None:
            raise HTTPException(status_code=404, detail="Caso de prueba no encontrado.")

        extension = Path(file.filename or "").suffix.lower()
        if extension not in {".png", ".jpg", ".jpeg"}:
            raise HTTPException(status_code=415, detail="Las evidencias deben ser PNG o JPG.")
        content = await file.read()
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="La imagen debe ocupar como máximo 10 MB.")

        test_case_dir = EVIDENCE_DIR / f"test-case-{test_case_id}" / version
        test_case_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
        safe_name = Path(file.filename or "evidence").name
        filename = f"{timestamp}_{safe_name}"
        destination = test_case_dir / filename
        destination.write_bytes(content)

        relative_path = destination.relative_to(BASE_DIR).as_posix()
        evidence = Evidence(
            test_case_id=test_case_id,
            version=version,
            filename=filename,
            relative_path=relative_path,
        )
        db.add(evidence)
        db.commit()
        db.refresh(evidence)
        return evidence


@app.get(
    "/api/test-cases/{test_case_id}/evidences",
    response_model=list[EvidenceResponse],
)
def get_evidences(test_case_id: int):
    with SessionLocal() as db:
        return db.query(Evidence).filter(
            Evidence.test_case_id == test_case_id
        ).order_by(Evidence.created_at.desc()).all()


@app.get("/api/evidences/{evidence_id}/file")
def get_evidence_file(evidence_id: int):
    with SessionLocal() as db:
        evidence = db.get(Evidence, evidence_id)
        if evidence is None:
            raise HTTPException(status_code=404, detail="Evidencia no encontrada.")
        path = BASE_DIR / evidence.relative_path
        if not path.exists():
            raise HTTPException(status_code=404, detail="El archivo ya no existe.")
        return FileResponse(path, filename=Path(evidence.filename).name)


@app.delete("/api/evidences/{evidence_id}")
def delete_evidence(evidence_id: int):
    with SessionLocal() as db:
        evidence = db.get(Evidence, evidence_id)
        if evidence is None:
            raise HTTPException(status_code=404, detail="Evidencia no encontrada.")
        path = BASE_DIR / evidence.relative_path
        db.delete(evidence)
        db.commit()
        if path.exists():
            path.unlink()
        return {"message": "Evidencia eliminada correctamente.", "id": evidence_id}


# --------------------------------------------------
# 11. INFORMES RÁPIDOS
# --------------------------------------------------

@app.post("/api/quick-reports", response_model=QuickReportResponse, status_code=201)
def create_quick_report(report_data: QuickReportCreate):
    with SessionLocal() as db:
        report = QuickReport(
            **report_data.model_dump(exclude={"draft"}),
            draft="true" if report_data.draft else "false",
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report


@app.get("/api/quick-reports", response_model=list[QuickReportResponse])
def get_quick_reports():
    with SessionLocal() as db:
        return db.query(QuickReport).order_by(QuickReport.created_at.desc()).all()


@app.put("/api/quick-reports/{report_id}", response_model=QuickReportResponse)
def update_quick_report(report_id: int, report_data: QuickReportCreate):
    with SessionLocal() as db:
        report = db.get(QuickReport, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Informe no encontrado.")
        for field, value in report_data.model_dump(exclude={"draft"}).items():
            setattr(report, field, value)
        report.draft = "true" if report_data.draft else "false"
        db.commit()
        db.refresh(report)
        return report


@app.delete("/api/quick-reports/{report_id}")
def delete_quick_report(report_id: int):
    with SessionLocal() as db:
        report = db.get(QuickReport, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Informe no encontrado.")
        evidence = db.query(QuickReportEvidence).filter(
            QuickReportEvidence.report_id == report_id
        ).all()
        for item in evidence:
            path = BASE_DIR / item.relative_path
            if path.exists():
                path.unlink()
            db.delete(item)
        if report.source_document:
            source_path = BASE_DIR / report.source_document
            if source_path.exists():
                source_path.unlink()
        db.delete(report)
        db.commit()
        return {"message": "Informe eliminado correctamente.", "id": report_id}


@app.post("/api/quick-reports/import-word", status_code=201)
async def import_quick_report_word(file: UploadFile = File(...)):
    from docx import Document

    if not (file.filename or "").lower().endswith(".docx"):
        raise HTTPException(status_code=415, detail="Selecciona un documento .docx.")
    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="El documento supera el límite de 20 MB.")
    try:
        document = Document(io.BytesIO(content))
    except Exception as error:
        raise HTTPException(status_code=422, detail="No se pudo leer el documento Word.") from error

    paragraph_text = [
        paragraph.text.strip()
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]
    table_text = [
        " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
        for table in document.tables
        for row in table.rows
    ]
    source_text = "\n".join(paragraph_text + [line for line in table_text if line])
    with SessionLocal() as db:
        report = QuickReport(
            application_name=Path(file.filename or "").stem,
            observations=source_text,
            draft="true",
            source_document="",
        )
        db.add(report)
        db.flush()
        report_dir = PROJECTS_DIR / "informes" / str(report.id)
        report_dir.mkdir(parents=True, exist_ok=True)
        source_path = report_dir / "documento-original.docx"
        source_path.write_bytes(content)
        report.source_document = source_path.relative_to(BASE_DIR).as_posix()

        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            for member in archive.namelist():
                if not member.startswith("word/media/"):
                    continue
                extension = Path(member).suffix.lower()
                if extension not in {".png", ".jpg", ".jpeg"}:
                    continue
                filename = Path(member).name
                destination = report_dir / filename
                destination.write_bytes(archive.read(member))
                db.add(QuickReportEvidence(
                    report_id=report.id,
                    filename=filename,
                    relative_path=destination.relative_to(BASE_DIR).as_posix(),
                ))
        db.commit()
        db.refresh(report)
        attachments = db.query(QuickReportEvidence).filter(
            QuickReportEvidence.report_id == report.id
        ).count()
        return {
            "report": QuickReportResponse.model_validate(report),
            "image_count": attachments,
        }


@app.post(
    "/api/quick-reports/{report_id}/evidences",
    response_model=list[ReportEvidenceResponse],
)
async def upload_quick_report_evidences(
    report_id: int,
    files: list[UploadFile] = File(...),
):
    with SessionLocal() as db:
        report = db.get(QuickReport, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Informe no encontrado.")

        evidence_dir = PROJECTS_DIR / "informes" / str(report_id) / "evidencias"
        evidence_dir.mkdir(parents=True, exist_ok=True)
        new_evidence = []
        for upload in files:
            extension = Path(upload.filename or "").suffix.lower()
            if extension not in {".png", ".jpg", ".jpeg"}:
                raise HTTPException(status_code=415, detail="Las evidencias deben ser PNG o JPG.")
            content = await upload.read()
            if len(content) > 10 * 1024 * 1024:
                raise HTTPException(status_code=413, detail="Cada imagen debe ocupar como máximo 10 MB.")
            filename = f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{Path(upload.filename or 'imagen').name}"
            destination = evidence_dir / filename
            destination.write_bytes(content)
            evidence = QuickReportEvidence(
                report_id=report_id,
                filename=filename,
                relative_path=destination.relative_to(BASE_DIR).as_posix(),
            )
            db.add(evidence)
            new_evidence.append(evidence)
        db.commit()
        for evidence in new_evidence:
            db.refresh(evidence)
        return new_evidence


@app.get(
    "/api/quick-reports/{report_id}/evidences",
    response_model=list[ReportEvidenceResponse],
)
def get_quick_report_evidences(report_id: int):
    with SessionLocal() as db:
        if db.get(QuickReport, report_id) is None:
            raise HTTPException(status_code=404, detail="Informe no encontrado.")
        return db.query(QuickReportEvidence).filter(
            QuickReportEvidence.report_id == report_id
        ).order_by(QuickReportEvidence.created_at.asc()).all()


@app.get("/api/quick-reports/{report_id}/evidences/{evidence_id}/file")
def get_quick_report_evidence_file(report_id: int, evidence_id: int):
    with SessionLocal() as db:
        evidence = db.get(QuickReportEvidence, evidence_id)
        if evidence is None or evidence.report_id != report_id:
            raise HTTPException(status_code=404, detail="Evidencia no encontrada.")
        path = BASE_DIR / evidence.relative_path
        if not path.exists():
            raise HTTPException(status_code=404, detail="El archivo de evidencia no existe.")
        return FileResponse(path, filename=evidence.filename)


def prepare_report_text(report: QuickReport):
    known_spanish_words = {
        "aplicación", "aplicaciones", "aplicacion", "aplicaciones",
        "funciona", "funcionan", "funcionaba", "funcionamiento", "funcionar",
        "realizo", "realiza", "realizan", "realizado", "realizada", "realizar",
        "respondido", "respondida", "ocurrido", "ocurrida", "probado", "probada",
        "probando", "revisado", "revisada", "comprobado", "comprobada",
        "ejecutado", "ejecutada", "verificado", "verificada", "registrado",
        "registrada", "fallido", "fallida", "correcto", "correcta", "pendiente",
        "resultado", "resultados", "prueba", "pruebas", "caso", "casos",
        "usuario", "usuarios", "entorno", "sistema", "mensaje", "mensajes",
        "incidencia", "incidencias", "evidencia", "evidencias", "captura",
        "capturas", "desarrollo", "funcionalidad", "módulo", "modulo",
        "esperado", "obtenido", "correctamente", "validado", "validada",
        "error", "errores", "fallo", "fallos", "bloqueado", "bloqueada",
        "ha", "han", "he", "hemos", "había", "habian", "habían",
    }
    known_typos = {
        "prueva": "prueba",
        "herror": "error",
        "incidensia": "incidencia",
        "aplicasion": "aplicación",
        "aplicacion": "aplicación",
        "funcion": "función",
        "verificacion": "verificación",
        "observacion": "observación",
        "ortografia": "ortografía",
        "especificacion": "especificación",
        "configuracion": "configuración",
        "informacion": "información",
        "reproduccion": "reproducción",
    }

    def correct_text(value: str) -> str:
        if not value:
            return ""
        text = " ".join(value.strip().split())

        def correct_word(match: re.Match[str]) -> str:
            word = match.group(0)
            lower_word = word.lower()
            if word.isupper() or any(char.isdigit() for char in word):
                return word
            suggestion = known_typos.get(lower_word)
            if suggestion is None and len(word) >= 4 and lower_word not in known_spanish_words:
                candidates = spanish_spellchecker.candidates(lower_word) or set()
                safe_candidates = [
                    candidate for candidate in candidates
                    if spanish_spellchecker.word_frequency.dictionary.get(candidate, 0) >= 100
                    and difflib.SequenceMatcher(None, lower_word, candidate).ratio() >= 0.8
                ]
                if safe_candidates:
                    suggestion = max(
                        safe_candidates,
                        key=lambda candidate: spanish_spellchecker.word_frequency.dictionary.get(candidate, 0),
                    )
            if not suggestion or suggestion == lower_word:
                return word
            if word[0].isupper():
                return suggestion.capitalize()
            return suggestion

        text = re.sub(r"\b[\wáéíóúüñÁÉÍÓÚÜÑ]+\b", correct_word, text)
        text = re.sub(r"\b(no|se|lo que|ya) a (?=(?:respondido|ocurrido|realizado|ejecutado|verificado)\b)", r"\1 ha ", text, flags=re.IGNORECASE)
        if text:
            text = text[0].upper() + text[1:]
        if text and text[-1] not in ".!?":
            text += "."
        return text

    tests = correct_text(report.tests_performed)
    result = correct_text(report.result)
    incidents = correct_text(report.incidents)
    evidence = correct_text(report.evidence)
    observations = correct_text(report.observations)
    developer_summary = correct_text(report.developer_summary)

    summary_parts = []
    if tests:
        summary_parts.append(f"Se realizaron estas pruebas: {tests}")
    if result:
        summary_parts.append(f"Resultado: {result}")
    if incidents:
        summary_parts.append(f"Incidencias que requieren atención: {incidents}")
    if not summary_parts:
        summary_parts.append("No se han registrado resultados suficientes.")
    summary = developer_summary or " ".join(summary_parts)

    return {
        "tests_performed": tests,
        "result": result,
        "incidents": incidents,
        "evidence": evidence,
        "observations": observations,
        "summary": summary,
        "developer_summary": summary,
    }


@app.post("/api/quick-reports/{report_id}/prepare")
def prepare_quick_report(report_id: int):
    with SessionLocal() as db:
        report = db.get(QuickReport, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Informe no encontrado.")
        return prepare_report_text(report)


@app.post("/api/quick-reports/prepare-text")
def prepare_unsaved_quick_report(report_data: QuickReportCreate):
    values = report_data.model_dump(exclude={"draft"})
    values["draft"] = "true" if report_data.draft else "false"
    return prepare_report_text(QuickReport(**values))


@app.get("/api/quick-reports/{report_id}/export/pdf")
def export_quick_report_pdf(report_id: int):
    from reportlab.lib.utils import ImageReader
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    with SessionLocal() as db:
        report = db.get(QuickReport, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Informe no encontrado.")
        image_paths = [
            BASE_DIR / evidence.relative_path
            for evidence in db.query(QuickReportEvidence).filter(
                QuickReportEvidence.report_id == report_id
            ).all()
        ]

    prepared = prepare_report_text(report)
    filename = f"informe-rapido-{report_id}.pdf"
    path = EXPORTS_DIR / filename
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle(f"Informe QA - {report.application_name}")
    y = 800

    for text, size in (
        ("CeroFallos - Informe de pruebas", 18),
        (report.application_name or "Aplicación sin nombre", 14),
        (f"Módulo: {report.module or 'Sin módulo'}", 11),
        (f"Versión: {report.version or 'Sin versión'} | Entorno: {report.environment or 'Sin entorno'}", 11),
    ):
        pdf.setFont("Helvetica-Bold" if size >= 14 else "Helvetica", size)
        pdf.drawString(40, y, text[:110])
        y -= 32 if size >= 14 else 22

    sections = (
        ("Resumen ejecutivo", prepared["summary"]),
        ("Pruebas realizadas", prepared["tests_performed"]),
        ("Resultado", prepared["result"]),
        ("Incidencias", prepared["incidents"] or "No se registraron incidencias."),
        ("Evidencias", prepared["evidence"] or (
            "Imágenes adjuntas al informe." if image_paths else
            "Recordatorio: no se han adjuntado imágenes. Añade capturas si comunicas una incidencia."
        )),
        ("Observaciones", prepared["observations"] or "Sin observaciones."),
        ("Opinión personal del QA (sección independiente)", report.qa_rating or "No incluida."),
    )
    pdf.setFont("Helvetica", 10)
    for title, value in sections:
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(40, y, title)
        y -= 18
        pdf.setFont("Helvetica", 10)
        for line in str(value).split("\n"):
            while len(line) > 95:
                pdf.drawString(40, y, line[:95])
                line = line[95:]
                y -= 14
            pdf.drawString(40, y, line)
            y -= 14
            if y < 50:
                pdf.showPage()
                y = 800

    for image_path in image_paths:
        if not image_path.exists():
            continue
        try:
            image = ImageReader(str(image_path))
            image_width, image_height = image.getSize()
            max_width, max_height = 500, 300
            scale = min(max_width / image_width, max_height / image_height)
            rendered_width, rendered_height = image_width * scale, image_height * scale
            if y - rendered_height < 50:
                pdf.showPage()
                y = 800
            pdf.drawImage(
                image,
                40,
                y - rendered_height,
                width=rendered_width,
                height=rendered_height,
                preserveAspectRatio=True,
                mask="auto",
            )
            y -= rendered_height + 20
        except OSError:
            continue

    pdf.save()
    return FileResponse(path, filename=filename, media_type="application/pdf")


@app.get("/api/quick-reports/{report_id}/export/word")
def export_quick_report_word(report_id: int):
    from docx import Document
    from docx.shared import Inches

    with SessionLocal() as db:
        report = db.get(QuickReport, report_id)
        if report is None:
            raise HTTPException(status_code=404, detail="Informe no encontrado.")
        image_paths = [
            BASE_DIR / evidence.relative_path
            for evidence in db.query(QuickReportEvidence).filter(
                QuickReportEvidence.report_id == report_id
            ).all()
        ]

    prepared = prepare_report_text(report)
    document = Document()
    document.add_heading("Informe de pruebas", level=1)
    document.add_paragraph(report.application_name or "Aplicación sin nombre")
    document.add_paragraph(f"Módulo: {report.module or 'Sin módulo'}")
    document.add_paragraph(f"Versión: {report.version or 'Sin versión'}")
    document.add_paragraph(f"Entorno: {report.environment or 'Sin entorno'}")

    for title, value in (
        ("Resumen ejecutivo", prepared["summary"]),
        ("Pruebas realizadas", prepared["tests_performed"]),
        ("Resultado", prepared["result"]),
        ("Incidencias", prepared["incidents"] or "No se registraron incidencias."),
        ("Evidencias", prepared["evidence"] or (
            "Imágenes adjuntas al informe." if image_paths else
            "Recordatorio: no se han adjuntado imágenes. Añade capturas si comunicas una incidencia."
        )),
        ("Observaciones", prepared["observations"] or "Sin observaciones."),
        ("Opinión personal del QA (sección independiente)", report.qa_rating or "No incluida."),
    ):
        document.add_heading(title, level=2)
        document.add_paragraph(value)
    if image_paths:
        document.add_heading("Imágenes adjuntas", level=2)
        for image_path in image_paths:
            if image_path.exists():
                document.add_picture(str(image_path), width=Inches(5.8))

    filename = f"informe-rapido-{report_id}.docx"
    path = EXPORTS_DIR / filename
    document.save(path)
    return FileResponse(path, filename=filename, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")


# --------------------------------------------------
# 12. COPIAS DE SEGURIDAD
# --------------------------------------------------

@app.post("/api/backups")
def create_backup():
    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    filename = f"cerofallos-backup-{timestamp}.zip"
    destination = BACKUPS_DIR / filename

    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        database_path = DATABASE_DIR / "cerofallos.db"
        if database_path.exists():
            archive.write(database_path, "database/cerofallos.db")
        for evidence_file in EVIDENCE_DIR.rglob("*"):
            if evidence_file.is_file():
                archive.write(evidence_file, evidence_file.relative_to(BASE_DIR).as_posix())

    return {
        "filename": filename,
        "path": destination.relative_to(BASE_DIR).as_posix(),
        "size": destination.stat().st_size,
        "created_at": datetime.utcnow().isoformat(),
    }


@app.get("/api/backups")
def list_backups():
    return [
        {
            "filename": backup.name,
            "path": backup.relative_to(BASE_DIR).as_posix(),
            "size": backup.stat().st_size,
            "created_at": datetime.utcfromtimestamp(backup.stat().st_mtime).isoformat(),
        }
        for backup in sorted(BACKUPS_DIR.glob("*.zip"), reverse=True)
    ]


@app.get("/api/backups/schedule")
def get_backup_schedule():
    schedule_path = BACKUPS_DIR / "schedule.json"
    if not schedule_path.exists():
        return {"enabled": False, "interval_hours": 24}
    try:
        return json.loads(schedule_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"enabled": False, "interval_hours": 24}


@app.put("/api/backups/schedule")
def update_backup_schedule(enabled: bool = False, interval_hours: int = 24):
    if interval_hours < 1:
        raise HTTPException(status_code=422, detail="El intervalo debe ser de al menos una hora.")
    schedule = {"enabled": enabled, "interval_hours": interval_hours}
    (BACKUPS_DIR / "schedule.json").write_text(
        json.dumps(schedule, ensure_ascii=False),
        encoding="utf-8",
    )
    return schedule


@app.post("/api/backups/{filename}/restore")
def restore_backup(filename: str):
    backup = BACKUPS_DIR / Path(filename).name
    if not backup.exists():
        raise HTTPException(status_code=404, detail="Copia de seguridad no encontrada.")

    with zipfile.ZipFile(backup, "r") as archive:
        archive.extract("database/cerofallos.db", BASE_DIR)
        for member in archive.namelist():
            if member.startswith("projects/evidencias/"):
                archive.extract(member, BASE_DIR)

    return {"message": "Copia de seguridad restaurada correctamente.", "filename": backup.name}


# --------------------------------------------------
# 13. IMPORTACIÓN Y EXPORTACIÓN
# --------------------------------------------------

TEST_CASE_HEADERS = [
    "ID",
    "Módulo / Página",
    "Funcionalidad",
    "Caso de Prueba",
    "Precondiciones",
    "Pasos a Seguir",
    "Datos de Entrada",
    "Resultado Esperado",
    "Resultado Obtenido",
    "Tipo de Incidencia",
    "Categoría",
    "Estado V.1",
    "Responsable",
    "Fecha",
    "Observaciones V.1",
    "IMG V.1",
    "Verificación",
    "Observaciones Fecha Verificación",
    "Estado V.2",
    "Observaciones V.2",
    "FECHA ESTADO V.2 y OBSERVACIONES",
    "IMG V.2",
]


@app.post("/api/campaigns/{campaign_id}/import-excel")
async def import_campaign_excel(campaign_id: int, file: UploadFile = File(...)):
    from openpyxl import load_workbook

    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)
        if campaign is None:
            raise HTTPException(status_code=404, detail="Campaña no encontrada.")

    contents = await file.read()
    with NamedTemporaryFile(suffix=".xlsx", delete=False) as temp:
        temp.write(contents)
        temp_path = temp.name

    try:
        workbook = load_workbook(temp_path, data_only=True)
        sheet = workbook.active
        headers = [str(sheet.cell(1, column).value or "").strip() for column in range(1, sheet.max_column + 1)]
        header_positions = {header: index + 1 for index, header in enumerate(headers)}
        imported = 0
        errors = []

        def value(row: int, header: str):
            column = header_positions.get(header)
            if not column:
                return ""
            cell = sheet.cell(row, column).value
            return "" if cell is None else str(cell).strip()

        with SessionLocal() as db:
            for row in range(2, sheet.max_row + 1):
                if not any(sheet.cell(row, column).value for column in range(1, sheet.max_column + 1)):
                    continue
                status_v1 = value(row, "Estado V.1") or "Pendiente"
                if status_v1 not in {"Correcto", "Fallido", "Bloqueado", "Pendiente", "No aplica"}:
                    errors.append(f"Fila {row}: estado V.1 no reconocido ('{status_v1}')")
                    status_v1 = "Pendiente"

                test_case = TestCase(
                    campaign_id=campaign_id,
                    project_id=campaign.project_id,
                    module_page=value(row, "Módulo / Página"),
                    functionality=value(row, "Funcionalidad"),
                    test_case=value(row, "Caso de Prueba"),
                    preconditions=value(row, "Precondiciones"),
                    steps=value(row, "Pasos a Seguir"),
                    input_data=value(row, "Datos de Entrada"),
                    expected_result=value(row, "Resultado Esperado"),
                    obtained_result=value(row, "Resultado Obtenido"),
                    incident_type=value(row, "Tipo de Incidencia"),
                    category=value(row, "Categoría"),
                    status_v1=status_v1,
                    responsible=value(row, "Responsable"),
                    observations_v1=value(row, "Observaciones V.1"),
                    img_v1=value(row, "IMG V.1"),
                    verification=value(row, "Verificación"),
                    verification_date_observations=value(row, "Observaciones Fecha Verificación"),
                    status_v2=value(row, "Estado V.2"),
                    observations_v2=value(row, "Observaciones V.2"),
                    status_v2_date_observations=value(row, "FECHA ESTADO V.2 y OBSERVACIONES"),
                    img_v2=value(row, "IMG V.2"),
                )
                db.add(test_case)
                imported += 1
            db.commit()

        return {"imported": imported, "errors": errors}
    finally:
        Path(temp_path).unlink(missing_ok=True)


@app.get("/api/campaigns/{campaign_id}/export/excel")
def export_campaign_excel(campaign_id: int):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)
        if campaign is None:
            raise HTTPException(status_code=404, detail="Campaña no encontrada.")
        test_cases = db.query(TestCase).filter(TestCase.campaign_id == campaign_id).all()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Casos de prueba"
    sheet.append(TEST_CASE_HEADERS)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="166534")

    for test_case in test_cases:
        sheet.append([
            test_case.id,
            test_case.module_page,
            test_case.functionality,
            test_case.test_case,
            test_case.preconditions,
            test_case.steps,
            test_case.input_data,
            test_case.expected_result,
            test_case.obtained_result,
            test_case.incident_type,
            test_case.category,
            test_case.status_v1,
            test_case.responsible,
            test_case.test_date.isoformat() if test_case.test_date else "",
            test_case.observations_v1,
            test_case.img_v1,
            test_case.verification,
            test_case.verification_date_observations,
            test_case.status_v2,
            test_case.observations_v2,
            test_case.status_v2_date_observations,
            test_case.img_v2,
        ])

    filename = f"campana-{campaign_id}-casos.xlsx"
    path = EXPORTS_DIR / filename
    workbook.save(path)
    return FileResponse(path, filename=filename, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.get("/api/projects/{project_id}/export/excel")
def export_project_excel(project_id: int):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    with SessionLocal() as db:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        campaigns = db.query(Campaign).filter(Campaign.project_id == project_id).all()
        test_cases = db.query(TestCase).filter(
            TestCase.project_id == project_id
        ).all()
        evidence_rows = db.query(
            Evidence.test_case_id,
            Evidence.version,
            Evidence.filename,
        ).join(TestCase, Evidence.test_case_id == TestCase.id).filter(
            TestCase.project_id == project_id
        ).all()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Mis casos de prueba"
    project_headers = ["Proyecto", "Campaña", *TEST_CASE_HEADERS]
    sheet.append(project_headers)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="166534")

    campaign_names = {campaign.id: campaign.name for campaign in campaigns}
    evidence_names: dict[int, dict[str, list[str]]] = {}
    for test_case_id, version, evidence_filename in evidence_rows:
        evidence_names.setdefault(test_case_id, {}).setdefault(version, []).append(evidence_filename)
    for test_case in test_cases:
        sheet.append([
            project.name,
            campaign_names.get(test_case.campaign_id, ""),
            test_case.id,
            test_case.module_page,
            test_case.functionality,
            test_case.test_case,
            test_case.preconditions,
            test_case.steps,
            test_case.input_data,
            test_case.expected_result,
            test_case.obtained_result,
            test_case.incident_type,
            test_case.category,
            test_case.status_v1,
            test_case.responsible,
            test_case.test_date.isoformat() if test_case.test_date else "",
            test_case.observations_v1,
            test_case.img_v1 or "; ".join(evidence_names.get(test_case.id, {}).get("V.1", [])),
            test_case.verification,
            test_case.verification_date_observations,
            test_case.status_v2,
            test_case.observations_v2,
            test_case.status_v2_date_observations,
            test_case.img_v2 or "; ".join(evidence_names.get(test_case.id, {}).get("V.2", [])),
        ])

    filename = f"proyecto-{project_id}-casos.xlsx"
    path = EXPORTS_DIR / filename
    workbook.save(path)
    return FileResponse(
        path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.get("/api/projects/{project_id}/report/pdf")
def export_project_report_pdf(project_id: int):
    from reportlab.lib.utils import ImageReader
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    with SessionLocal() as db:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        cases = db.query(TestCase).filter(TestCase.project_id == project_id).order_by(TestCase.id).all()
        evidence_rows = db.query(
            Evidence.test_case_id,
            Evidence.relative_path,
        ).join(
                TestCase, Evidence.test_case_id == TestCase.id
            ).filter(TestCase.project_id == project_id).all()
    evidence_paths: dict[int, list[Path]] = {}
    for test_case_id, relative_path in evidence_rows:
        evidence_paths.setdefault(test_case_id, []).append(BASE_DIR / relative_path)
    evidence_cases = set(evidence_paths)

    total = len(cases)
    executed = sum(case.status_v1 in {"Correcto", "Fallido", "No aplica"} for case in cases)
    passed = sum(case.status_v1 == "Correcto" for case in cases)
    failed = sum(case.status_v1 == "Fallido" for case in cases)
    pending = sum(case.status_v1 == "Pendiente" for case in cases)
    blocked = sum(case.status_v1 == "Bloqueado" for case in cases)
    issues_without_images = sum(
        case.status_v1 == "Fallido"
        and case.id not in evidence_cases
        and not case.img_v1
        for case in cases
    )

    filename = f"informe-proyecto-{project_id}.pdf"
    path = EXPORTS_DIR / filename
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle(f"Informe QA - {project.name}")
    width, height = A4
    y = height - 55

    def write_section(title: str, text: str, bold=False):
        nonlocal y
        content = title if not text else f"{title}: {text}"
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", 11 if bold else 9)
        for paragraph in content.splitlines() or [""]:
            line = paragraph
            while line:
                pdf.drawString(42, y, line[:105])
                line = line[105:]
                y -= 14
                if y < 48:
                    pdf.showPage()
                    y = height - 48
                    pdf.setFont("Helvetica", 9)

    write_section(f"Informe de QA: {project.name}", "", True)
    write_section(f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}", "")
    write_section("Resumen de cobertura", "", True)
    write_section(
        f"Cobertura completada: {executed}/{total} ({(executed / total * 100) if total else 0:.1f}%). "
        f"Correctos: {passed}. Fallidos: {failed}. Bloqueados: {blocked}. Pendientes: {pending}.",
        "",
    )
    write_section("Resumen para desarrollo", "", True)
    write_section(
        f"Se han verificado {executed} de {total} casos. "
        f"{failed} caso(s) fallido(s) requieren revisión. "
        f"{pending} caso(s) siguen pendientes y {blocked} están bloqueados.",
        "",
    )
    if issues_without_images:
        write_section(
            "Recordatorio: hay "
            f"{issues_without_images} incidencia(s) sin imagen o evidencia asociada.",
            "",
            True,
        )
    write_section("Detalle de casos", "", True)
    for case in cases:
        write_section(
            f"#{case.id} | {case.module_page} | {case.functionality} | Estado: {case.status_v1}",
            "",
            True,
        )
        write_section(f"Caso: {case.test_case}", "")
        write_section(f"Esperado: {case.expected_result}", "")
        write_section(f"Obtenido: {case.obtained_result}", "")
        if case.observations_v1:
            write_section(f"Observaciones: {case.observations_v1}", "")
        for image_path in evidence_paths.get(case.id, []):
            if not image_path.exists():
                continue
            image = ImageReader(str(image_path))
            image_width, image_height = image.getSize()
            scale = min(420 / image_width, 240 / image_height)
            rendered_width, rendered_height = image_width * scale, image_height * scale
            if y - rendered_height < 48:
                pdf.showPage()
                y = height - 48
            pdf.drawImage(
                image, 42, y - rendered_height,
                width=rendered_width, height=rendered_height,
                preserveAspectRatio=True, mask="auto",
            )
            y -= rendered_height + 18
    pdf.save()
    return FileResponse(path, filename=filename, media_type="application/pdf")


@app.get("/api/projects/{project_id}/report/word")
def export_project_report_word(project_id: int):
    from docx import Document
    from docx.shared import Inches

    with SessionLocal() as db:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Proyecto no encontrado.")
        cases = db.query(TestCase).filter(TestCase.project_id == project_id).order_by(TestCase.id).all()
        evidence_rows = db.query(
            Evidence.test_case_id,
            Evidence.relative_path,
        ).join(
                TestCase, Evidence.test_case_id == TestCase.id
            ).filter(TestCase.project_id == project_id).all()
    evidence_paths: dict[int, list[Path]] = {}
    for test_case_id, relative_path in evidence_rows:
        evidence_paths.setdefault(test_case_id, []).append(BASE_DIR / relative_path)
    evidence_cases = set(evidence_paths)

    total = len(cases)
    executed = sum(case.status_v1 in {"Correcto", "Fallido", "No aplica"} for case in cases)
    passed = sum(case.status_v1 == "Correcto" for case in cases)
    failed = sum(case.status_v1 == "Fallido" for case in cases)
    pending = sum(case.status_v1 == "Pendiente" for case in cases)
    blocked = sum(case.status_v1 == "Bloqueado" for case in cases)
    missing_images = sum(
        case.status_v1 == "Fallido"
        and case.id not in evidence_cases
        and not case.img_v1
        for case in cases
    )

    document = Document()
    document.add_heading(f"Informe de QA: {project.name}", 0)
    document.add_paragraph(f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    document.add_heading("Resumen de cobertura", level=1)
    document.add_paragraph(
        f"Cobertura completada: {executed}/{total} ({(executed / total * 100) if total else 0:.1f}%). "
        f"Correctos: {passed}. Fallidos: {failed}. Bloqueados: {blocked}. Pendientes: {pending}."
    )
    document.add_heading("Resumen para desarrollo", level=1)
    document.add_paragraph(
        f"Se han verificado {executed} de {total} casos. "
        f"{failed} caso(s) fallido(s) requieren revisión. "
        f"{pending} caso(s) siguen pendientes y {blocked} están bloqueados."
    )
    if missing_images:
        document.add_paragraph(
            f"Recordatorio: hay {missing_images} incidencia(s) sin imagen o evidencia asociada."
        )
    document.add_heading("Detalle de casos", level=1)
    for case in cases:
        document.add_heading(f"#{case.id} - {case.functionality or case.module_page}", level=2)
        document.add_paragraph(f"Estado: {case.status_v1}")
        document.add_paragraph(f"Caso: {case.test_case}")
        document.add_paragraph(f"Esperado: {case.expected_result}")
        document.add_paragraph(f"Obtenido: {case.obtained_result}")
        if case.observations_v1:
            document.add_paragraph(f"Observaciones: {case.observations_v1}")
        for image_path in evidence_paths.get(case.id, []):
            if image_path.exists():
                document.add_picture(str(image_path), width=Inches(5.8))

    filename = f"informe-proyecto-{project_id}.docx"
    path = EXPORTS_DIR / filename
    document.save(path)
    return FileResponse(
        path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.get("/api/campaigns/{campaign_id}/export/pdf")
def export_campaign_pdf(campaign_id: int):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)
        if campaign is None:
            raise HTTPException(status_code=404, detail="Campaña no encontrada.")
        test_cases = db.query(TestCase).filter(TestCase.campaign_id == campaign_id).all()
        missing_evidence = db.query(TestCase).filter(
            TestCase.campaign_id == campaign_id,
            (TestCase.status_v1 == "Fallido") | (TestCase.incident_type != ""),
        ).count()
        evidenced_incidents = db.query(Evidence).join(
            TestCase, Evidence.test_case_id == TestCase.id
        ).filter(
            TestCase.campaign_id == campaign_id,
        ).count()
        missing_evidence = max(0, missing_evidence - evidenced_incidents)

    filename = f"campana-{campaign_id}-informe.pdf"
    path = EXPORTS_DIR / filename
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle(f"Informe - {campaign.name}")
    pdf.drawString(40, 800, f"CeroFallos - Informe de campaña: {campaign.name}")
    pdf.drawString(40, 780, f"Tipo: {campaign.campaign_type} | Versión: {campaign.version or 'Sin versión'}")
    if missing_evidence:
        pdf.setFillColorRGB(0.8, 0.2, 0.2)
        pdf.drawString(40, 760, f"Aviso: {missing_evidence} incidencia(s) sin evidencias asociadas.")
        pdf.setFillColorRGB(0, 0, 0)
    y = 750
    for test_case in test_cases:
        text = f"#{test_case.id} | {test_case.functionality or 'Sin funcionalidad'} | {test_case.status_v1}"
        pdf.drawString(40, y, text[:110])
        y -= 18
        if y < 50:
            pdf.showPage()
            y = 800
    pdf.save()
    return FileResponse(path, filename=filename, media_type="application/pdf")


@app.get("/api/campaigns/{campaign_id}/export/word")
def export_campaign_word(campaign_id: int):
    from docx import Document

    with SessionLocal() as db:
        campaign = db.get(Campaign, campaign_id)
        if campaign is None:
            raise HTTPException(status_code=404, detail="Campaña no encontrada.")
        test_cases = db.query(TestCase).filter(TestCase.campaign_id == campaign_id).all()
        incidents_without_evidence = sum(
            1 for test_case in test_cases
            if (test_case.status_v1 == "Fallido" or bool(test_case.incident_type))
            and not db.query(Evidence).filter(Evidence.test_case_id == test_case.id).first()
        )

    document = Document()
    document.add_heading(f"Informe de campaña: {campaign.name}", level=1)
    document.add_paragraph(f"Tipo: {campaign.campaign_type}")
    document.add_paragraph(f"Versión: {campaign.version or 'Sin versión'}")
    if campaign.description:
        document.add_paragraph(campaign.description)
    if incidents_without_evidence:
        warning = document.add_paragraph()
        warning.add_run(
            f"Aviso: {incidents_without_evidence} incidencia(s) sin evidencias asociadas."
        ).bold = True

    for test_case in test_cases:
        document.add_heading(f"Caso #{test_case.id} - {test_case.functionality or 'Sin funcionalidad'}", level=2)
        document.add_paragraph(f"Estado: {test_case.status_v1}")
        document.add_paragraph(f"Resultado obtenido: {test_case.obtained_result or 'Sin resultado'}")
        document.add_paragraph(f"Observaciones: {test_case.observations_v1 or 'Sin observaciones'}")

    filename = f"campana-{campaign_id}-informe.docx"
    path = EXPORTS_DIR / filename
    document.save(path)
    return FileResponse(path, filename=filename, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
