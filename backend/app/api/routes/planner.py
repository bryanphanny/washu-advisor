from io import BytesIO
from datetime import date as _date
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel
from openpyxl import load_workbook
from app.database import get_db
from app.api.deps import get_current_user

router = APIRouter()


def _current_academic_semester() -> tuple[str, int]:
    today = _date.today()
    # Fall semester begins in August; June–July are between Spring and Fall
    if today.month >= 8:
        return "Fall", today.year
    return "Spring", today.year


def _generate_semester_list(start_term: str, start_year: int, count: int = 8) -> list[dict]:
    """Generate `count` Fall/Spring semesters, marking past/current ones completed."""
    ORDER = {"Spring": 0, "Summer": 0.5, "Fall": 1}
    cur_term, cur_year = _current_academic_semester()

    sems, term, year = [], start_term, start_year
    for _ in range(count):
        is_past = year < cur_year or (year == cur_year and ORDER.get(term, 0) <= ORDER[cur_term])
        sems.append({"term": term, "year": year, "is_completed": is_past})
        # Summer → Fall same year; Spring → Fall same year; Fall → Spring next year
        term, year = ("Fall", year) if term in ("Spring", "Summer") else ("Spring", year + 1)
    return sems


class PlannedCourse(BaseModel):
    semester_id: int
    course_code: str
    course_name: str
    credits: float


class GradeUpdate(BaseModel):
    grade: str | None = None
    grade_points: float | None = None


class APCreditCourse(BaseModel):
    course_code: str
    course_name: str
    credits: float


class NewSemester(BaseModel):
    term: str   # "Fall", "Spring", or "Summer"
    year: int


class GeneratePlan(BaseModel):
    start_term: str
    start_year: int
    count: int = 8


@router.post("/init")
def init_semesters(current_user_id: str = Depends(get_current_user)):
    """Create default semesters for a new user if they have none yet."""
    try:
        db = get_db()
        existing = db.table("semesters").select("id").eq("user_id", current_user_id).execute().data
        if existing:
            return {"status": "already_initialized", "count": len(existing)}
        cur_term, cur_year = _current_academic_semester()
        start_year = cur_year - 2
        sems = _generate_semester_list("Fall", start_year, count=8)
        rows = [{**s, "user_id": current_user_id} for s in sems]
        db.table("semesters").insert(rows).execute()
        return {"status": "initialized", "count": len(rows)}
    except Exception:
        return {"status": "unavailable", "count": 0}


@router.post("/reset")
def reset_planner(current_user_id: str = Depends(get_current_user)):
    """Wipe all courses and semesters for this user, then recreate the default plan."""
    db = get_db()
    db.table("user_courses").delete().eq("user_id", current_user_id).execute()
    db.table("semesters").delete().eq("user_id", current_user_id).execute()

    cur_term, cur_year = _current_academic_semester()
    start_year = cur_year - 2
    sems = _generate_semester_list("Fall", start_year, count=8)
    rows = [{**s, "user_id": current_user_id} for s in sems]
    db.table("semesters").insert(rows).execute()
    return {"status": "reset", "count": len(rows)}


@router.get("/semesters")
def get_semesters(current_user_id: str = Depends(get_current_user)):
    try:
        db = get_db()
        return db.table("semesters").select("*").eq("user_id", current_user_id).order("id").execute().data
    except Exception:
        return []


@router.get("/")
def get_planned_courses(current_user_id: str = Depends(get_current_user)):
    try:
        db = get_db()
        return db.table("user_courses").select(
            "*, semesters(term, year)"
        ).eq("user_id", current_user_id).eq("is_planned", True).execute().data
    except Exception:
        return []


@router.get("/all")
def get_all_user_courses(current_user_id: str = Depends(get_current_user)):
    try:
        db = get_db()
        return db.table("user_courses").select(
            "*, semesters(term, year)"
        ).eq("user_id", current_user_id).order("semester_id").execute().data
    except Exception:
        return []


