import os
import asyncio
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security.api_key import APIKeyHeader
from dotenv import load_dotenv
from backend.routers import checkins, questions, users, responses
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from bot import bot, fetch_configs_from_db, daily_task_for_config, CONFIGS

# Load environment variables
load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
API_KEY = os.getenv("API_KEY")
API_KEY_NAME = 'X-API-KEY'
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

# Allowed origins for CORS
origins = [
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]

# Initialize FastAPI app
app = FastAPI(title="Discord Checkin API")

# Add CORS middleware (once)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    # allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API key dependency
def get_api_key(api_key_header: str = Depends(api_key_header)):
    if api_key_header == API_KEY:
        return api_key_header
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API Key")

# Include routers with API key protection
app.include_router(checkins.router, prefix="/checkins", tags=["Checkins"], dependencies=[Depends(get_api_key)])
app.include_router(questions.router, prefix="/questions", tags=["Questions"], dependencies=[Depends(get_api_key)])
app.include_router(users.router, prefix="/users", tags=["Users"], dependencies=[Depends(get_api_key)])
app.include_router(responses.router, prefix="/responses", tags=["Responses"], dependencies=[Depends(get_api_key)])

@app.get("/")
def root():
    return {"status": "ok"}

# Scheduler setup
scheduler = AsyncIOScheduler(timezone="Asia/Karachi")

def schedule_all_checkins():
    scheduler.remove_all_jobs()
    for cfg in CONFIGS:
        scheduler.add_job(
            daily_task_for_config,
            "cron",
            hour=cfg["schedule_time_hour"],
            minute=cfg["schedule_time_min"],
            args=[cfg],
            id=f"daily_task_{cfg['name']}",
            replace_existing=True
        )
    if not scheduler.running:
        scheduler.start()

# Startup event
@app.on_event("startup")
async def startup_event():
    global CONFIGS
    CONFIGS = fetch_configs_from_db()
    schedule_all_checkins()

    if not DISCORD_TOKEN:
        raise RuntimeError("DISCORD_BOT_TOKEN not set!")
    asyncio.create_task(bot.start(DISCORD_TOKEN))
