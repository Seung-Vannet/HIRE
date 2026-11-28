"""Job management endpoints."""

import csv
import io
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session
from sqlalchemy import func
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from backend.app.db.session import get_db
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.models.decision import Decision
from backend.app.models.score import Score
from backend.app.models.user import User
from backend.app.schemas.job import (
    JobCreate,
    JobUpdate,
    JobOut,
    JobParseDescriptionRequest,
    JobParseDescriptionResponse,
)
from backend.app.services.audit.audit_service import log_audit_event
from backend.app.api.deps import get_current_admin
from backend.app.llm import get_llm_provider

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post(
    "",
    response_model=JobOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new job posting",
)
def create_job(
    job_in: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Creates a new job with requirements, weights, and blind mode configuration."""
    job = Job(
        owner_id=current_user.id,
        title=job_in.title,
        description=job_in.description,
        must_have_skills=[s.model_dump() for s in job_in.must_have_skills],
        nice_to_have_skills=[s.model_dump() for s in job_in.nice_to_have_skills],
        required_years=job_in.required_years,
        education_level=job_in.education_level,
        required_languages=[l.model_dump() for l in job_in.required_languages],
        weights=job_in.weights.model_dump(),
        blind_mode=job_in.blind_mode,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="CREATE_JOB",
        entity_type="job",
        entity_id=job.id,
        new_value={"title": job.title, "weights": job.weights},
    )

    out = JobOut.model_validate(job)
    out.candidate_count = 0
    return out


@router.get(
    "",
    response_model=List[JobOut],
    summary="List all job postings",
)
def list_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Returns all jobs with their respective candidate counts."""
    jobs = db.query(Job).order_by(Job.created_at.desc()).all()
    results = []

    for job in jobs:
        count = db.query(func.count(Candidate.id)).filter(Candidate.job_id == job.id).scalar() or 0
        job_out = JobOut.model_validate(job)
        job_out.candidate_count = count
        results.append(job_out)

    return results


@router.get(
    "/{job_id}",
    response_model=JobOut,
    summary="Get job by ID",
)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Retrieves full configuration of a specific job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    count = db.query(func.count(Candidate.id)).filter(Candidate.job_id == job.id).scalar() or 0
    out = JobOut.model_validate(job)
    out.candidate_count = count
    return out


@router.patch(
    "/{job_id}",
    response_model=JobOut,
    summary="Update job requirements or weights",
)
def update_job(
    job_id: int,
    job_in: JobUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Updates job requirements, weights, or configuration. Audit logged."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    old_val = {
        "title": job.title,
        "weights": job.weights,
        "blind_mode": job.blind_mode,
        "required_years": job.required_years,
    }

    if job_in.title is not None:
        job.title = job_in.title
    if job_in.description is not None:
        job.description = job_in.description
    if job_in.must_have_skills is not None:
        job.must_have_skills = [s.model_dump() for s in job_in.must_have_skills]
    if job_in.nice_to_have_skills is not None:
        job.nice_to_have_skills = [s.model_dump() for s in job_in.nice_to_have_skills]
    if job_in.required_years is not None:
        job.required_years = job_in.required_years
    if job_in.education_level is not None:
        job.education_level = job_in.education_level
    if job_in.required_languages is not None:
        job.required_languages = [l.model_dump() for l in job_in.required_languages]
    if job_in.weights is not None:
        job.weights = job_in.weights.model_dump()
    if job_in.blind_mode is not None:
        job.blind_mode = job_in.blind_mode

    db.commit()
    db.refresh(job)

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="UPDATE_JOB",
        entity_type="job",
        entity_id=job.id,
        old_value=old_val,
        new_value={
            "title": job.title,
            "weights": job.weights,
            "blind_mode": job.blind_mode,
            "required_years": job.required_years,
        },
    )

    count = db.query(func.count(Candidate.id)).filter(Candidate.job_id == job.id).scalar() or 0
    out = JobOut.model_validate(job)
    out.candidate_count = count
    return out


@router.delete(
    "/{job_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete job and its candidates",
)
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Deletes job and cascades to all candidates and scores."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="DELETE_JOB",
        entity_type="job",
        entity_id=job.id,
        old_value={"title": job.title},
    )

    db.delete(job)
    db.commit()
    return None


