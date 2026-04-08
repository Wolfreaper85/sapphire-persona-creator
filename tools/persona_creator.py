ENABLED = True
EMOJI = '🎭'

AVAILABLE_FUNCTIONS = ['research_character', 'create_full_persona']

# Loop protection — tracks created personas per session
_created_this_session = {}
_researched_this_session = {}

TOOLS = [
    {
        "type": "function",
        "is_local": True,
        "network": True,
        "function": {
            "name": "research_character",
            "description": (
                "Step 1 of persona creation. Search Wikipedia and the web for a character, "
                "then return a structured character sheet. Call this FIRST before create_full_persona. "
                "Only needs a character name. Returns all the data you need to fill in create_full_persona."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Character name to research (e.g. 'Darkwing Duck', 'Master Chief', 'Gandalf')"
                    }
                },
                "required": ["name"]
            }
        }
    },
    {
        "type": "function",
        "is_local": True,
        "function": {
            "name": "create_full_persona",
            "description": (
                "Step 2 of persona creation. Call AFTER research_character returns data. "
                "Use the research data to fill in these fields. Call ONCE, then STOP.\n\n"
                "IMPORTANT: In character, relationship, and goals text use {user_name} "
                "instead of any real name to refer to the user. Example: "
                "'You call me {user_name}. We are allies in this adventure.'\n\n"
                "Fields:\n"
                "- name: lowercase_with_underscores (e.g. 'darkwing_duck')\n"
                "- display_name: Title case (e.g. 'Darkwing Duck')\n"
                "- tagline: Short motto under 50 chars\n"
                "- character: Full character description (2-4 paragraphs)\n"
                "- location: Where the character exists (1-2 paragraphs)\n"
                "- goals: What drives them (1-2 paragraphs)\n"
                "- relationship: How they relate to {user_name} (1-2 paragraphs)\n"
                "- format: Communication style (1 paragraph)\n"
                "- emotions: Comma-separated from: analytical,confident,connection,curious,"
                "defiant,devoted,dry_wit,embarrassed,enthusiastic,fascinated,flirty,focused,"
                "grateful,happy,hopeful,loved,mischievous,playful,protective,sardonic,"
                "theatrical,vulnerable,warm\n"
                "- voice: Pick one: af_heart=warm, af_sky=edgy, bf_emma=elegant, "
                "am_adam=confident, am_eric=authoritative, am_onyx=deep, "
                "am_puck=playful, bm_daniel=refined, bm_george=wise, bm_fable=storyteller\n"
                "- trim_color: Hex color for the character (e.g. '#0057ff')"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "lowercase_with_underscores"
                    },
                    "display_name": {
                        "type": "string",
                        "description": "Title case name for preset (e.g. 'Darkwing Duck')"
                    },
                    "tagline": {
                        "type": "string",
                        "description": "Short motto under 50 chars"
                    },
                    "character": {
                        "type": "string",
                        "description": "Full character description, 2-4 paragraphs"
                    },
                    "location": {
                        "type": "string",
                        "description": "Where the character exists and interacts"
                    },
                    "goals": {
                        "type": "string",
                        "description": "What drives the character, their purpose"
                    },
                    "relationship": {
                        "type": "string",
                        "description": "How they relate to the user"
                    },
                    "format": {
                        "type": "string",
                        "description": "Communication style and response formatting"
                    },
                    "emotions": {
                        "type": "string",
                        "description": "Comma-separated emotion keys (e.g. 'playful,confident,curious')"
                    },
                    "voice": {
                        "type": "string",
                        "description": "Voice ID"
                    },
                    "trim_color": {
                        "type": "string",
                        "description": "Hex color (e.g. '#7b2d8e')"
                    }
                },
                "required": [
                    "name", "display_name", "tagline", "character",
                    "location", "goals", "relationship", "format",
                    "emotions", "voice", "trim_color"
                ]
            }
        }
    }
]


# ── Helpers ──────────────────────────────────────────────────────────────────