@router.post("/")
def add_planned_course(course: PlannedCourse, current_user_id: str = Depends(get_current_user)):
    db = get_db()
    target = db.table("semesters").select("id").eq("id", course.semester_id).eq("user_id", current_user_id).execute().data
    if not target:
        raise HTTPException(status_code=404, detail="Semester not found")
    result = db.table("user_courses").insert({
        **course.model_dump(),
        "is_planned": True,
        "user_id": current_user_id,
    }).execute()
    return result.data[0]


@router.post("/ap-credit")
def add_ap_credit(course: APCreditCourse, current_user_id: str = Depends(get_current_user)):
    db = get_db()
    result = db.table("user_courses").insert({
        **course.model_dump(),
        "is_planned": False,
        "is_transfer": True,
        "grade": "CR",
        "user_id": current_user_id,
    }).execute()
    return result.data[0]


@router.delete("/ap-credit/{course_id}")
def remove_ap_credit(course_id: int, current_user_id: str = Depends(get_current_user)):
    db = get_db()
    row = db.table("user_courses").select("*").eq("id", course_id).eq("user_id", current_user_id).eq("is_transfer", True).execute().data
    if not row:
        raise HTTPException(status_code=404, detail="AP credit not found")
    db.table("user_courses").delete().eq("id", course_id).execute()
    return {"deleted": course_id}


@router.post("/semesters/generate")
def generate_plan(body: GeneratePlan, current_user_id: str = Depends(get_current_user)):
    """Wipe all planned (non-completed) semesters and regenerate from a start point."""
    if body.start_term not in ("Fall", "Spring"):
        raise HTTPException(status_code=400, detail="start_term must be Fall or Spring")
    db = get_db()

    # Delete planned semesters (completed ones are locked — they came from transcripts)
    planned = db.table("semesters").select("id").eq("user_id", current_user_id).eq("is_completed", False).execute().data
    for row in planned:
        db.table("user_courses").delete().eq("semester_id", row["id"]).eq("user_id", current_user_id).execute()
        db.table("semesters").delete().eq("id", row["id"]).execute()

    existing_keys = {
        (s["term"], s["year"])
        for s in db.table("semesters").select("term,year").eq("user_id", current_user_id).execute().data
    }

    new_sems = [
        {**s, "user_id": current_user_id}
        for s in _generate_semester_list(body.start_term, body.start_year, body.count)
        if (s["term"], s["year"]) not in existing_keys
    ]
    if new_sems:
        db.table("semesters").insert(new_sems).execute()

    return db.table("semesters").select("*").eq("user_id", current_user_id).order("id").execute().data


@router.post("/semesters")
def add_semester(sem: NewSemester, current_user_id: str = Depends(get_current_user)):
    if sem.term not in ("Fall", "Spring", "Summer"):
        raise HTTPException(status_code=400, detail="term must be Fall, Spring, or Summer")
    db = get_db()
    existing = db.table("semesters").select("id").eq("user_id", current_user_id).eq("term", sem.term).eq("year", sem.year).execute().data
    if existing:
        raise HTTPException(status_code=409, detail="Semester already exists")
    result = db.table("semesters").insert({
        "term": sem.term,
        "year": sem.year,
        "is_completed": False,
        "user_id": current_user_id,
    }).execute()
    return result.data[0]


@router.delete("/semesters/{sem_id}")
def delete_semester(sem_id: int, current_user_id: str = Depends(get_current_user)):
    db = get_db()
    rows = db.table("semesters").select("*").eq("id", sem_id).eq("user_id", current_user_id).execute().data
    if not rows:
        raise HTTPException(status_code=404, detail="Semester not found")
    if rows[0]["is_completed"]:
        raise HTTPException(status_code=400, detail="Cannot delete a completed semester")
    db.table("user_courses").delete().eq("semester_id", sem_id).eq("user_id", current_user_id).execute()
    db.table("semesters").delete().eq("id", sem_id).execute()
    return {"deleted": sem_id}