@router.post(
    "/parse-description",
    response_model=JobParseDescriptionResponse,
    summary="LLM proposes requirements from a pasted description",
)
def parse_job_description(
    req: JobParseDescriptionRequest,
    current_user: User = Depends(get_current_admin),
):
    """Uses LLM Provider to propose requirements from a raw job description."""
    if not req.description or len(req.description.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job description is too short to extract requirements.",
        )

    provider = get_llm_provider()
    proposed = provider.propose_job_requirements(req.description)
    return JobParseDescriptionResponse.model_validate(proposed)


@router.get(
    "/{job_id}/export",
    summary="Export candidate screening results and shortlist to CSV or XLSX",
)
def export_job_candidates(
    job_id: int,
    format: str = Query("csv", pattern="^(csv|xlsx)$"),
    method: str = Query("C", pattern="^(A|B|C|D)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_admin),
):
    """Exports ranked candidate list, scores, and decisions for the job as a CSV or Excel file."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Job {job_id} not found",
        )

    candidates = (
        db.query(Candidate)
        .filter(Candidate.job_id == job_id)
        .order_by(Candidate.id.asc())
        .all()
    )

    headers = [
        "Candidate_ID",
        "Display_Label",
        "Source_Filename",
        "Status",
        "Parse_Confidence",
        "Method",
        "Total_Score",
        "Skills_Score",
        "Experience_Score",
        "Education_Score",
        "Language_Score",
        "Knockout_Passed",
        "Decision_Status",
        "Decision_Note",
    ]

    rows_data = []

    for c in candidates:
        latest_dec = (
            db.query(Decision)
            .filter(Decision.candidate_id == c.id)
            .order_by(Decision.id.desc())
            .first()
        )
        dec_status = latest_dec.status if latest_dec else "new"
        dec_note = latest_dec.note if latest_dec else ""

        # Blind mode label and filename masking
        is_blind = job.blind_mode
        if is_blind and dec_status not in ["shortlisted", "interview"]:
            label = f"Candidate #{c.id}"
            filename_display = f"Candidate_{c.id}_CV{Path(c.source_filename).suffix}"
        else:
            name = (c.identity or {}).get("name") if isinstance(c.identity, dict) else None
            label = name.strip() if name and name.strip() else f"Candidate #{c.id}"
            filename_display = c.source_filename

        score_rec = (
            db.query(Score)
            .filter(Score.candidate_id == c.id, Score.method == method.upper())
            .order_by(Score.id.desc())
            .first()
        )

        total_score = f"{score_rec.total:.2f}" if score_rec else "N/A"
        subs = score_rec.subscores if score_rec and score_rec.subscores else {}
        ko = score_rec.knockout if score_rec and score_rec.knockout else {}
        ko_passed = "YES" if ko.get("passed", True) else f"NO: {', '.join(ko.get('failed_requirements', []))}"

        rows_data.append([
            c.id,
            label,
            filename_display,
            c.status,
            f"{c.parse_confidence:.2f}",
            method.upper(),
            total_score,
            f"{subs.get('skills', 0):.2f}" if score_rec else "",
            f"{subs.get('experience', 0):.2f}" if score_rec else "",
            f"{subs.get('education', 0):.2f}" if score_rec else "",
            f"{subs.get('language', 0):.2f}" if score_rec else "",
            ko_passed if score_rec else "",
            dec_status,
            dec_note,
        ])

    log_audit_event(
        db=db,
        user_id=current_user.id,
        action="EXPORT_JOB_SHORTLIST",
        entity_type="job",
        entity_id=job.id,
        new_value={"format": format, "candidates_count": len(candidates), "method": method},
    )

    if format.lower() == "xlsx":
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = f"Shortlist Method {method.upper()}"

        ws.append(headers)

        header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")

        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for row in rows_data:
            ws.append(row)

        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            col_letter = get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 14)

        excel_io = io.BytesIO()
        wb.save(excel_io)
        excel_io.seek(0)

        return Response(
            content=excel_io.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="job_{job_id}_export_{method}.xlsx"'
            },
        )

    # Default CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(headers)
    for row in rows_data:
        writer.writerow(row)

    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="job_{job_id}_export_{method}.csv"'
        },
    )
