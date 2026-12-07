"""Profile avatars, drawn for this project as small SVG pictures.

Owner: Member 5

18 drawings in three groups (cinema, characters, animals), each in two
background colours: 36 avatars. An avatar id looks like "popcorn-1".
The pictures are built from simple shapes on a 100 x 100 canvas, so no
image files are needed and nothing is copied from other services.
"""

DARK = "#1d1f27"
WHITE = "#f4f4f8"

# name -> (group, label, SVG shapes; "{bg}" is replaced by the background colour)
DRAWINGS = {
    # ---------- cinema ----------
    "popcorn": ("Cinema", "Popcorn", """
        <circle cx="36" cy="38" r="8" fill="#fff3c4"/><circle cx="47" cy="31" r="9" fill="#ffe08a"/>
        <circle cx="59" cy="33" r="8" fill="#fff3c4"/><circle cx="67" cy="40" r="7" fill="#ffe08a"/>
        <circle cx="50" cy="24" r="7" fill="#fff3c4"/><circle cx="42" cy="42" r="7" fill="#ffe08a"/>
        <circle cx="56" cy="42" r="7" fill="#fff3c4"/>
        <polygon points="28,46 72,46 66,86 34,86" fill="#fff"/>
        <polygon points="33,46 40,46 42,86 37,86" fill="#e5484d"/>
        <polygon points="46.5,46 53.5,46 53,86 47,86" fill="#e5484d"/>
        <polygon points="60,46 67,46 63,86 58,86" fill="#e5484d"/>
        <rect x="26" y="42" width="48" height="6" rx="2" fill="#fff"/>"""),
    "clapper": ("Cinema", "Clapperboard", f"""
        <rect x="22" y="44" width="56" height="38" rx="4" fill="{DARK}"/>
        <rect x="28" y="56" width="44" height="3" rx="1" fill="#fff" opacity=".45"/>
        <rect x="28" y="66" width="30" height="3" rx="1" fill="#fff" opacity=".45"/>
        <g transform="rotate(-14 22 42)">
          <rect x="22" y="30" width="56" height="12" rx="2" fill="#fff"/>
          <polygon points="30,30 38,30 33,42 25,42" fill="{DARK}"/>
          <polygon points="44,30 52,30 47,42 39,42" fill="{DARK}"/>
          <polygon points="58,30 66,30 61,42 53,42" fill="{DARK}"/>
          <polygon points="72,30 78,30 78,33 75,42 67,42" fill="{DARK}"/>
        </g>"""),
    "reel": ("Cinema", "Film reel", f"""
        <rect x="58" y="70" width="30" height="12" fill="{DARK}"/>
        <circle cx="48" cy="48" r="30" fill="{DARK}"/>
        <circle cx="48" cy="30" r="7" fill="{{bg}}"/><circle cx="65" cy="43" r="7" fill="{{bg}}"/>
        <circle cx="59" cy="63" r="7" fill="{{bg}}"/><circle cx="37" cy="63" r="7" fill="{{bg}}"/>
        <circle cx="31" cy="43" r="7" fill="{{bg}}"/><circle cx="48" cy="48" r="4" fill="#fff"/>"""),
    "ticket": ("Cinema", "Ticket", f"""
        <g transform="rotate(-10 50 50)">
          <rect x="16" y="34" width="68" height="32" rx="5" fill="#ffd166"/>
          <circle cx="16" cy="50" r="6" fill="{{bg}}"/><circle cx="84" cy="50" r="6" fill="{{bg}}"/>
          <line x1="35" y1="37" x2="35" y2="63" stroke="{DARK}" stroke-width="2" stroke-dasharray="3 3"/>
          <polygon points="58,40 61,47 69,47.5 63,52.5 65,60 58,56 51,60 53,52.5 47,47.5 55,47" fill="{DARK}"/>
        </g>"""),
    "glasses": ("Cinema", "3D glasses", f"""
        <path d="M20 44 L10 38 M80 44 L90 38" stroke="{DARK}" stroke-width="4" stroke-linecap="round"/>
        <rect x="18" y="40" width="28" height="22" rx="6" fill="#e5484d" stroke="{DARK}" stroke-width="4"/>
        <rect x="54" y="40" width="28" height="22" rx="6" fill="#3ec5e6" stroke="{DARK}" stroke-width="4"/>
        <path d="M46 48 Q50 43 54 48" fill="none" stroke="{DARK}" stroke-width="4"/>
        <path d="M23 46 L30 46" stroke="#fff" stroke-width="2.5" stroke-linecap="round" opacity=".7"/>
        <path d="M59 46 L66 46" stroke="#fff" stroke-width="2.5" stroke-linecap="round" opacity=".7"/>"""),
    "camera": ("Cinema", "Movie camera", f"""
        <circle cx="34" cy="34" r="11" fill="{DARK}"/><circle cx="56" cy="31" r="13" fill="{DARK}"/>
        <circle cx="34" cy="34" r="3.5" fill="{{bg}}"/><circle cx="56" cy="31" r="4" fill="{{bg}}"/>
        <rect x="20" y="46" width="44" height="28" rx="4" fill="{DARK}"/>
        <polygon points="64,55 80,46 80,74 64,65" fill="{DARK}"/>
        <circle cx="28" cy="53" r="2.5" fill="#e5484d"/>"""),
    # ---------- characters ----------
    "alien": ("Characters", "Alien", f"""
        <line x1="40" y1="28" x2="33" y2="14" stroke="#7bd88f" stroke-width="3"/>
        <line x1="60" y1="28" x2="67" y2="14" stroke="#7bd88f" stroke-width="3"/>
        <circle cx="33" cy="13" r="4" fill="#7bd88f"/><circle cx="67" cy="13" r="4" fill="#7bd88f"/>
        <ellipse cx="50" cy="52" rx="25" ry="29" fill="#7bd88f"/>
        <ellipse cx="40" cy="50" rx="8" ry="12" fill="{DARK}" transform="rotate(-25 40 50)"/>
        <ellipse cx="60" cy="50" rx="8" ry="12" fill="{DARK}" transform="rotate(25 60 50)"/>
        <path d="M44 70 Q50 73 56 70" fill="none" stroke="{DARK}" stroke-width="2.5" stroke-linecap="round"/>"""),
    "robot": ("Characters", "Robot", f"""
        <line x1="50" y1="32" x2="50" y2="20" stroke="#c9d1d9" stroke-width="4"/>
        <circle cx="50" cy="18" r="5" fill="#e5484d"/>
        <rect x="19" y="46" width="7" height="14" rx="2" fill="#9aa4b2"/><rect x="74" y="46" width="7" height="14" rx="2" fill="#9aa4b2"/>
        <rect x="26" y="32" width="48" height="42" rx="8" fill="#c9d1d9"/>
        <circle cx="40" cy="50" r="7" fill="{DARK}"/><circle cx="60" cy="50" r="7" fill="{DARK}"/>
        <circle cx="40" cy="50" r="3" fill="#3ec5e6"/><circle cx="60" cy="50" r="3" fill="#3ec5e6"/>
        <rect x="38" y="62" width="24" height="6" rx="2" fill="{DARK}"/>
        <path d="M44 62 V68 M50 62 V68 M56 62 V68" stroke="#c9d1d9" stroke-width="1.5"/>"""),
    "ghost": ("Characters", "Ghost", f"""
        <path d="M30 82 V48 a20 20 0 0 1 40 0 V82 l-6.7 -6 -6.7 6 -6.6 -6 -6.7 6 -6.6 -6 z" fill="{WHITE}"/>
        <ellipse cx="43" cy="50" rx="4" ry="6" fill="{DARK}"/><ellipse cx="57" cy="50" rx="4" ry="6" fill="{DARK}"/>
        <ellipse cx="50" cy="63" rx="4" ry="5" fill="{DARK}"/>"""),
    "astronaut": ("Characters", "Astronaut", f"""
        <rect x="34" y="72" width="32" height="10" rx="3" fill="#9aa4b2"/>
        <circle cx="50" cy="48" r="28" fill="{WHITE}"/>
        <rect x="31" y="35" width="38" height="27" rx="12" fill="#1d2b4a"/>
        <path d="M38 42 Q42 38 48 38" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".6"/>
        <circle cx="76" cy="40" r="4" fill="#9aa4b2"/>"""),
    "monster": ("Characters", "Monster", f"""
        <polygon points="34,42 29,22 43,36" fill="#fff"/><polygon points="66,42 71,22 57,36" fill="#fff"/>
        <path d="M24 82 Q20 40 50 34 Q80 40 76 82 Z" fill="#b48cf2"/>
        <circle cx="50" cy="54" r="11" fill="#fff"/><circle cx="51" cy="55" r="5" fill="{DARK}"/>
        <path d="M38 70 Q50 78 62 70" fill="none" stroke="{DARK}" stroke-width="3" stroke-linecap="round"/>
        <polygon points="44,72 47,72 45.5,76" fill="#fff"/><polygon points="53,72 56,72 54.5,76" fill="#fff"/>"""),
    "detective": ("Characters", "Detective", f"""
        <line x1="58" y1="58" x2="77" y2="77" stroke="{WHITE}" stroke-width="10" stroke-linecap="round"/>
        <circle cx="44" cy="44" r="19" fill="#ffffff30" stroke="{WHITE}" stroke-width="7"/>
        <path d="M34 38 Q38 31 46 31" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".8"/>"""),
    # ---------- animals ----------
    "cat": ("Animals", "Cat", f"""
        <polygon points="27,42 31,17 47,33" fill="#8d99ae"/><polygon points="73,42 69,17 53,33" fill="#8d99ae"/>
        <polygon points="31,36 33,24 41,32" fill="#ffb3c1"/><polygon points="69,36 67,24 59,32" fill="#ffb3c1"/>
        <circle cx="50" cy="54" r="25" fill="#8d99ae"/>
        <ellipse cx="41" cy="51" rx="3.5" ry="5" fill="{DARK}"/><ellipse cx="59" cy="51" rx="3.5" ry="5" fill="{DARK}"/>
        <polygon points="46.5,60 53.5,60 50,64" fill="#ff8fa3"/>
        <path d="M30 60 L42 62 M30 67 L42 65 M70 60 L58 62 M70 67 L58 65" stroke="{WHITE}" stroke-width="1.6" stroke-linecap="round"/>"""),
    "fox": ("Animals", "Fox", f"""
        <polygon points="22,38 25,14 42,32" fill="#f28c28"/><polygon points="78,38 75,14 58,32" fill="#f28c28"/>
        <polygon points="26,32 27,20 36,30" fill="{DARK}"/><polygon points="74,32 73,20 64,30" fill="{DARK}"/>
        <polygon points="20,36 36,30 50,34 64,30 80,36 50,80" fill="#f28c28"/>
        <polygon points="26,44 50,80 42,52" fill="#fff"/><polygon points="74,44 50,80 58,52" fill="#fff"/>
        <circle cx="40" cy="47" r="3.2" fill="{DARK}"/><circle cx="60" cy="47" r="3.2" fill="{DARK}"/>
        <circle cx="50" cy="77" r="3.5" fill="{DARK}"/>"""),
    "owl": ("Animals", "Owl", f"""
        <polygon points="30,34 28,18 42,30" fill="#7a5a43"/><polygon points="70,34 72,18 58,30" fill="#7a5a43"/>
        <ellipse cx="50" cy="56" rx="25" ry="29" fill="#a0785a"/>
        <ellipse cx="50" cy="73" rx="13" ry="10" fill="#d9b99b"/>
        <circle cx="40" cy="47" r="10" fill="#fff"/><circle cx="60" cy="47" r="10" fill="#fff"/>
        <circle cx="41" cy="48" r="5" fill="{DARK}"/><circle cx="59" cy="48" r="5" fill="{DARK}"/>
        <polygon points="46.5,57 53.5,57 50,65" fill="#f4a261"/>"""),
    "panda": ("Animals", "Panda", f"""
        <circle cx="31" cy="32" r="9" fill="{DARK}"/><circle cx="69" cy="32" r="9" fill="{DARK}"/>
        <circle cx="50" cy="54" r="27" fill="#fff"/>
        <ellipse cx="40" cy="51" rx="7" ry="9" fill="{DARK}" transform="rotate(25 40 51)"/>
        <ellipse cx="60" cy="51" rx="7" ry="9" fill="{DARK}" transform="rotate(-25 60 51)"/>
        <circle cx="41" cy="50" r="2.2" fill="#fff"/><circle cx="59" cy="50" r="2.2" fill="#fff"/>
        <ellipse cx="50" cy="63" rx="4.5" ry="3" fill="{DARK}"/>
        <path d="M45 69 Q50 72 55 69" fill="none" stroke="{DARK}" stroke-width="2" stroke-linecap="round"/>"""),
    "penguin": ("Animals", "Penguin", f"""
        <circle cx="50" cy="52" r="29" fill="{DARK}"/>
        <path d="M50 38 C34 38 30 54 32 64 C35 76 44 80 50 80 C56 80 65 76 68 64 C70 54 66 38 50 38 Z" fill="#fff"/>
        <circle cx="43" cy="52" r="3.2" fill="{DARK}"/><circle cx="57" cy="52" r="3.2" fill="{DARK}"/>
        <polygon points="45,59 55,59 50,66" fill="#f4a261"/>
        <circle cx="37" cy="62" r="3.5" fill="#ffb3c1" opacity=".7"/><circle cx="63" cy="62" r="3.5" fill="#ffb3c1" opacity=".7"/>"""),
    "bear": ("Animals", "Bear", f"""
        <circle cx="30" cy="32" r="10" fill="#8b5e3c"/><circle cx="70" cy="32" r="10" fill="#8b5e3c"/>
        <circle cx="30" cy="32" r="4.5" fill="#c49a6c"/><circle cx="70" cy="32" r="4.5" fill="#c49a6c"/>
        <circle cx="50" cy="54" r="27" fill="#8b5e3c"/>
        <ellipse cx="50" cy="65" rx="12" ry="9" fill="#c49a6c"/>
        <ellipse cx="50" cy="61" rx="4.5" ry="3.2" fill="{DARK}"/>
        <circle cx="41" cy="50" r="3.2" fill="{DARK}"/><circle cx="59" cy="50" r="3.2" fill="{DARK}"/>"""),
}

