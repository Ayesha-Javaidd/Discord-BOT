import sys
import discord
from discord.ext import commands
import asyncio
import logging
from datetime import datetime
from typing import Dict, List
import os
from dotenv import load_dotenv
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.orm import Session, joinedload
from backend import models, database 

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)




intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)
intents.guilds = True
intents.messages = True



CONFIGS = []
CONFIG = None
user_responses: Dict[int, Dict[str, str]] = {}
active_sessions: Dict[int, bool] = {}



def fetch_configs_from_db():
    db: Session = database.SessionLocal()
    try:
        configs = []
        checkins = db.query(models.Checkin).all()
        all_users = db.query(models.User).all()

        for c in checkins:
            # Questions ordered
            questions = [q.question_text for q in db.query(models.Question)
                         .filter(models.Question.checkin_id == c.id)
                         .order_by(models.Question.order)
                         .all()]

            # Fetch CheckinUsers with nested User
            cu_list = db.query(models.CheckinUser).options(
                joinedload(models.CheckinUser.user)
            ).filter_by(checkin_id=c.id).all()

            if not cu_list:
                # fallback to all users
                cu_list = [models.CheckinUser(user=u) for u in all_users]
                logger.warning(f"No users configured for checkin '{c.name}', using all users.")
            else:
                logger.info(f"Will send to targeted users for checkin '{c.name}'")

            # Extract discord_ids for sending messages
            target_discord_ids = [cu.user.discord_id for cu in cu_list]

            schedule_hour, schedule_min = 0, 0
            if c.schedule_time:
                schedule_hour = c.schedule_time.hour
                schedule_min = c.schedule_time.minute

            post_hour, post_min = None, None
            if c.post_time:
                post_hour = c.post_time.hour
                post_min = c.post_time.minute
        

            configs.append({
                "name": c.name,
                "schedule_time_hour": schedule_hour,
                "schedule_time_min": schedule_min,
                "post_time_hour": post_hour,
                "post_time_min": post_min,
                "target_users": target_discord_ids,
                "questions": questions,
                "results_channel_id": int(c.channel_id),
                "timeout_minutes": 5,
                "guild_id": int(c.guild_id)
            })

        return configs
    finally:
        db.close()



async def start_question_session(user: discord.User):
    if user.id in active_sessions:
        logger.info(f"User {user.id} already has an active session")
        return
    try:
        dm_channel = await user.create_dm()
        active_sessions[user.id] = True
        user_responses[user.id] = {}

        embed = discord.Embed(
            title="Daily Check-in",
            description=f"Hi {user.mention}! Time for your daily questions.\n"
                        f"I'll ask you {len(CONFIG['questions'])} questions.\nPlease respond to each one.",
            color=0x00ff00
        )
        await dm_channel.send(embed=embed)
        await ask_next_question(user, 0)
    except discord.Forbidden:
        logger.error(f"Cannot send DM to user {user.id} - DMs may be disabled")
    except Exception as e:
        logger.error(f"Error starting session with user {user.id}: {e}")

async def ask_next_question(user: discord.User, question_index: int):
    if question_index >= len(CONFIG["questions"]):
        await complete_session(user)
        return
    try:
        dm_channel = await user.create_dm()
        question = CONFIG["questions"][question_index]
        embed = discord.Embed(
            title=f"Question {question_index + 1}/{len(CONFIG['questions'])}",
            description=question,
            color=0x0099ff
        )
        embed.set_footer(text=f"Timeout: {CONFIG['timeout_minutes']} minutes")
        await dm_channel.send(embed=embed)

        def check(message):
            return message.author.id == user.id and isinstance(message.channel, discord.DMChannel)

        try:
            response = await bot.wait_for('message', check=check, timeout=CONFIG["timeout_minutes"] * 60)
            user_responses[user.id][question] = response.content
            await ask_next_question(user, question_index + 1)
        except asyncio.TimeoutError:
            await dm_channel.send("⏰ Session timed out. Your responses so far have been saved.")
            await complete_session(user)
    except Exception as e:
        logger.error(f"Error asking question to user {user.id}: {e}")
        await complete_session(user)

async def complete_session(user: discord.User):
    try:
        dm_channel = await user.create_dm()
        embed = discord.Embed(
            title="Session Complete",
            description="Thank you for your responses! 🎉",
            color=0x00ff00
        )
        await dm_channel.send(embed=embed)
        if user.id in active_sessions:
            del active_sessions[user.id]
        logger.info(f"Completed session for user {user.id}")
        await post_immediate_results(user.id)
    except Exception as e:
        logger.error(f"Error completing session for user {user.id}: {e}")