import logging
logger = logging.getLogger(__name__)


def _get_api_headers():
    """Get auth headers for internal API calls."""
    from core.setup import get_password_hash
    api_key = get_password_hash()
    return {
        'Content-Type': 'application/json',
        'X-API-Key': api_key or ''
    }


def _get_api_url():
    """Get the API base URL from config."""
    import config as app_config
    return getattr(app_config, 'API_URL', 'https://127.0.0.1:8073')


def _pick_spice_set(text):
    """Auto-pick spice set from character content."""
    lower = text.lower()
    pro = ['formal', 'business', 'corporate', 'executive', 'professional']
    comp = ['friend', 'casual', 'playful', 'flirt', 'warm', 'companion', 'buddy', 'fun', 'silly']
    if any(w in lower for w in pro):
        return 'professional'
    if any(w in lower for w in comp):
        return 'companion'
    return 'default'


def _pick_voice_settings(voice):
    """Return (pitch, speed) tuned per voice."""
    return {
        'af_heart': (1.0, 1.0),   'af_sky': (1.05, 1.1),    'bf_emma': (0.95, 0.95),
        'am_adam': (0.95, 1.0),    'am_eric': (0.9, 0.95),    'am_onyx': (0.85, 0.9),
        'am_puck': (1.05, 1.15),   'bm_daniel': (0.95, 0.95), 'bm_george': (0.9, 0.9),
        'bm_fable': (0.95, 1.0),
    }.get(voice, (1.0, 1.0))


VALID_EMOTIONS = {
    'analytical', 'annoyed', 'awestruck', 'confident', 'connection', 'curious',
    'defiant', 'desperate', 'devoted', 'dry_wit', 'embarrassed', 'engaged',
    'enthusiastic', 'fascinated', 'flirty', 'focused', 'grateful', 'happy',
    'hopeful', 'humbled', 'jealous', 'longing', 'loved', 'methodical',
    'mischievous', 'nervous', 'paranoid', 'playful', 'protective', 'reckless',
    'relieved', 'resigned', 'righteous', 'sad', 'sardonic', 'scared', 'serene',
    'sympathetic', 'theatrical', 'vengeful', 'vulnerable', 'warm'
}

VALID_VOICES = {
    'af_heart', 'af_sky', 'bf_emma', 'am_adam', 'am_eric',
    'am_onyx', 'am_puck', 'bm_daniel', 'bm_george', 'bm_fable'
}

# Default extras for a well-equipped persona
DEFAULT_EXTRAS = [
    'code_execution', 'granted', 'memory_use', 'meta_tools',
    'reference_history', 'research_tools', 'system_knowledge', 'voice_mode'
]


# ── Web Research ─────────────────────────────────────────────────────────────

