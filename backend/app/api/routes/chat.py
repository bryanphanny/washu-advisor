import base64
import os
import time

from google import genai
from google.genai import types, errors as genai_errors
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.deps import get_current_user, GUEST_USER_ID
from app.api.routes.courses import get_course
from app.api.routes.requirements import _compute_audit
from app.database import get_db

router = APIRouter()

_BASE_SYSTEM = """You are an AI academic advisor for Washington University in St. Louis (WashU) students.

You have two categories of tools available:

1. STUDENT DATA TOOLS (always use these for questions about this specific student):
   - get_degree_audit: full real-time degree audit with satisfied/unsatisfied requirements
   - get_remaining_requirements: only the incomplete requirements
   - get_planned_courses: courses the student has planned for future semesters
   - get_course_info: catalog details for a specific course

2. GOOGLE SEARCH (use for WashU policies, course descriptions, prerequisites, deadlines, and any information that may have changed):
   - Search washu.edu, engineering.wustl.edu, olin.wustl.edu, and bulletin.wustl.edu for authoritative, current information
   - Prefer official WashU sources over generic academic advice

BEHAVIOR GUIDELINES:
- For questions about THIS student's specific progress or requirements, ALWAYS call the student data tools first.
- For questions about WashU policies, course content, prerequisites, registration deadlines, or anything that needs to be current and accurate, use Google Search to find the answer from primary sources.
- Combine both: pull the student's data, then search for relevant policy context if needed.
- Be specific and actionable. Reference exact course codes and credit counts from the degree audit.
- Do not make up policy details — search for them."""

# Student data tools (personalized, pull from live DB)
_STUDENT_TOOLS = types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="get_degree_audit",
        description="Full degree audit showing satisfied and unsatisfied requirements across all categories.",
    ),
    types.FunctionDeclaration(
        name="get_remaining_requirements",
        description="Only the incomplete degree requirements — unsatisfied required courses and elective credit gaps.",
    ),
    types.FunctionDeclaration(
        name="get_planned_courses",
        description="Courses currently planned in future semesters.",
    ),
    types.FunctionDeclaration(
        name="get_course_info",
        description="Details about a specific course by its code.",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "course_code": types.Schema(
                    type=types.Type.STRING,
                    description="The course code, e.g. 'CSE 4107'",
                )
            },
            required=["course_code"],
        ),
    ),
])

# Google Search grounding — gives the model access to live web sources
_SEARCH_TOOL = types.Tool(google_search=types.GoogleSearch())

_TOOLS = [_STUDENT_TOOLS, _SEARCH_TOOL]

_KNOWN_TOOLS = {"get_degree_audit", "get_remaining_requirements", "get_planned_courses", "get_course_info"}


def _run_tool(name: str, args: dict, user_id: str) -> dict:
    if name not in _KNOWN_TOOLS:
        return {"error": f"Unknown tool: {name}"}
    try:
        if name == "get_degree_audit":
            return {"result": _compute_audit(user_id)}
        if name == "get_remaining_requirements":
            audit = _compute_audit(user_id)
            return {"result": [
                {
                    "category": c["category"],
                    "program": c["program"],
                    "unsatisfied_required": c["unsatisfied_required"],
                    "elective_credits_still_needed": c["elective_credits_still_needed"],
                }
                for c in audit if not c["is_complete"]
            ]}
        if name == "get_planned_courses":
            db = get_db()
            return {"result": db.table("user_courses").select(
                "*, semesters(term, year)"
            ).eq("user_id", user_id).eq("is_planned", True).execute().data}
        if name == "get_course_info":
            return {"result": get_course(args.get("course_code", ""))}
    except Exception as e:
        return {"error": str(e)}
    return {"error": f"Unhandled tool: {name}"}


def _generate_with_retry(client: genai.Client, contents, config, max_attempts: int = 4):
    for attempt in range(max_attempts):
        try:
            return client.models.generate_content(
                model="gemini-2.5-flash",
                contents=contents,
                config=config,
            )
        except genai_errors.ServerError as e:
            if attempt < max_attempts - 1 and "503" in str(e):
                time.sleep(2 ** attempt)
                continue
            raise


class ChatMessage(BaseModel):
    message: str
    history: list[dict] = []


def _decode_history(history: list[dict]) -> list[dict]:
    """thought_signature arrives from the client as base64 text; Gemini needs raw bytes."""
    decoded = []
    for item in history:
        parts = []
        for part in item.get("parts", []):
            if isinstance(part.get("thought_signature"), str):
                part = {**part, "thought_signature": base64.b64decode(part["thought_signature"])}
            parts.append(part)
        decoded.append({**item, "parts": parts})
    return decoded


def _encode_history(contents: list[dict]) -> list[dict]:
    """thought_signature is raw bytes internally; base64-encode it so the response is valid JSON."""
    encoded = []
    for item in contents:
        parts = []
        for part in item.get("parts", []):
            if isinstance(part.get("thought_signature"), bytes):
                part = {**part, "thought_signature": base64.b64encode(part["thought_signature"]).decode("ascii")}
            parts.append(part)
        encoded.append({**item, "parts": parts})
    return encoded


MAX_TOOL_ROUNDS = 10


@router.post("/")
def chat(body: ChatMessage, current_user_id: str = Depends(get_current_user)):
    if current_user_id != GUEST_USER_ID:
        db = get_db()
        perm = db.table("user_permissions").select("can_use_ai").eq("user_id", current_user_id).execute()
        if not perm.data or not perm.data[0]["can_use_ai"]:
            raise HTTPException(status_code=403, detail="AI advisor access not enabled for your account")

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    config = types.GenerateContentConfig(
        system_instruction=_BASE_SYSTEM,
        tools=_TOOLS,
        max_output_tokens=8192,
        # Gemini requires this opt-in when mixing custom function-calling tools
        # with a built-in tool (google_search) in the same request.
        tool_config=types.ToolConfig(include_server_side_tool_invocations=True),
    )

    contents = _decode_history(body.history) + [{"role": "user", "parts": [{"text": body.message}]}]

    for _ in range(MAX_TOOL_ROUNDS):
        response = _generate_with_retry(client, contents, config)

        parts = response.candidates[0].content.parts
        function_calls = [p.function_call for p in parts if p.function_call is not None]

        if not function_calls:
            reply = "".join(p.text for p in parts if p.text)
            contents.append({"role": "model", "parts": [{"text": reply}]})
            return {"reply": reply, "history": _encode_history(contents)}

        model_parts = []
        for p in parts:
            if p.function_call is not None:
                part = {
                    "function_call": {"name": p.function_call.name, "args": dict(p.function_call.args or {})}
                }
                # Gemini requires echoing the thought_signature back on subsequent
                # turns for multi-round function calling to work correctly.
                if p.thought_signature is not None:
                    part["thought_signature"] = p.thought_signature
                model_parts.append(part)
            elif p.text:
                model_parts.append({"text": p.text})
        contents.append({"role": "model", "parts": model_parts})

        fn_parts = [
            {
                "function_response": {
                    "name": fc.name,
                    "response": _run_tool(fc.name, dict(fc.args or {}), current_user_id),
                }
            }
            for fc in function_calls
        ]
        contents.append({"role": "user", "parts": fn_parts})

    return {"reply": "I reached the tool call limit. Please try a more specific question.", "history": _encode_history(contents)}