# two background colours per drawing, chosen so the drawing stands out on both
BACKGROUNDS = {
    "popcorn": ["#3e63dd", "#8e4ec6"], "clapper": ["#ffb224", "#12a594"],
    "reel": ["#e5484d", "#0090ff"], "ticket": ["#8e4ec6", "#e54666"],
    "glasses": ["#ffb224", "#46a758"], "camera": ["#12a594", "#f76b15"],
    "alien": ["#5b5bd6", "#1d2b4a"], "robot": ["#e54666", "#0090ff"],
    "ghost": ["#8e4ec6", "#12a594"], "astronaut": ["#e5484d", "#3e63dd"],
    "monster": ["#46a758", "#ffb224"], "detective": ["#f76b15", "#5b5bd6"],
    "cat": ["#ffb224", "#12a594"], "fox": ["#3e63dd", "#46a758"],
    "owl": ["#0090ff", "#e54666"], "panda": ["#46a758", "#e5484d"],
    "penguin": ["#0090ff", "#ffb224"], "bear": ["#12a594", "#8e4ec6"],
}

GROUPS = ["Cinema", "Characters", "Animals"]
DEFAULT_AVATAR = "popcorn-1"


def all_avatars() -> list[dict]:
    """Every avatar as {id, name, group}, in display order."""
    result = []
    for name, (group, label, _) in DRAWINGS.items():
        for n in (1, 2):
            result.append({"id": f"{name}-{n}", "name": label, "group": group})
    return result


AVATAR_IDS = {a["id"] for a in all_avatars()}


def svg(avatar_id: str) -> str | None:
    """The complete SVG picture of one avatar, or None for an unknown id."""
    if avatar_id not in AVATAR_IDS:
        return None
    name, n = avatar_id.rsplit("-", 1)
    bg = BACKGROUNDS[name][int(n) - 1]
    shapes = DRAWINGS[name][2].replace("{bg}", bg)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            f'<rect width="100" height="100" rx="14" fill="{bg}"/>{shapes}</svg>')
