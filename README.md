# CyberJack

A blackjack game made with Python and [Kivy](https://kivy.org).<br/>
Inspired by Cyberpunk 2077, a 2020 game by CD Projekt Red.

![Game](docs/round.jpg)

## Run it

### With Docker (Linux)

You need Docker and a desktop with X11 or XWayland.

```bash
docker build -t cyberjack .
xhost +local:
docker run --rm \
  --user "$(id -u):$(id -g)" \
  -e DISPLAY \
  -v /tmp/.X11-unix:/tmp/.X11-unix \
  -e PULSE_SERVER=unix:/tmp/pulse \
  -v "$XDG_RUNTIME_DIR/pulse/native:/tmp/pulse" \
  cyberjack
xhost -local:
```

`xhost +local:` lets local programs open windows on your screen. The last line
turns that off again. If the game is slow, add `--device /dev/dri` to `docker run`
to use your graphics card.

On Windows and Mac, run it with Python instead.

### With Python

Tested with Python 3.13.

```bash
git clone git@github.com:rkanapka/CyberJack.git
cd CyberJack
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Rules

- You start with 1000 €$. The limit is 300 €$ per round before doubling.
- Blackjack pays 3:2. A tie returns your bet.
- The dealer draws until 17 or more.
- Double: twice the bet, one more card, then the dealer plays.

## Code

- `core/`: the rules, with no Kivy code
- `screens/`, `ui/`, `main.kv`: what you see and hear
- `tests/`: tests for the rules
- `tools/make_music.py`: builds both music loops from code

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

The art and music were made for this game. The font is Marcellus (`fonts/OFL.txt`).