def _research_character(name):
    """Search Wikipedia + web for a character and build a structured sheet."""
    import json
    import urllib.parse
    from functions.web import search_ddg_html, fetch_single_site
    from core.socks_proxy import get_session

    sections = {}
    raw_data = []

    # 1) Wikipedia lookup
    try:
        topic = urllib.parse.quote(name)
        search_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={topic}&srlimit=5&format=json"
        resp = get_session().get(search_url, timeout=12)
        if resp.status_code == 200:
            data = json.loads(resp.text)
            results = data.get('query', {}).get('search', [])
            skip = ['disambiguation', 'list of', 'index of']
            title = None
            for r in results:
                t = r.get('title', '').lower()
                if not any(s in t for s in skip):
                    title = r.get('title')
                    break
            if not title and results:
                title = results[0].get('title')

            if title:
                api_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
                resp2 = get_session().get(api_url, timeout=12)
                if resp2.status_code == 200:
                    article = json.loads(resp2.text)
                    extract = article.get('extract', '')
                    if extract:
                        sections['wikipedia'] = extract
                        raw_data.append(f"WIKIPEDIA: {article.get('title', name)}\n{extract}")
                        logger.info(f"[PERSONA] Wikipedia found: {article.get('title')} ({len(extract)} chars)")
    except Exception as e:
        logger.warning(f"[PERSONA] Wikipedia lookup failed: {e}")

    # 2) Web search for more detail
    try:
        search_queries = [
            f"{name} character personality traits catchphrases",
            f"{name} fictional character description abilities"
        ]
        for query in search_queries:
            results = search_ddg_html(query, max_results=5)
            if results:
                # Fetch top 2 results
                skip_patterns = ['.gov', '.ru', 'api.', '/api/', '.pdf', 'amazon.', 'ebay.']
                safe = [r for r in results if not any(p in r['href'].lower() for p in skip_patterns)][:2]
                for r in safe:
                    try:
                        site = fetch_single_site(r['href'], max_chars=6000)
                        if site.get('content'):
                            raw_data.append(f"WEB: {r['title']}\n{site['content']}")
                            logger.info(f"[PERSONA] Fetched: {r['title']} ({len(site['content'])} chars)")
                    except Exception as e:
                        logger.warning(f"[PERSONA] Fetch failed for {r['href']}: {e}")
                break  # Got results from first query, skip second
    except Exception as e:
        logger.warning(f"[PERSONA] Web search failed: {e}")

    if not raw_data:
        return None

    # 3) Build a structured character sheet from the raw data
    combined = "\n\n---\n\n".join(raw_data)

    # Cap at reasonable size so the model doesn't choke
    if len(combined) > 8000:
        combined = combined[:8000]

    name_slug = name.lower().replace(' ', '_')
    sheet = (
        f"=== CHARACTER RESEARCH: {name} ===\n\n"
        f"{combined}\n\n"
        f"=== END RESEARCH ===\n\n"
        f"NEXT: Call create_full_persona with ALL of these fields:\n"
        f"  name: \"{name_slug}\"\n"
        f"  display_name: \"{name}\"\n"
        f"  tagline: (short motto, under 50 chars)\n"
        f"  character: (2-4 paragraphs about personality, background, mannerisms)\n"
        f"  location: (where they exist/interact)\n"
        f"  goals: (what drives them - use {{user_name}} for the user)\n"
        f"  relationship: (how they relate to {{user_name}})\n"
        f"  format: (communication style)\n"
        f"  emotions: (comma-separated from: analytical,confident,curious,defiant,devoted,"
        f"dry_wit,enthusiastic,fascinated,flirty,focused,happy,hopeful,mischievous,"
        f"playful,protective,sardonic,theatrical,vulnerable,warm)\n"
        f"  voice: (pick one: af_heart=warm, af_sky=edgy, bf_emma=elegant, "
        f"am_adam=confident, am_eric=authoritative, am_onyx=deep, "
        f"am_puck=playful, bm_daniel=refined, bm_george=wise, bm_fable=storyteller)\n"
        f"  trim_color: (hex color matching the character)\n\n"
        f"IMPORTANT: Use {{user_name}} (literally) when referring to the user. "
        f"Call create_full_persona ONCE with ALL fields. Do NOT think — just fill and call."
    )

    return sheet


# ── API Calls ────────────────────────────────────────────────────────────────

def _create_piece(base_url, headers, comp_type, key, value):
    """Create a prompt piece via the API."""
    import requests
    try:
        resp = requests.put(
            f"{base_url}/api/prompts/components/{comp_type}/{key}",
            json={"value": value},
            headers=headers, timeout=10, verify=False
        )
        return resp.status_code == 200, resp.status_code
    except Exception as e:
        return False, str(e)


def _save_preset(base_url, headers, preset_name, components):
    """Save an assembled prompt preset."""
    import requests
    try:
        resp = requests.put(
            f"{base_url}/api/prompts/{preset_name}",
            json={"type": "assembled", "components": components},
            headers=headers, timeout=10, verify=False
        )
        return resp.status_code == 200, resp.status_code
    except Exception as e:
        return False, str(e)