async def post_results(cfg, clear=True):
    """Post all collected responses to the results channel"""
    channel_id = cfg.get("results_channel_id")
    if not channel_id:
        logger.error(f"No results channel configured for {cfg['name']}!")
        return
    
    try:
        channel = bot.get_channel(channel_id)
        if not channel:
            logger.error(f"Could not find channel with ID {channel_id}")
            return
        
        if user_responses:
            # Create summary embed
            embed = discord.Embed(
                title=f"📊 Daily Check-in Results — {cfg['name']}",
                description=f"Results from {datetime.now().strftime('%B %d, %Y')}",
                color=0xff9900,
                timestamp=datetime.now()
            )

            # Add results for each user
            for user_id, responses in user_responses.items():
                try:
                    user = await bot.fetch_user(user_id)
                    user_name = user.display_name if user else f"User {user_id}"
                    
                    if responses:
                        response_text = ""
                        for question, answer in responses.items():
                            response_text += f"**{question}**\n{answer}\n\n"
                        
                        if len(response_text) > 1024:
                            response_text = response_text[:1021] + "..."
                        
                        embed.add_field(
                            name=f"👤 {user_name}",
                            value=response_text,
                            inline=False
                        )
                    else:
                        embed.add_field(
                            name=f"👤 {user_name}",
                            value="No responses received",
                            inline=False
                        )
                        
                except Exception as e:
                    logger.error(f"Error processing responses for user {user_id}: {e}")
        
            await channel.send(embed=embed)
        if clear:
            # Clear responses for next day
            user_responses.clear()
            active_sessions.clear()
        
        logger.info(f"Posted results to channel for {cfg['name']}")
        
    except Exception as e:
        logger.error(f"Error posting results for {cfg['name']}: {e}")




async def post_immediate_results(user_id):
    """Post all collected responses to the results channel"""
    if not CONFIG["results_channel_id"]:
        logger.error("No results channel configured!")
        return
    
    try:
        channel = bot.get_channel(CONFIG["results_channel_id"])
        if not channel:
            logger.error(f"Could not find channel with ID {CONFIG['results_channel_id']}")
            return
        
        # Create summary embed
        embed = discord.Embed(
            title="📊 Daily Check-in Results",
            description=f"Results from {datetime.now().strftime('%B %d, %Y')}",
            color=0xff9900,
            timestamp=datetime.now()
        )
        
        responses = user_responses.get(user_id, {})
        
        # Add results for each user
        try:
            user = await bot.fetch_user(user_id)
            user_name = user.display_name if user else f"User {user_id}"
            
            if responses:
                response_text = ""
                for question, answer in responses.items():
                    response_text += f"**{question}**\n{answer}\n\n"
                
                if len(response_text) > 1024:
                    response_text = response_text[:1021] + "..."
                
                embed.add_field(
                    name=f"👤 {user_name}",
                    value=response_text,
                    inline=False
                )
            else:
                embed.add_field(
                    name=f"👤 {user_name}",
                    value="No responses received",
                    inline=False
                )
                
        except Exception as e:
            logger.error(f"Error processing responses for user {user_id}: {e}")
        
        await channel.send(embed=embed)
        
        user_responses.pop(user_id, None)  # Remove user responses after posting
        active_sessions.pop(user_id, None)  # Remove active session if exists

    except Exception as e:
        logger.error(f"Error posting results: {e}")


async def daily_task_for_config(cfg):
    global CONFIG
    CONFIG = cfg 
    logger.info(f"Running daily scheduled task: {CONFIG['name']}")
    
    guild = bot.get_guild(CONFIG["guild_id"])
    if not guild:
        logger.error(f"Could not find guild with ID {CONFIG['guild_id']}")
        # return

    tasks_list = []
    for user_id in CONFIG["target_users"]:
        try:
            user = await bot.fetch_user(user_id)
            tasks_list.append(start_question_session(user))
        except discord.NotFound:
            logger.warning(f"User with ID {user_id} not found, skipping.")
        except Exception as e:
            logger.error(f"Error fetching user {user_id}: {e}")

    if tasks_list:
        await asyncio.gather(*tasks_list)


async def debug_guild_info():
    for guild in bot.guilds:
        logger.info(f"=== Guild: {guild.name} ({guild.id}) ===")
        
        for channel in guild.text_channels:
            logger.info(f"Text Channel: {channel.name} ({channel.id})")
        
        async for member in guild.fetch_members(limit=10):  # limit=None for all
            logger.info(f"Member: {member.display_name} ({member.id})")


@bot.event
async def on_ready():
    logger.info(f"Logged in as {bot.user} (ID: {bot.user.id})")
    await debug_guild_info()


# if __name__ == "__main__":
#     bot.run(os.getenv("DISCORD_BOT_TOKEN"))
