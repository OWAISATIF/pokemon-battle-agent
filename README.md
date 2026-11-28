# Pokémon Battle Agent

This project provides a Gradio interface with two choices:

- **Random Player** — does not require an OpenAI API key.
- **OpenAI Agent** — uses the OpenAI API and requires `OPENAI_API_KEY`.

## Run locally

```bash
python -m venv .venv
```

Activate the environment, then install dependencies:

```bash
pip install -r requirements.txt
python app.py
```

Open the local URL printed by Gradio.

## Deploy on Render

Create a new **Web Service** and connect this repository.

- Runtime: Python 3
- Build command: `pip install -r requirements.txt`
- Start command: `python app.py`
- Instance type: Free (if available for your account/region)

Render supplies the `PORT` environment variable automatically.

To use the OpenAI Agent, add `OPENAI_API_KEY` in the Render service's Environment settings. Do not put the key in source code or commit it to GitHub.

The Random Player does not need that key.

## Notes

- The app connects to the Pokémon Showdown server configured in `app.py`.
- Free hosting services can sleep, restart, or impose usage limits. A battle may be interrupted if the service stops.
- The application has not been verified against the live Pokémon Showdown server from this package.