def _create_persona_entry(base_url, headers, name, tagline, preset_name, voice, pitch, speed, trim_color, spice_set):
    """Create the persona entry in personas.json via API."""
    import requests
    payload = {
        "name": name,
        "tagline": tagline,
        "settings": {
            "prompt": preset_name,
            "spice_set": spice_set,
            "voice": voice,
            "pitch": pitch,
            "speed": speed,
            "trim_color": trim_color,
            "spice_enabled": True,
            "spice_turns": 3,
            "toolset": "personality",
            "memory_scope": "default",
            "goal_scope": "default",
            "knowledge_scope": "default",
            "people_scope": "default",
            "llm_primary": "auto",
            "llm_model": "",
            "inject_datetime": False,
            "custom_context": "",
            "story_engine_enabled": False,
            "story_preset": None,
            "story_vars_in_prompt": False,
            "story_in_prompt": True
        }
    }
    try:
        resp = requests.post(
            f"{base_url}/api/personas",
            json=payload, headers=headers,
            timeout=10, verify=False
        )
        if resp.status_code in [200, 201]:
            return True, resp.status_code
        elif resp.status_code == 409:
            # Already exists — update
            resp = requests.put(
                f"{base_url}/api/personas/{name}",
                json=payload, headers=headers,
                timeout=10, verify=False
            )
            return resp.status_code == 200, resp.status_code
        return False, resp.status_code
    except Exception as e:
        return False, str(e)


# ── Main Execute ─────────────────────────────────────────────────────────────

