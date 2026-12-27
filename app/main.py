import os
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, select, text

from app.database import create_tables, get_session
from app.models import Incident, IncidentCreate, Status

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("incidents")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(title="Incident Tracker", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(session: Session = Depends(get_session)):
    try:
        session.exec(text("SELECT 1"))
    except Exception:
        logger.exception("Database check failed")
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ready"}


@app.post("/incidents", status_code=201, response_model=Incident)
def create_incident(data: IncidentCreate, session: Session = Depends(get_session)):
    incident = Incident.model_validate(data)
    session.add(incident)
    session.commit()
    session.refresh(incident)
    logger.info(
        "Created incident id=%s severity=%s", incident.id, incident.severity.value
    )
    return incident


@app.get("/incidents", response_model=list[Incident])
def list_incidents(
    status: Status | None = None, session: Session = Depends(get_session)
):
    query = select(Incident)
    if status:
        query = query.where(Incident.status == status)
    return session.exec(query).all()


@app.post("/incidents/{incident_id}/resolve", response_model=Incident)
def resolve_incident(incident_id: int, session: Session = Depends(get_session)):
    incident = session.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    if incident.status == Status.resolved:
        raise HTTPException(status_code=409, detail="Incident already resolved")
    incident.status = Status.resolved
    session.commit()
    session.refresh(incident)
    logger.info("Resolved incident id=%s", incident.id)
    return incident
