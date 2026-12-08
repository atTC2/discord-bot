"""
welfare_cog.py
--------------
Every so often (30-50 minutes by default), joins the busiest voice channel,
plays one random clip from sounds/welfare/ and leaves again.

Setup: add "welfare_cog" to EXTENSIONS in main.py (after "voting_cog"), drop
clips into sounds/welfare/ (any filename), and set `enabled: true` in
welfare_config.yaml. Both are created on first run.

Music always wins: a check is skipped while anything is playing, paused,
loading or queued, and a !play during a check cuts the clip off.
"""

import asyncio
import logging
import random
import time
from pathlib import Path
from typing import Optional

import discord
import yaml
from discord.ext import commands

logger = logging.getLogger("bot.welfare")

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "welfare_config.yaml"
SOUNDS_DIR = BASE_DIR / "sounds" / "welfare"
EXTENSIONS = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}
CLIP_TIMEOUT = 60  # seconds; longer clips are cut off

DEFAULTS = {"enabled": False, "min_minutes": 30, "max_minutes": 50, "volume": 0.5}

TEMPLATE = """\
# Welfare check settings. Re-read each time, so no restart is needed
# (a new interval applies after the check already scheduled).
enabled: false      # set to true once you have clips in sounds/welfare/
min_minutes: 30
max_minutes: 50
volume: 0.5         # 0.0 - 2.0
"""


def load_config() -> dict:
    try:
        if not CONFIG_PATH.exists():
            CONFIG_PATH.write_text(TEMPLATE, encoding="utf-8")
        raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
        low = max(1.0, float(raw.get("min_minutes", DEFAULTS["min_minutes"])))
        high = max(low, float(raw.get("max_minutes", DEFAULTS["max_minutes"])))
        volume = max(0.0, min(float(raw.get("volume", DEFAULTS["volume"])), 2.0))
        return {"enabled": raw.get("enabled") is True,
                "min_minutes": low, "max_minutes": high, "volume": volume}
    except (OSError, yaml.YAMLError, ValueError, TypeError, AttributeError):
        logger.exception("Couldn't read %s; welfare checks disabled until fixed", CONFIG_PATH.name)
        return dict(DEFAULTS)