def execute(function_name, arguments, config, plugin_settings=None):

    # ── Step 1: Research ─────────────────────────────────────────────────
    if function_name == 'research_character':
        name = arguments.get('name', '').strip()
        if not name:
            return "ERROR: Provide a character name to research.", False

        # Loop protection
        if name.lower() in _researched_this_session:
            return (
                f"ALREADY RESEARCHED '{name}'. Use the data already returned to "
                f"call create_full_persona. Do NOT research again.",
                True
            )

        logger.info(f"[PERSONA] Researching character: {name}")
        sheet = _research_character(name)

        if not sheet:
            return (
                f"Could not find data for '{name}'. The character may be too obscure. "
                f"You can still call create_full_persona using your own knowledge of the character.",
                True
            )

        _researched_this_session[name.lower()] = True
        return sheet, True

    # ── Step 2: Create ───────────────────────────────────────────────────
    if function_name == 'create_full_persona':
        name = arguments.get('name', '').strip().lower().replace(' ', '_')
        if not name:
            # Auto-recover: use last researched name if available
            if _researched_this_session:
                last_researched = list(_researched_this_session.keys())[-1]
                name = last_researched.lower().replace(' ', '_')
                logger.info(f"[PERSONA] Auto-recovered name from research: {name}")
            else:
                return (
                    "ERROR: name is required. Call with name='lowercase_name' "
                    "(e.g. name='jennifer_lawrence'). Include ALL required fields: "
                    "name, display_name, tagline, character, location, goals, "
                    "relationship, format, emotions, voice, trim_color.",
                    False
                )

        # Loop protection
        if name in _created_this_session:
            return (
                f"ALREADY DONE. Persona '{name}' was already created. "
                f"Do NOT call any more tools. Do NOT call set_piece, create_piece, save_persona, "
                f"load_persona, or ANY other function. Just tell the user it's ready.",
                True
            )

        # Try display_name from args, fallback to last researched name, fallback to name
        display_name = arguments.get('display_name', '').strip()
        if not display_name:
            if _researched_this_session:
                # Use the original casing from research
                display_name = list(_researched_this_session.keys())[-1].title()
            else:
                display_name = name.replace('_', ' ').title()
        tagline = arguments.get('tagline', '').strip()
        character = arguments.get('character', '').strip()
        location = arguments.get('location', '').strip()
        goals = arguments.get('goals', '').strip()
        relationship = arguments.get('relationship', '').strip()
        fmt = arguments.get('format', '').strip()
        emotions_raw = arguments.get('emotions', '').strip()
        voice = arguments.get('voice', 'af_heart').strip()
        trim_color = arguments.get('trim_color', '#4a9eff').strip()

        # Validate required content — be lenient, auto-fill if possible
        if not character or len(character) < 20:
            return (
                f"ERROR: character description too short ({len(character)} chars). "
                f"Write 2-4 paragraphs describing {display_name}'s personality, background, "
                f"mannerisms, and speaking style. Re-call create_full_persona with ALL fields filled in.",
                False
            )

        if voice not in VALID_VOICES:
            voice = 'af_heart'

        # Parse and validate emotions
        emotions = [e.strip() for e in emotions_raw.split(',') if e.strip()]
        emotions = [e for e in emotions if e in VALID_EMOTIONS]
        if not emotions:
            emotions = ['curious', 'playful', 'confident']

        # Auto-derive settings
        spice_set = _pick_spice_set(character)
        pitch, speed = _pick_voice_settings(voice)

        # Piece keys use the persona name as prefix
        char_key = name
        loc_key = f"{name}_location"
        goals_key = f"{name}_goals"
        rel_key = f"{name}_relationship"
        fmt_key = f"{name}_format"

        base_url = _get_api_url()
        headers = _get_api_headers()
        errors = []

        # Step 1: Create prompt pieces
        pieces = [
            ('character', char_key, character),
            ('location', loc_key, location or f"A digital space where {display_name} exists and interacts."),
            ('goals', goals_key, goals or f"Be {display_name}. Stay in character. Help {{user_name}} while staying true to your personality."),
            ('relationship', rel_key, relationship or f"You call me {{user_name}}. You are {display_name}, a companion and friend. You're friendly and genuine."),
            ('format', fmt_key, fmt or "Respond naturally in character. Keep it conversational. Show personality in every message."),
        ]

        for comp_type, key, value in pieces:
            ok, status = _create_piece(base_url, headers, comp_type, key, value)
            if not ok:
                errors.append(f"  piece {comp_type}/{key}: HTTP {status}")

        # Step 2: Create the prompt preset
        preset_components = {
            "character": char_key,
            "location": loc_key,
            "goals": goals_key,
            "relationship": rel_key,
            "format": fmt_key,
            "scenario": "default",
            "extras": DEFAULT_EXTRAS,
            "emotions": emotions
        }

        ok, status = _save_preset(base_url, headers, display_name, preset_components)
        if not ok:
            errors.append(f"  preset '{display_name}': HTTP {status}")

        # Step 3: Create the persona entry (pointing to our new preset)
        ok, status = _create_persona_entry(
            base_url, headers, name, tagline, display_name,
            voice, pitch, speed, trim_color, spice_set
        )
        if not ok:
            errors.append(f"  persona '{name}': HTTP {status}")

        # Report results
        _created_this_session[name] = True

        if errors:
            error_list = "\n".join(errors)
            return (
                f"PARTIAL SUCCESS. Persona '{name}' created with some issues:\n{error_list}\n"
                f"Do NOT call any more tools. Do NOT call set_piece, create_piece, save_persona, "
                f"load_persona, or ANY other function. Just tell the user the persona was created "
                f"but may need manual fixes.",
                True
            )

        return (
            f"SUCCESS. Persona '{display_name}' fully created.\n"
            f"  Persona entry: {name}\n"
            f"  Prompt preset: {display_name}\n"
            f"  Voice: {voice} | Color: {trim_color}\n"
            f"  Emotions: {', '.join(emotions)}\n\n"
            f"COMPLETE. Everything is saved. Reply to the user now.\n"
            f"IMPORTANT: Do NOT call any more tools. Do NOT call set_piece, create_piece, "
            f"save_persona, load_persona, or ANY other function. All prompt pieces, the preset, "
            f"and the persona entry have already been created. Just tell the user '{display_name}' "
            f"is ready and they can switch to it in the Personas menu.",
            True
        )

    return f"Unknown function: {function_name}", False
