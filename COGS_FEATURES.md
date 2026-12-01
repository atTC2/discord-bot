# Bot Cogs Features

This document describes the features and functionalities of the various cogs implemented in this Discord bot.

## 🗳️ Voting Cog (`voting_cog.py`)
The Voting Cog is designed to facilitate structured, ranked voting for elections or decision-making within a Discord voice channel.

- **Ranked Voting**: Members in a voice channel are prompted to provide a ranked list of candidates.
- **Automatic Tallying**: The bot automatically tallies results and handles tie-breakers by triggering additional rounds if necessary.
- **Live Tracking**: Provides a "tracking message" in the text channel that updates as the voting process progresses.
- **Abstention Support**: Participants can choose to abstain from voting.
- **Runner-up History**: Displays historical runners-up for each candidate.
- **Commands**:
    - `!start_vote`: Snapshot members in a voice channel and begin the voting process.
    - `!end_vote`: Finalize the vote and announce the winner.
    - `!cancel_vote`: Cancel the current vote and reset the session.
- **Configuration**: Customizable thresholds for minimum participants and votes via `voting_config.yaml`.

## 🎲 Game Suggestions Cog (`game_suggestions_cog.py`)
The Game Suggestions Cog helps groups decide what to play by filtering a curated list of games based on current preferences and player status.

- **Curated Game List**: Managed via `games.yaml`, including titles, URLs, and metadata (Mac compatibility, Remote Play, effort level).
- **Dynamic Filtering**: Interactive buttons allow users to filter games by:
    - **Platform**: Mac-compatible or Remote Play.
    - **Genre**: Filter by categories like RTS, Party, Shooter, etc.
    - **Low Effort**: Filter for games that are easy to jump into.
- **Smart Avoidance**: Automatically hides games that players in your current voice channel have added to their "dislikes" list.
- **Ease of Use**:
    - `!suggest_games`: Shows the filtered list with a live-updating UI.
    - `!game_ids`: Generates the configuration snippet needed to add a new player's "dislikes" to the system.

## 🎵 Music Cog (`music_cog.py`)
The Music Cog provides high-quality YouTube streaming directly into Discord voice channels.

- **Streaming Engine**: Uses `yt-dlp` and `ffmpeg` to stream high-quality audio.
- **Playlist Support**: Handles both individual video links and full playlist URLs.
- **Interactive Panel**: Instead of spamming messages, the bot maintains a single, live-updating "Now Playing" panel.
- **Playback Controls**: The panel includes buttons for:
    - **Skip**: Move to the next track in the queue.
    - **Pause/Resume**: Toggle playback state.
    - **Restart**: Re-play the current track from the beginning.
    - **Stop**: Clear the queue and disconnect from the voice channel.
- **Commands**:
    - `!play <url>`: Joins a channel and starts/queues a track.
    - `!skip`: Skips the current track.
    - `!queue`: Shows a snapshot of the current queue.
    - `!stop`: Stops everything and disconnects.