class WelfareCog(commands.Cog, name="Welfare"):
    """Random posture, hydration and other check-ins in voice."""
    COG_EMOJI = "💧"

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.task: Optional[asyncio.Task] = None
        self.next_check: Optional[float] = None  # unix time
        self.last_clip: Optional[Path] = None
        self.running: set = set()      # guild ids with a check in progress
        self.handed_over: set = set()  # guild ids where !play took the connection

    async def cog_load(self):
        SOUNDS_DIR.mkdir(parents=True, exist_ok=True)
        load_config()  # creates the file on first run
        self.task = asyncio.create_task(self._scheduler())

    async def cog_unload(self):
        if self.task:
            self.task.cancel()

    # ---------- scheduling ----------

    async def _scheduler(self):
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            config = load_config()
            delay = random.uniform(config["min_minutes"], config["max_minutes"]) * 60
            self.next_check = time.time() + delay
            await asyncio.sleep(delay)

            if not load_config()["enabled"]:
                continue
            for guild in self.bot.guilds:
                try:
                    result = await self._run_check(guild)
                    logger.info("%s: %s", guild.name, result)
                except Exception:
                    logger.exception("Welfare check failed in %s", guild.name)

    # ---------- helpers ----------

    def _music_busy(self, guild: discord.Guild) -> bool:
        vc = guild.voice_client
        if vc and (vc.is_playing() or vc.is_paused()):
            return True
        music = self.bot.get_cog("Music")
        state = music.guild_states.get(guild.id) if music else None
        # Also covers the gap while a track is still loading.
        return bool(state and (state.current_track or state.queue))

    def _humans(self, channel) -> int:
        # voice_states works without the privileged members intent.
        count = 0
        for user_id in channel.voice_states:
            member = channel.guild.get_member(user_id)
            if user_id != self.bot.user.id and not (member and member.bot):
                count += 1
        return count

    def _pick_channel(self, guild: discord.Guild):
        vc = guild.voice_client
        if vc and self._humans(vc.channel):
            return vc.channel  # already sat with people, stay there
        channels = [
            c for c in guild.voice_channels
            if c != guild.afk_channel and self._humans(c)
            and c.permissions_for(guild.me).connect
            and c.permissions_for(guild.me).speak
        ]
        if not channels:
            return None
        return max(channels, key=lambda c: (self._humans(c), random.random()))

    def _pick_clip(self) -> Optional[Path]:
        clips = [p for p in SOUNDS_DIR.glob("*") if p.suffix.lower() in EXTENSIONS]
        if len(clips) > 1 and self.last_clip in clips:
            clips.remove(self.last_clip)  # no immediate repeats
        return random.choice(clips) if clips else None

    async def _run_check(self, guild: discord.Guild, channel=None) -> str:
        """Plays one clip if it's safe to. Returns a description of what happened."""
        if guild.id in self.running:
            return "A welfare check is already running."
        if self._music_busy(guild):
            return "Skipped: music or other audio is in use."
        channel = channel or self._pick_channel(guild)
        if channel is None:
            return "Skipped: nobody is in voice."
        clip = self._pick_clip()
        if clip is None:
            return "Skipped: no clips in sounds/welfare/."

        self.running.add(guild.id)
        self.handed_over.discard(guild.id)
        vc = guild.voice_client
        connected_here = False
        try:
            if vc is None:
                vc = await channel.connect(timeout=15, reconnect=False)
                connected_here = True
            elif vc.channel != channel:
                await vc.move_to(channel)

            # Things may have changed while connecting.
            if guild.id in self.handed_over or self._music_busy(guild):
                self.handed_over.add(guild.id)
                return "Skipped: other audio started."

            loop = asyncio.get_running_loop()
            finished = asyncio.Event()

            def after(error):
                if error:
                    logger.error("Playback error: %s", error)
                loop.call_soon_threadsafe(finished.set)

            source = discord.PCMVolumeTransformer(
                discord.FFmpegPCMAudio(str(clip)), volume=load_config()["volume"])
            vc.play(source, after=after)
            self.last_clip = clip
            try:
                await asyncio.wait_for(finished.wait(), timeout=CLIP_TIMEOUT)
            except asyncio.TimeoutError:
                if guild.id not in self.handed_over:
                    vc.stop()
            return f"Played {clip.stem} in {channel.name}."
        finally:
            self.running.discard(guild.id)
            # Leave only if we joined, and music hasn't since taken over.
            if connected_here and guild.id not in self.handed_over:
                await vc.disconnect()

    @commands.Cog.listener()
    async def on_command(self, ctx: commands.Context):
        """Hand the voice connection to music if !play arrives mid-check."""
        if ctx.command.name == "play" and ctx.guild and ctx.guild.id in self.running:
            self.handed_over.add(ctx.guild.id)
            if ctx.guild.voice_client:
                ctx.guild.voice_client.stop()

    # ---------- commands ----------

    @commands.command(name="welfare_check")
    @commands.guild_only()
    async def welfare_check(self, ctx: commands.Context):
        """Run a welfare check right now.

        Plays in your voice channel, or the busiest one if you're not in voice.
        Works even when scheduled checks are disabled, so you can test clips.
        """
        voice = ctx.author.voice
        result = await self._run_check(ctx.guild, voice.channel if voice else None)
        await ctx.reply(result, mention_author=False)

    @commands.command(name="welfare_status")
    async def welfare_status(self, ctx: commands.Context):
        """Show whether checks are on and when the next one is due."""
        if not load_config()["enabled"]:
            message = "Scheduled welfare checks are off (see `welfare_config.yaml`)."
        elif self.next_check:
            message = f"Next welfare check <t:{int(self.next_check)}:R>."
        else:
            message = "No welfare check scheduled yet."
        await ctx.reply(message, mention_author=False)

    async def cog_command_error(self, ctx: commands.Context, error: commands.CommandError):
        logger.error("Error in %s", ctx.command, exc_info=error)
        await ctx.reply(f"⚠️ Something went wrong: {error}", mention_author=False)


async def setup(bot: commands.Bot):
    await bot.add_cog(WelfareCog(bot))
