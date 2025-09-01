from http import client
from fastapi import APIRouter, HTTPException
from typing import List
from bot import bot  # import the *already running* bot
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/guilds")
async def get_guilds():
    guilds = []
    for guild in bot.guilds:  # bot ke joined servers
        guilds.append({
            "id": str(guild.id),
            "name": guild.name
        })
    return guilds


@router.get("/guilds/{guild_id}/channels")
async def list_channels(guild_id: str):
    guild = bot.get_guild(int(guild_id))
    print("Bot guilds in router:", [g.id for g in bot.guilds])  # should show your IDs
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    return [{"id": str(c.id), "name": c.name} for c in guild.text_channels]






@router.get("/guilds/{guild_id}/members")
async def list_members(guild_id: str) -> List[dict]:
    guild = bot.get_guild(int(guild_id))
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")

    members = [m async for m in guild.fetch_members(limit=100)]
    return [{"id": str(m.id), "name": m.display_name} for m in members]

