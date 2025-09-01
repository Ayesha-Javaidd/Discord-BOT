# from datetime import datetime
# import logging
# import os
# import pytz
# import asyncio
# from fastapi import FastAPI, Depends, HTTPException, logger, status
# from fastapi.security.api_key import APIKeyHeader
# from dotenv import load_dotenv
# from backend.routers import checkins, questions, users, responses
# from fastapi.middleware.cors import CORSMiddleware
# from apscheduler.schedulers.asyncio import AsyncIOScheduler
# from bot import bot, fetch_configs_from_db, daily_task_for_config, CONFIGS, post_results

# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)


# load_dotenv()

# DISCORD_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
# API_KEY = os.getenv("API_KEY")
# API_KEY_NAME = 'X-API-KEY'
# api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

# origins = [
#     "http://localhost:8080",
#     "http://127.0.0.1:8080",
# ]

# # Initialize FastAPI app
# app = FastAPI(title="Discord Checkin API")

# # Add CORS middleware (once)
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=origins,
#     # allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # API key dependency
# def get_api_key(api_key_header: str = Depends(api_key_header)):
#     if api_key_header == API_KEY:
#         return api_key_header
#     raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API Key")

# # Include routers with API key protection
# app.include_router(checkins.router, prefix="/checkins", tags=["Checkins"], dependencies=[Depends(get_api_key)])
# app.include_router(questions.router, prefix="/questions", tags=["Questions"], dependencies=[Depends(get_api_key)])
# app.include_router(users.router, prefix="/users", tags=["Users"], dependencies=[Depends(get_api_key)])
# app.include_router(responses.router, prefix="/responses", tags=["Responses"], dependencies=[Depends(get_api_key)])

# @app.get("/")
# def root():
#     return {"status": "ok"}


# tz = pytz.timezone("Asia/Karachi")

# scheduler = AsyncIOScheduler(timezone="Asia/Karachi")

# def schedule_hourly_checker():
#     logger.info("Setting up hourly checker job...")
#     scheduler.remove_all_jobs()
#     scheduler.add_job(
#         check_configs_and_run,
#         "cron",
#         # minute=0,  # run once at the start of every hour
#         minute="*",
#         id="hourly_checker",
#         replace_existing=True
#     )
#     logger.info("Hourly checker scheduled (runs every minute of every hour).")
#     if not scheduler.running:
#         scheduler.start()
#         logger.info("Scheduler started.")





# async def check_configs_and_run():
#     global CONFIGS
#     logger.info("Hourly check triggered...")
#     CONFIGS = fetch_configs_from_db()
#     logger.info(f"Loaded {len(CONFIGS)} configs from DB.")

#     now = datetime.now(tz)  
#     current_hour = now.hour  
#     current_minute = now.minute
#     logger.info(f"Current time = {current_hour}:{current_minute:02d}")

#     for cfg in CONFIGS:
#         logger.info(
#             f"Checking config '{cfg['name']}' "
#             f"(checkin={cfg['schedule_time_hour']}:{cfg['schedule_time_min']:02d}, "
#             f"post={cfg['post_time_hour']}:{cfg['post_time_min']:02d})"
#         )

#         # Start daily question session
#         if (cfg["schedule_time_hour"] == current_hour and
#             cfg["schedule_time_min"] == current_minute):
#             logger.info(f"Config '{cfg['name']}' is due for checkin! Launching async task...")
#             asyncio.create_task(daily_task_for_config(cfg))
#         else: logger.info(f"Skipping '{cfg['name']}', not scheduled for now.")

#         # Post summary results
#         if (cfg["post_time_hour"] == current_hour and
#             cfg["post_time_min"] == current_minute):
#             logger.info(f"Config '{cfg['name']}' is due for results posting! Posting summary...")
#             asyncio.create_task(post_results(clear=True))



# @app.on_event("startup")
# async def startup_event():
#     if not DISCORD_TOKEN:
#         raise RuntimeError("DISCORD_BOT_TOKEN not set!")

