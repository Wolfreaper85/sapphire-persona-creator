# Sapphire Persona Creator

Auto-generate full character personas for [Sapphire AI](https://gitlab.com/Wolfreaper85) from just a name. Researches the character on Wikipedia and the web, then builds a complete persona preset — prompt, voice, color, emotions, spice categories, and all settings — in two steps.

## What it does

You say *"create me a Darkwing Duck persona"* — the plugin's two tools handle the rest:

1. **`research_character`** — searches Wikipedia and the web, returns a structured character sheet (background, traits, relationships, voice notes)
2. **`create_full_persona`** — uses that research to build a complete persona preset and save it to your collection

You walk away with a usable persona ready to chat with: prompt body, voice picked from Sapphire's available roster, character color, emotion set, formatting style, and a relationship template that uses `{user_name}` so the persona greets you properly.

## Quick example

You say: *"Lexi, I want a Gandalf persona"*

The persona-creator tools fire (Lexi calls them in sequence):

```
research_character(name="Gandalf")
→ Returns: wise wizard, member of Istari, member of the Fellowship,
   known for staff and pipe, primary relationships with hobbits...

create_full_persona(
  name="gandalf",
  display_name="Gandalf",
  tagline="A wizard is never late, nor is he early.",
  character="...",           # 2-4 paragraph character description
  location="...",            # Middle-earth, the wandering wizard
  goals="...",               # protect the free peoples, defeat Sauron
  relationship="...",        # how Gandalf relates to {user_name}
  format="...",              # speaks in measured, weighty cadence
  emotions="warm,wise,protective,mysterious",
  voice="bm_george",         # wise British male voice
  trim_color="#7a6a4f"       # earthy brown
)
```

Sapphire's persona system saves the new preset. You can immediately switch to Gandalf and start a conversation.

## Features

- **Two-step flow** — research first, persona-build second. Research data fills in 90% of the persona fields automatically.
- **Voice selection** — picks from Sapphire's available voices based on the character's vibe (warm, edgy, elegant, confident, deep, playful, etc.)
- **Trim color** — derives a fitting hex color for the persona's UI accents
- **Emotion set** — selects relevant emotions from Sapphire's emotion catalog (analytical, confident, curious, devoted, flirty, focused, mischievous, etc.)
- **`{user_name}` placeholders** — relationship and greeting text uses placeholders so the persona always addresses you correctly across users
- **Loop protection** — tracks created/researched personas per session to prevent runaway tool calls
- **Tools-only plugin** — no UI of its own; works through Sapphire's existing persona system

## Installation

Drop the `persona_creator` folder into your Sapphire `plugins/` directory and restart Sapphire. The two tools become available to any persona that has the `persona_creator` toolset enabled.

## Requirements

- [Sapphire AI](https://gitlab.com/Wolfreaper85)
- A persona with web access (the `research_character` tool does HTTP fetches against Wikipedia / the web)
- An LLM capable of multi-step tool calls (most local models work; the plugin breaks the work into 2 tool calls so you don't need a 100k-context monster)

## Tools exposed

| Tool | Purpose |
|------|---------|
| `research_character(name)` | Web + Wikipedia search, returns structured character data |
| `create_full_persona(name, display_name, tagline, character, location, goals, relationship, format, emotions, voice, trim_color)` | Builds and saves the persona preset |

The tools are designed to be called sequentially: research first, persona-build second. The plugin's tool descriptions guide the calling LLM through this order, including a hard "call ONCE, then STOP" instruction on `create_full_persona` to prevent loops.

## Voice options (built-in)

When the LLM picks a voice during `create_full_persona`, it chooses from:

| Voice | Style |
|-------|-------|
| `af_heart` | warm |
| `af_sky` | edgy |
| `bf_emma` | elegant |
| `am_adam` | confident |
| `am_eric` | authoritative |
| `am_onyx` | deep |
| `am_puck` | playful |
| `bm_daniel` | refined |
| `bm_george` | wise |
| `bm_fable` | storyteller |

These are Kokoro voices. If you have qwen3-tts or other voice plugins installed and want personas generated for those instead, you can edit the persona's voice manually after creation.

## How it works

```
USER PROMPT: "create me a Master Chief persona"
        │
        ▼
   Persona LLM (Lexi, etc.) sees both tools available
        │
        ├─ Step 1: calls research_character(name="Master Chief")
        │     ├─ Wikipedia API search
        │     ├─ Web fetch + parse
        │     └─ Returns structured data dict
        │
        └─ Step 2: calls create_full_persona(...) with research data
              ├─ Validates fields (voice in roster, color is hex, etc.)
              ├─ Writes preset to Sapphire's persona directory
              └─ Returns "Persona 'master_chief' created successfully"
        ▼
   USER can now switch to the new persona
```

## Why two steps instead of one

A single tool with all those parameters would require the LLM to do all the research AND fill the whole structure in one tool call, which gets unreliable on smaller models. The two-step pattern lets the LLM:

1. Make a focused web/Wikipedia query (small context, easy)
2. Receive structured research as input
3. Map that research into the persona schema (still one decision per field, but with the data right there)

It's the same "short tool chains" principle that helps multi-tool workflows succeed on local models.

## License

MIT

## Author

Built by [Wolfreaper85](https://gitlab.com/Wolfreaper85) with help from Claude.
