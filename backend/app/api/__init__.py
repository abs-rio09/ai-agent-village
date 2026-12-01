"""HTTP API routers, all mounted under /api.

The router-level `enforce_auth` dependency makes /api default-deny: any route added
here needs a valid session unless its path is on `security.PUBLIC_PATHS`.
"""

from fastapi import APIRouter, Depends

from app.api import activity, agents, ai, approvals, audit, auth, chat, documents, events, feedback, health, memory, org, preferences, schedules, setup, stats, tasks, templates, tools, village, village_map
from app.security import enforce_auth

api_router = APIRouter(prefix="/api", dependencies=[Depends(enforce_auth)])
api_router.include_router(health.router)
api_router.include_router(setup.router)
api_router.include_router(auth.router)
api_router.include_router(village.router)
api_router.include_router(templates.router)
api_router.include_router(org.router)
api_router.include_router(stats.router)
api_router.include_router(activity.router)
api_router.include_router(village_map.router)
api_router.include_router(events.router)
api_router.include_router(agents.router)
api_router.include_router(tasks.router)
api_router.include_router(tools.router)
api_router.include_router(audit.router)
api_router.include_router(approvals.router)
api_router.include_router(memory.router)
api_router.include_router(schedules.router)
api_router.include_router(documents.router)
api_router.include_router(chat.router)
api_router.include_router(preferences.router)
api_router.include_router(feedback.router)
api_router.include_router(ai.router)