#     logger.info("FastAPI startup: fetching initial configs...")
#     CONFIGS = fetch_configs_from_db()
#     logger.info(f"Loaded {len(CONFIGS)} configs at startup.")
    
#     schedule_hourly_checker()
#     logger.info("Starting Discord bot...")
#     asyncio.create_task(bot.start(DISCORD_TOKEN))




# #HOURLYYY


from datetime import datetime, timedelta
import logging
import os
import discord
import pytz
import asyncio
from fastapi import FastAPI, Depends, HTTPException, logger, status
from fastapi.security.api_key import APIKeyHeader
from dotenv import load_dotenv
from backend.routers import checkins, discord_router, questions, users, responses
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from bot import bot, fetch_configs_from_db, daily_task_for_config, CONFIGS, post_results
from apscheduler.triggers.date import DateTrigger


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_BOT_TOKEN")
API_KEY = os.getenv("API_KEY")
API_KEY_NAME = 'X-API-KEY'
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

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
app.include_router(discord_router.router, prefix="/discord", tags=["Discord"], dependencies=[Depends(get_api_key)])

@app.get("/")
def root():
    return {"status": "ok"}


tz = pytz.timezone("Asia/Karachi")
scheduler = AsyncIOScheduler(timezone="Asia/Karachi")

async def run_config(cfg):
    logger.info(f"Running daily scheduled task: {cfg['name']}")
    await daily_task_for_config(cfg)



async def run_post(cfg):
    logger.info(f"Running post-results task: {cfg['name']}")
    await post_results(cfg, clear=True)



def main_scheduler():
    global CONFIGS
    logger.info("Main hourly scheduler triggered...")

    CONFIGS = fetch_configs_from_db()
    logger.info(f"Loaded {len(CONFIGS)} configs from DB.")

    now = datetime.now(tz)
    start = now.replace(minute=0, second=0, microsecond=0)
    end = start + timedelta(hours=1)

    for cfg in CONFIGS:
        # === Schedule START time (asking questions) ===
        if cfg["schedule_time_hour"] is not None:
            scheduled_time = start.replace(
                hour=cfg["schedule_time_hour"], 
                minute=cfg["schedule_time_min"]
            )
            if start <= scheduled_time < end:
                scheduler.add_job(
                run_config,  # pass coroutine directly
                trigger=DateTrigger(run_date=scheduled_time, timezone=tz),
                args=[cfg],  # pass cfg as argument
                id=f"startjob_{cfg['name']}_{scheduled_time}",
                replace_existing=True
                )
                logger.info(f"Scheduled START for '{cfg['name']}' at {scheduled_time}")
            else:
                logger.debug(f"Skipping {cfg['name']} (not in this hour window)")




        
     
        if cfg["post_time_hour"] is not None:
            post_time = start.replace(
                hour=cfg["post_time_hour"], 
                minute=cfg["post_time_min"]
            )
            if start <= post_time < end:
                scheduler.add_job(
                run_post,
                trigger=DateTrigger(run_date=post_time, timezone=tz),
                args=[cfg],
                id=f"postjob_{cfg['name']}_{post_time}",
                replace_existing=True
                )
                logger.info(f"Scheduled POST for '{cfg['name']}' at {post_time}")




def schedule_hourly_checker():
    logger.info("Setting up main hourly checker job...")
    scheduler.remove_all_jobs()
    scheduler.add_job(
        main_scheduler,
        "cron",
        minute=0, 
        id="main_hourly_checker",
        replace_existing=True
    )
    logger.info("Main hourly checker scheduled (runs at HH:00 every hour).")
    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started.")


@app.on_event("startup")
async def startup_event():
    if not DISCORD_TOKEN:
        raise RuntimeError("DISCORD_BOT_TOKEN not set!")

    logger.info("FastAPI startup: fetching initial configs...")

    
    schedule_hourly_checker()
    logger.info("Starting Discord bot...")
    asyncio.create_task(bot.start(DISCORD_TOKEN))