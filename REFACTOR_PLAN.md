# Refactoring Plan: Modularization & Testing

This document outlines the plan to refactor the Discord Bot codebase to improve maintainability, scalability, and reliability.

## 1. Objectives
- **Modularize**: Break down large Cog files into smaller, specialized modules.
- **Abstract Helpers**: Extract common logic (config handling, networking, UI generation) into a `utils` package.
- **Test Coverage**: Implement a testing suite for core logic, excluding Discord's network layer where possible.

---

## 2. Phase 1: Common Utilities & Core Models
Extract shared logic that is currently duplicated or tightly coupled within Cogs.

### Tasks
- [ ] **`utils/config.py`**: Standardize YAML loading and validation (used by Games and Voting).
- [ ] **`utils/ui_builder.py`**: Create helper functions for common Embed styles and Button layouts.
- [ ] **`utils/data_models.py`**: Define standard `Dataclasses` for shared entities (e.g., `User`, `Session`).
- [ ] **`utils/logging_config.py`**: Centralize logging setup to ensure consistent formatting across all cogs.

---

## 3. Phase 2: Cog Decomposition

### Voting Cog (`voting_cog.py`)
*Current state: High complexity, mixes state management, ranking logic, and UI.*
- [ ] **`core/voting/engine.py`**: Extract the ranking/tallying algorithm (pure functions, easy to unit test).
- [ ] **`core/voting/session.py`**: Separate the `VoteSession` and `Participant` state management.
- [ ] **`cogs/voting_cog.py`**: Keep only Discord-specific interactions (commands, button callbacks).

### Game Suggestions Cog (`game_suggestions_cog.py`)
*Current state: High complexity in filtering logic and config parsing.*
- [ ] **`core/games/filter.py`**: Extract `filter_games` and `format_game` into a standalone module.
- [ ] **`core/games/loader.py`**: Move the `Config` class and `load_config` logic here.
- [ ] **`cogs/game_suggestions_cog.py`**: Keep only the Discord UI (`GameFilterView`) and command definitions.

### Music Cog (`music_cog.py`)
*Current state: Large file handling stream resolution, queue management, and UI.*
- [ ] **`core/music/queue.py`**: Extract the `GuildMusicState` and queue manipulation logic.
- [ ] **`core/music/streamer.py`**: Extract `yt-dlp` and `ffmpeg` interaction logic.
- [ ] **`cogs/music_cog.py`**: Keep only the Discord commands and the `NowPlayingView`.

---

## 4. Phase 3: Testing Framework

### Infrastructure
- [ ] Setup `pytest` and `pytest-asyncio`.
- [ ] Configure a mock Discord environment (using `unittest.mock`).

### Unit Tests
- [ ] **Voting Engine**: Test ranking results with various participant inputs.
- [ ] **Game Filter**: Test all combinations of platform/genre/dislike filters.
- [ ] **Music Queue**: Test `play_next`, `skip`, and `stop` logic without running the actual stream.

### Integration Tests
- [ ] Mock a `discord.Interaction` to verify button callbacks.
- [ ] Verify config loading and validation errors.

---

## 5. Proposed Directory Structure
```text
.
├── cogs/                 # Discord Cog classes only
├── core/                 # Business logic (pure Python)
│   ├── voting/
│   ├── games/
│   └── music/
├── utils/               # Shared helpers
│   ├── config.py
│   ├── ui.py
│   └── models.py
├── tests/               # Pytest suite
├── games.yaml
├── voting_config.yaml
└── main.py
```
