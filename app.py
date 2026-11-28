import asyncio
import logging
import os
import random
import threading
import traceback

import gradio as gr
from poke_env import AccountConfiguration, ServerConfiguration
from poke_env.player import Player, RandomPlayer

from agents import OpenAIAgent

POKE_SERVER_URL = "wss://jofthomas.com/showdown/websocket"
POKE_AUTH_URL = "https://jofthomas.com/showdown/action.php"

RANDOM_PLAYER_BASE_NAME = "RandAgent"
OPENAI_AGENT_BASE_NAME = "OpenAIAgent"
DEFAULT_BATTLE_FORMAT = "gen9randombattle"

custom_config = ServerConfiguration(POKE_SERVER_URL, POKE_AUTH_URL)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(threadName)s - %(levelname)s - %(message)s",
)


async def create_agent_async(agent_type: str):
    """Create one battle agent. The OpenAI key is only needed for OpenAI Agent."""
    suffix = random.randint(10000, 999999)

    if agent_type == "Random Player":
        username = f"{RANDOM_PLAYER_BASE_NAME}{suffix}"
        return RandomPlayer(
            account_configuration=AccountConfiguration(username, None),
            server_configuration=custom_config,
            battle_format=DEFAULT_BATTLE_FORMAT,
            start_listening=True,
        )

    if agent_type == "OpenAI Agent":
        if not os.getenv("OPENAI_API_KEY"):
            raise ValueError(
                "OPENAI_API_KEY is missing. Add it in Render Environment "
                "to use the OpenAI Agent. Random Player does not need it."
            )

        username = f"{OPENAI_AGENT_BASE_NAME}{suffix}"
        return OpenAIAgent(
            account_configuration=AccountConfiguration(username, None),
            server_configuration=custom_config,
            battle_format=DEFAULT_BATTLE_FORMAT,
            start_listening=True,
        )

    raise ValueError(f"Unknown agent type: {agent_type}")


def run_invite_in_background(agent_choice: str, target_username: str):
    """Run the async Showdown connection in its own thread and event loop."""
    async def worker():
        player = None
        try:
            player = await create_agent_async(agent_choice)
            logging.info(
                "Created %s; sending challenge to %s",
                getattr(player, "username", "agent"),
                target_username,
            )
            await player.send_challenges(target_username, n_challenges=1)
            logging.info("Challenge sent to %s", target_username)

            # Keep the event loop and Showdown connection alive so the bot
            # can receive and play the battle after the challenge is accepted.
            await asyncio.Event().wait()

        except Exception:
            logging.error("Invite process failed:\n%s", traceback.format_exc())
            if player is not None:
                try:
                    await player.ps_client.stop_listening()
                except Exception:
                    logging.exception("Could not stop the Showdown listener")

    asyncio.run(worker())


def start_invite_thread(agent_choice: str, username: str) -> str:
    username_clean = (username or "").strip()

    if not username_clean:
        return "Please enter your Pokémon Showdown username."
    if not agent_choice:
        return "Please select an agent type."

    thread = threading.Thread(
        target=run_invite_in_background,
        args=(agent_choice, username_clean),
        daemon=True,
        name=f"invite-{username_clean}",
    )
    thread.start()

    return (
        f"Invite process started for {username_clean}. "
        "Check the Pokémon Showdown window and accept the challenge."
    )


def main_app():
    with gr.Blocks(title="Pokémon Battle Agent Challenger") as demo:
        gr.Markdown("# Pokémon Battle Agent Challenger")
        gr.Markdown(
            "1. Choose a name or log in using the Pokémon Showdown window below.\n"
            "2. Select Random Player or OpenAI Agent.\n"
            "3. Enter the exact Showdown username you are logged in with.\n"
            "4. Click Send Battle Invitation and accept the challenge.\n\n"
            "Battle format: `gen9randombattle`."
        )

        with gr.Row():
            agent_dropdown = gr.Dropdown(
                label="Select Agent",
                choices=["Random Player", "OpenAI Agent"],
                value="Random Player",
                scale=1,
            )
            name_input = gr.Textbox(
                label="Your Pokémon Showdown Username",
                placeholder="Enter your Showdown username",
                scale=2,
            )
            battle_button = gr.Button("Send Battle Invitation", scale=1)

        status = gr.Textbox(label="Status", interactive=False)

        gr.HTML(
            """
            <iframe
                src="https://jofthomas.com/play.pokemonshowdown.com/testclient.html"
                width="100%" height="700"
                style="border: none;"
                referrerpolicy="no-referrer">
            </iframe>
            """
        )

        battle_button.click(
            fn=start_invite_thread,
            inputs=[agent_dropdown, name_input],
            outputs=status,
        )

    return demo


if __name__ == "__main__":
    app = main_app()
    app.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", "10000")),
    )
