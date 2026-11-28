import json
import os

from openai import AsyncOpenAI
from poke_env.environment.battle import Battle
from poke_env.environment.move import Move
from poke_env.environment.pokemon import Pokemon
from poke_env.player import Player

from tools import toolsList


class OpenAIAgent(Player):
    """Pokémon battle agent that asks OpenAI to choose a move or switch."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is not set.")

        self.openai_client = AsyncOpenAI(api_key=api_key)
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o")
        self.functions = toolsList

    def _format_battle_state(self, battle: Battle) -> str:
        active = battle.active_pokemon
        opponent = battle.opponent_active_pokemon

        active_info = "Your active Pokémon: "
        if active:
            active_info += (
                f"{active.species}, types={active.types}, "
                f"HP={active.current_hp_fraction * 100:.1f}%, "
                f"status={active.status}, boosts={active.boosts}"
            )
        else:
            active_info += "None"

        opponent_info = "Opponent's active Pokémon: "
        if opponent:
            opponent_info += (
                f"{opponent.species}, types={opponent.types}, "
                f"HP={opponent.current_hp_fraction * 100:.1f}%, "
                f"status={opponent.status}, boosts={opponent.boosts}"
            )
        else:
            opponent_info += "None"

        moves = [
            f"{move.id} (type={move.type}, power={move.base_power}, "
            f"accuracy={move.accuracy}, category={move.category})"
            for move in battle.available_moves
        ]
        switches = [
            f"{pokemon.species} (HP={pokemon.current_hp_fraction * 100:.1f}%)"
            for pokemon in battle.available_switches
        ]

        return (
            f"{active_info}\n{opponent_info}\n"
            f"Available moves: {moves or 'None'}\n"
            f"Available switches: {switches or 'None'}\n"
            f"Weather: {battle.weather}\n"
            f"Fields: {battle.fields}\n"
            f"Your side conditions: {battle.side_conditions}\n"
            f"Opponent side conditions: {battle.opponent_side_conditions}"
        )

    async def _get_openai_decision(self, battle_state: str):
        system_prompt = (
            "You are a skilled Pokémon battle AI. Choose the best legal action "
            "from the available moves or switches. Only choose an action listed "
            "in the current battle state."
        )

        try:
            response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": (
                            f"Current battle state:\n{battle_state}\n"
                            "Choose by calling choose_move or choose_switch."
                        ),
                    },
                ],
                tools=self.functions,
                tool_choice="auto",
                temperature=0.3,
            )

            message = response.choices[0].message
            if not message.tool_calls:
                return None

            call = message.tool_calls[0]
            return {
                "name": call.function.name,
                "arguments": json.loads(call.function.arguments),
            }

        except Exception as exc:
            print(f"OpenAI decision error: {exc}")
            return None

    def _find_move_by_name(self, battle: Battle, move_name: str):
        normalized = move_name.lower().replace(" ", "").replace("-", "")
        for move in battle.available_moves:
            if move.id.lower() == normalized or move.name.lower() == move_name.lower():
                return move
        return None

    def _find_pokemon_by_name(self, battle: Battle, pokemon_name: str):
        normalized = pokemon_name.lower().replace(" ", "").replace("-", "")
        for pokemon in battle.available_switches:
            species = pokemon.species.lower().replace(" ", "").replace("-", "")
            if species == normalized:
                return pokemon
        return None

    async def choose_move(self, battle: Battle):
        state = self._format_battle_state(battle)
        decision = await self._get_openai_decision(state)

        if decision:
            name = decision["name"]
            arguments = decision["arguments"]

            if name == "choose_move":
                move_name = arguments.get("move_name", "")
                chosen_move = self._find_move_by_name(battle, move_name)
                if chosen_move is not None:
                    return self.create_order(chosen_move)

            elif name == "choose_switch":
                pokemon_name = arguments.get("pokemon_name", "")
                chosen_pokemon = self._find_pokemon_by_name(battle, pokemon_name)
                if chosen_pokemon is not None:
                    return self.create_order(chosen_pokemon)

        # Safe fallback if the API fails or returns an invalid action.
        return self.choose_random_move(battle)
