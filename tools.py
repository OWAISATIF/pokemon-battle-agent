toolsList = [
    {
        "type": "function",
        "function": {
            "name": "choose_move",
            "description": "Select an available attacking or status move.",
            "parameters": {
                "type": "object",
                "properties": {
                    "move_name": {
                        "type": "string",
                        "description": "Exact name of one of the available moves.",
                    }
                },
                "required": ["move_name"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "choose_switch",
            "description": "Select an available Pokémon from the bench to switch into.",
            "parameters": {
                "type": "object",
                "properties": {
                    "pokemon_name": {
                        "type": "string",
                        "description": "Exact species name of one available switch.",
                    }
                },
                "required": ["pokemon_name"],
                "additionalProperties": False,
            },
        },
    },
]
