# Assignment: Card Games

## "Python Development Practice" Course, Fall Semester 2025

## Course Objectives

1. Develop a full-fledged application with a graphical interface
2. Learn to reasonably use AI tools in development, understanding their strengths and weaknesses
3. Master bot development and decision-making algorithms
4. Practice object-oriented design, type annotations, and testing

---

## Assignment

### Individual Game (Student's Choice)

Choose one card game from the list:

| # | Game | Strategic Depth |
|---|------|-----------------|
| 1 | [Durak](https://en.wikipedia.org/wiki/Durak) | Attack/defense, card counting, trump management |
| 2 | [Blackjack](https://en.wikipedia.org/wiki/Blackjack) | Probability theory, card counting, risk management |
| 3 | [UNO](https://en.wikipedia.org/wiki/Uno_(card_game)) | Hand management, special card timing, color tracking |
| 4 | [Bura](https://en.wikipedia.org/wiki/Bura_(card_game)) | Russian trick-taking game, trump bidding, trick optimization |
| 5 | [Thousand](https://en.wikipedia.org/wiki/Thousand_(card_game)) | Bidding + tricks, point accumulation, mariage combinations |
| 6 | [Swintus](https://koshara.net/swintus/) | Combo system, attack/defense timing, "swintus" management |
| 7 | [Klondike Solitaire](https://en.wikipedia.org/wiki/Klondike_(solitaire)) | Single-player game, completion rate optimization strategy |

You may also propose your own game — subject to instructor approval. Games must not be duplicated: each student selects a unique game (except for the shared game).

### Shared Competition Game: Durak

In addition to their own game, **all** students must implement a bot for Durak. The bots will participate in a tournament (details in the "Competition" section).

The implementation includes:
- A bot class inheriting from `DurakBot` from the provided `durak_bot` module (see files `durak_bot/bot.py`, `durak_bot/game.py`, `durak_bot/runner.py`)
- Your own game must be able to work with other bots implemented according to the same interface

---

## Requirements

### Code Quality (required for any grade)

- Object-oriented design (meaningful use of classes, inheritance, encapsulation)
- Type hints for all functions, methods, and variables
- Docstrings for all public classes and methods
- Clean architecture: separation of logic, UI, and data
- Git repository with meaningful commit history

### AI Usage Documentation (required for any grade)

A `PROMPTS.md` file in the repository root must contain:

1. **Tools**: which AI assistants were used (ChatGPT, GitHub Copilot, Claude, Cursor, local models, etc.)
2. **Successful prompts**: 3–5 examples of prompts that yielded good results, with an explanation of why they worked
3. **Failed prompts**: 2–3 examples where AI gave poor results, and how you fixed it
4. **Conclusions**: what you learned about working with AI, which tasks AI solves well, and which it doesn't
5. **Usage volume**: approximate proportion of code written/generated with AI assistance

The goal is not to hide AI usage, but to **reflect** on it. The instructor evaluates not "who used AI less," but "who better understands when and how to use it."

---

## Grading Scale

> **Python 3.14**. GUI framework — student's choice (pygame, tkinter, PyQt, curses, web, etc.).
> External AI APIs — student's choice (OpenAI, Anthropic, Google, local models, etc.).

### 3 points — Satisfactory (minimum for passing)

**All** of the following must be completed:

- [ ] Card game with graphical interface
- [ ] Player vs Player mode
- [ ] Code quality: OOP, type hints, docstrings
- [ ] Git repository with README (game description, rules, launch instructions)
- [ ] `PROMPTS.md` with AI usage documentation

### 4 points — Satisfactory

Everything for 3 points, plus:

- [ ] Algorithmic bot for your game (Player vs Computer mode)

### 5 points — Good

Everything for 4 points, plus:

- [ ] AI opponent: bot uses external LLM API for decision-making (via your prompt)
- [ ] Player can choose: play against algorithmic bot or against AI

### 6 points — Good

Everything for 5 points, plus:

- [ ] Durak competition bot implemented (inherits `DurakBot`)
- [ ] Your application can load and use external bots via API (import others' implementations)

### 7 points — Good (maximum without extra features)

Everything for 6 points, plus:

- [ ] Impeccable code quality: design patterns, thoughtful module architecture, complete docstrings, logging

### 8–9 points — Excellent

Everything for 7 points, plus **additional features** (minimum 2–3 from the list) **and** tournament participation:

| Feature | Points |
|---------|--------|
| Unit tests (pytest, coverage ≥50%) | +0.5 |
| Multiple bot difficulty levels (≥3 strategies) | +0.5 |
| Game statistics: history, win rate, graphs | +0.5 |
| Replay system: saving and replaying games | +0.5 |
| Analysis tools: probability counting, move recommendations | +0.5 |
| Animations, sound effects, visual polish | +0.5 |
| Web interface (Flask/FastAPI + frontend) | +1 |
| Telegram bot for playing via messenger | +1 |
| Online multiplayer (over network) | +1 |
| Tutorial mode / interactive tutorial | +0.5 |
| CI/CD: GitHub Actions, linters, automated tests | +0.5 |
| Docker containerization | +0.5 |
| Documentation generation (Sphinx, MkDocs) | +0.5 |

*Other features — by agreement with the instructor.*

### 10 points — Excellent

Everything for 7 points, plus:

- [ ] **Minimum 3 additional features** from the table above (total ≥1.5 points)
- [ ] 🥇 **1st place in the Durak tournament**

> A grade of 10 implies you have implemented a full-fledged application with AI integration, additional features, impeccable code quality, **and** won the tournament.

---

## Competition: Durak Tournament

### Format

- **Round-robin**: each bot plays a series of **N games** with every other bot (N is determined at launch, recommended N=10)
- Each game is a standard 36-card Durak for 2 players
- Win = 1 point, Loss = 0
- Final rating: sum of points across all games

### Provided Code

The `durak_bot/` directory contains a module with:

- `bot.py` — abstract class `DurakBot`, data types (`Card`, `GameState`, `Move`)
- `game.py` — Durak game engine (full game logic)
- `runner.py` — tournament runner: loads bots, conducts tournament, outputs results

### Bot API

```python
from durak_bot.bot import DurakBot, GameState, Move

class MyBot(DurakBot):
    def get_name(self) -> str:
        return "MyBot"

    def make_move(self, state: GameState) -> Move:
        # Your strategy here
        ...

    def on_game_start(self, trump_suit: str) -> None:
        # Optional: called at the start of a game
        ...

    def on_opponent_move(self, move: Move) -> None:
        # Optional: called after opponent's move (for analysis)
        ...
```

### Strategies for Inspiration

- **Aggressive**: always attacks with minimum cards, tries to get rid of hand quickly
- **Defensive**: conserves trumps, takes cards when advantageous, drags out the game
- **Card counting**: tracks played cards, makes decisions based on remaining deck
- **Random**: random choice (baseline for testing)
- **LLM-powered**: sends game state to LLM API and follows recommendations

### Tournament Bonus Points

| Place | Bonus |
|-------|-------|
| 🥇 1st place | +2 points to final grade |
| 🥈 2nd place | +1 point to final grade |
| 🥉 3rd place | +0.5 points to final grade |

> The 1st place bonus is a **necessary** condition for a grade of 10.

---

## Deadlines

| Date | Milestone | What is Checked |
|------|-----------|-----------------|
| **September 22** | Game selection | Git repository created, README contains game description and rules, game selected (no duplicates) |
| **October 6** | MVP | Basic game logic implemented, project structured in OOP style |
| **October 20** | GUI | Graphical interface works, PvP game is possible |
| **November 3** | Bot + prompts | Algorithmic bot (PvE), `PROMPTS.md` filled out |
| **November 17** | AI integration | LLM opponent connected, PvAI / PvE mode selection works |
| **December 1** | Tournament bot | Durak bot implemented, tested via runner |
| **December 10** | **Final** | Everything submitted, including additional features |

Intermediate deadlines are guidelines for self-assessment. The grade is based on the final version.

---

## Recommendations

### Using AI in Development

AI is your tool, not a replacement. Recommended approach:

1. **Design** — think through the architecture yourself, then discuss with AI
2. **Implementation** — generate code via AI, but **always** read, understand, and rewrite if necessary
3. **Debugging** — AI helps find bugs well, but doesn't always give optimal solutions
4. **Documentation** — write `PROMPTS.md` in parallel with your work, not at the last moment

### Project Structure

```
my-card-game/
├── README.md
├── PROMPTS.md
├── pyproject.toml
├── src/
│   └── my_game/
│       ├── __init__.py
│       ├── game.py          # Game logic
│       ├── gui.py           # Graphical interface
│       ├── bot.py           # Algorithmic bot
│       ├── ai_bot.py        # AI opponent (LLM API)
│       └── ...
├── durak_bot/               # Your tournament bot (inherits DurakBot)
│   └── my_durak_bot.py
└── tests/
    └── ...
```

### Getting Started

1. Clone the course repository: `git clone <URL>`
2. Study the `durak_bot/` module — the `DurakBot` interface and game engine
3. Choose a game, create your repository
4. Start with game logic (without GUI), then add layers

---

## FAQ

**Q: Can I use AI libraries (openai, anthropic) in the code?**
A: Yes, for implementing the AI opponent. Libraries must be listed in `pyproject.toml`.

**Q: Can I use AI to write all the code?**
A: You can, but the code must be understood and verified by you. During the defense, the instructor may ask about any part of the code.

**Q: What if my bot loses all games in the tournament?**
A: That's normal — you'll gain experience. The tournament bonus only affects the upper bound of the grade.

**Q: Can I implement multiple games?**
A: The main grade is for one game. An additional game may be evaluated as an extra feature.

**Q: Do I need to implement a GUI for the competitive Durak?**
A: No, a text interface is sufficient for the tournament. GUI is only for your main game.