@router.delete("/{course_id}")
def remove_planned_course(course_id: int, current_user_id: str = Depends(get_current_user)):
    db = get_db()
    row = db.table("user_courses").select("*").eq("id", course_id).eq("user_id", current_user_id).eq("is_planned", True).execute().data
    if not row:
        raise HTTPException(status_code=404, detail="Planned course not found")
    db.table("user_courses").delete().eq("id", course_id).execute()
    return {"deleted": course_id}


@router.patch("/{course_id}/grade")
def set_course_grade(course_id: int, body: GradeUpdate, current_user_id: str = Depends(get_current_user)):
    db = get_db()
    result = db.table("user_courses").update({
        "grade": body.grade,
        "grade_points": body.grade_points,
    }).eq("id", course_id).eq("user_id", current_user_id).execute()
    return result.data[0]


@router.patch("/{course_id}/move")
def move_course(course_id: int, semester_id: int, current_user_id: str = Depends(get_current_user)):
    db = get_db()
    target = db.table("semesters").select("id").eq("id", semester_id).eq("user_id", current_user_id).execute().data
    if not target:
        raise HTTPException(status_code=404, detail="Semester not found")
    result = db.table("user_courses").update(
        {"semester_id": semester_id}
    ).eq("id", course_id).eq("user_id", current_user_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Course not found")
    return result.data[0]


# ---------------------------------------------------------------------------
# Transcript upload
# ---------------------------------------------------------------------------

GRADE_POINTS_MAP = {
    "A+": 4.0, "A": 4.0, "A-": 3.7,
    "B+": 3.3, "B": 3.0, "B-": 2.7,
    "C+": 2.3, "C": 2.0, "C-": 1.7,
    "D+": 1.3, "D": 1.0, "D-": 0.7,
    "F":  0.0,
}


def _detect_student_prefix(ws) -> str:
    """Scan the worksheet to find the student's last name prefix (e.g. 'Phan,')."""
    KNOWN_HEADERS = {"Academic Period", "Transfer Credit from Exams", "Subject", "Course"}
    for row in ws.iter_rows(values_only=True, max_row=300):
        a = row[0] if row else None
        if isinstance(a, str) and "," in a:
            last_name = a.split(",")[0].strip()
            if last_name and last_name not in KNOWN_HEADERS and not last_name[0].isdigit():
                return last_name + ","
    return ""


def _parse_transcript_xlsx(data: bytes) -> dict:
    """
    Parse the WashU 'View My Academic Record' xlsx export.
    Returns {"semesters": [...], "transfer_credits": [...]}.
    Each semester: {"term": str, "year": int, "courses": [...]}.
    Each course: {"code", "name", "credits", "grade", "grade_points"}.
    """
    wb = load_workbook(filename=BytesIO(data), data_only=True)
    ws = wb.active

    student_prefix = _detect_student_prefix(ws)

    semesters: list[dict] = []
    transfer_credits: list[dict] = []
    current_sem: dict | None = None
    in_transfer = False

    for row in ws.iter_rows(values_only=True):
        a, b, c, d, e = (row[i] if i < len(row) else None for i in range(5))

        # ── section markers ──────────────────────────────────────────────
        if a == "Transfer Credit from Exams":
            in_transfer = True
            continue

        if a == "Academic Period" and isinstance(b, str) and not in_transfer:
            parts = b.strip().split(" ")           # ["Spring", "2026"]
            if len(parts) == 2 and parts[1].isdigit():
                current_sem = {"term": parts[0], "year": int(parts[1]), "courses": []}
                semesters.append(current_sem)
            continue

        # ── skip non-course rows ─────────────────────────────────────────
        if not isinstance(a, str) or (student_prefix and not a.startswith(student_prefix)):
            continue

        # ── parse course code + name from col B ──────────────────────────
        if not isinstance(b, str) or " - " not in b:
            continue
        code_part, _, name_part = b.partition(" - ")
        code = code_part.strip()
        name = name_part.strip()

        # ── transfer / AP credits ────────────────────────────────────────
        if in_transfer:
            # col C = credits (int), col D = "Exam Credit"
            credits = float(c) if isinstance(c, (int, float)) else 0.0
            transfer_credits.append({
                "code": code, "name": name,
                "credits": credits, "grade": "CR",
            })
            continue

        # ── regular enrolled course ──────────────────────────────────────
        # col C = grade str, col D = grade_points float|None, col E = credits
        if current_sem is None:
            continue
        grade_raw = str(c).strip() if c is not None else None
        credits = float(e) if isinstance(e, (int, float)) else 0.0

        # Normalise grade
        if grade_raw in ("Withdraw",):
            grade = "W"
            gp = None
        elif grade_raw in ("Pass", "CR#", None):
            grade = grade_raw
            gp = None
        else:
            grade = grade_raw
            gp = float(d) if isinstance(d, (int, float)) else GRADE_POINTS_MAP.get(grade_raw)

        current_sem["courses"].append({
            "code": code, "name": name,
            "credits": credits, "grade": grade, "grade_points": gp,
        })

    wb.close()
    return {"semesters": semesters, "transfer_credits": transfer_credits}


@router.post("/upload-transcript")
def upload_transcript(
    file: UploadFile = File(...),
    current_user_id: str = Depends(get_current_user),
):
    if not file.filename or not file.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only .xlsx files are supported")

    raw = file.file.read()
    try:
        parsed = _parse_transcript_xlsx(raw)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse transcript: {e}")

    db = get_db()

    # 1. Wipe all existing user courses
    db.table("user_courses").delete().eq("user_id", current_user_id).execute()

    # 2. Fetch user's semesters (keyed by term+year)
    existing_sems = db.table("semesters").select("*").eq("user_id", current_user_id).execute().data
    sem_map: dict[tuple, int] = {(s["term"], s["year"]): s["id"] for s in existing_sems}

    # 3. Insert courses semester-by-semester
    courses_to_insert: list[dict] = []
    semesters_to_mark_complete: list[int] = []

    for sem in parsed["semesters"]:
        key = (sem["term"], sem["year"])
        if key not in sem_map:
            # Create the semester if it doesn't exist in the user's list
            new_sem = db.table("semesters").insert({
                "term": sem["term"], "year": sem["year"],
                "is_completed": True, "user_id": current_user_id,
            }).execute().data[0]
            sem_map[key] = new_sem["id"]

        sem_id = sem_map[key]
        semesters_to_mark_complete.append(sem_id)

        for c in sem["courses"]:
            courses_to_insert.append({
                "user_id": current_user_id,
                "semester_id": sem_id,
                "course_code": c["code"],
                "course_name": c["name"],
                "credits": c["credits"],
                "grade": c["grade"],
                "grade_points": c["grade_points"],
                "is_planned": False,
                "is_transfer": False,
            })

    # 4. Sync completion status: transcript semesters → completed, all others → not completed
    transcript_keys = {(s["term"], s["year"]) for s in parsed["semesters"]}
    for sem_id in semesters_to_mark_complete:
        db.table("semesters").update({"is_completed": True}).eq("id", sem_id).execute()
    for sem in existing_sems:
        if (sem["term"], sem["year"]) not in transcript_keys:
            db.table("semesters").update({"is_completed": False}).eq("id", sem["id"]).execute()

    # 5. Insert transfer / AP credits (no semester_id)
    for c in parsed["transfer_credits"]:
        courses_to_insert.append({
            "user_id": current_user_id,
            "semester_id": None,
            "course_code": c["code"],
            "course_name": c["name"],
            "credits": c["credits"],
            "grade": c["grade"],
            "grade_points": None,
            "is_planned": False,
            "is_transfer": True,
        })

    if courses_to_insert:
        db.table("user_courses").insert(courses_to_insert).execute()

    return {
        "imported_courses": len([c for c in courses_to_insert if not c["is_transfer"]]),
        "transfer_credits": len(parsed["transfer_credits"]),
        "semesters_updated": len(semesters_to_mark_complete),
    }
