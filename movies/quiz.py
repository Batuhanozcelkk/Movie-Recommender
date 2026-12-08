"""The 25-question taste quiz and how answers turn into a taste profile.

Owner: Member 3

Every answer has "effects":
  genres  - points added to IMDb genres ("Comedy": 2)
  traits  - points for viewer traits (dark, light, complex, pace, heart,
            truth, visual, humor, hidden), used to pick the viewer type
  set     - a preference that is simply stored (kind, era, popularity...)
  avoid   - genres the viewer does not want to see at all
Scale questions (1-5) have effects for the low end and the high end; the
further the answer is from the middle, the stronger they count.
"""

from collections import defaultdict

QUESTIONS = [
    {"id": "mood", "type": "cards", "text": "It's Friday night and you're tired. What do you put on?", "options": [
        {"label": "Something light and funny", "icon": "😄", "genres": {"Comedy": 3}, "traits": {"light": 2, "humor": 1}},
        {"label": "A tense thriller", "icon": "😰", "genres": {"Thriller": 3, "Crime": 1}, "traits": {"dark": 1, "pace": 1}},
        {"label": "A moving drama", "icon": "🥲", "genres": {"Drama": 3, "Romance": 1}, "traits": {"heart": 2}},
        {"label": "Big action", "icon": "💥", "genres": {"Action": 3, "Adventure": 1}, "traits": {"pace": 2}},
    ]},
    {"id": "kind", "type": "cards", "text": "Movies or series?", "options": [
        {"label": "Movies", "icon": "🎬", "set": {"kind": "movie"}},
        {"label": "Series", "icon": "📺", "set": {"kind": "series"}},
        {"label": "Both", "icon": "🍿", "set": {"kind": None}},
    ]},
    {"id": "length", "type": "cards", "text": "When you start a series, which kind do you prefer?", "options": [
        {"label": "A miniseries I can finish in a weekend", "icon": "⏱️", "set": {"series_length": "mini"}},
        {"label": "A long series with many seasons", "icon": "📚", "set": {"series_length": "long"}},
        {"label": "Doesn't matter", "icon": "🤷", "set": {"series_length": None}},
    ]},
    {"id": "pace", "type": "scale", "text": "What pace do you enjoy?",
     "low": {"label": "Slow and atmospheric", "genres": {"Drama": 2, "Mystery": 1}, "traits": {"heart": 1}},
     "high": {"label": "Fast and full of action", "genres": {"Action": 2, "Adventure": 1, "Thriller": 1}, "traits": {"pace": 2}}},
    {"id": "complexity", "type": "cards", "text": "How much do you like to think while watching?", "options": [
        {"label": "Mind-bending stories that make me think", "icon": "🧠", "genres": {"Mystery": 2, "Sci-Fi": 2}, "traits": {"complex": 3}},
        {"label": "Somewhere in between", "icon": "⚖️", "traits": {"complex": 1}},
        {"label": "A good story that's easy to follow", "icon": "🛋️", "genres": {"Comedy": 1, "Adventure": 1}, "traits": {"light": 1}},
    ]},
    {"id": "tone", "type": "scale", "text": "Which tone do you prefer?",
     "low": {"label": "Dark and realistic", "genres": {"Crime": 2, "Thriller": 1, "Horror": 1}, "traits": {"dark": 3}},
     "high": {"label": "Warm and hopeful", "genres": {"Family": 2, "Comedy": 1, "Romance": 1, "Animation": 1}, "traits": {"light": 3}}},
    {"id": "era", "type": "cards", "text": "Which era do you like best?", "options": [
        {"label": "Old classics", "icon": "🎞️", "set": {"era": "classic"}},
        {"label": "2000s and 2010s", "icon": "📀", "set": {"era": "modern"}},
        {"label": "Fresh releases", "icon": "✨", "set": {"era": "recent"}},
        {"label": "Any era", "icon": "🕰️", "set": {"era": None}},
    ]},
    {"id": "popularity", "type": "cards", "text": "What do you like to discover?", "options": [
        {"label": "What everyone is talking about", "icon": "🔥", "set": {"popularity": "mainstream"}},
        {"label": "A mix of both", "icon": "🎲", "set": {"popularity": "balanced"}},
        {"label": "Hidden gems nobody knows", "icon": "💎", "set": {"popularity": "hidden"}, "traits": {"hidden": 4}},
    ]},
    {"id": "ending", "type": "cards", "text": "What kind of ending do you love most?", "options": [
        {"label": "A twist I never saw coming", "icon": "🌀", "genres": {"Mystery": 2, "Thriller": 2}, "traits": {"complex": 1}},
        {"label": "A happy ending", "icon": "🌈", "genres": {"Romance": 1, "Comedy": 1, "Family": 1}, "traits": {"light": 2}},
        {"label": "An open ending that stays with me", "icon": "🌌", "genres": {"Drama": 2, "Sci-Fi": 1}, "traits": {"complex": 2}},
    ]},
    {"id": "intensity", "type": "scale", "text": "How much violence and horror can you take?",
     "low": {"label": "Keep it gentle", "genres": {"Family": 1}},
     "high": {"label": "Bring it on", "genres": {"Horror": 3, "Thriller": 1, "War": 1, "Crime": 1}, "traits": {"dark": 1, "pace": 1}}},
    {"id": "true", "type": "cards", "text": "Do stories based on real events interest you?", "options": [
        {"label": "Yes, I love true stories", "icon": "📰", "genres": {"Biography": 3, "History": 2, "Documentary": 1}, "traits": {"truth": 3}},
        {"label": "Sometimes", "icon": "🙂", "genres": {"Biography": 1}, "traits": {"truth": 1}},
        {"label": "I prefer pure fiction", "icon": "🐉", "genres": {"Fantasy": 1, "Sci-Fi": 1}, "traits": {"visual": 1}},
    ]},
    {"id": "runtime", "type": "cards", "text": "How long should a movie be?", "options": [
        {"label": "Under 100 minutes", "icon": "⚡", "set": {"runtime": "short"}},
        {"label": "Around two hours", "icon": "🕑", "set": {"runtime": "medium"}},
        {"label": "Epic: 2.5 hours or more", "icon": "🏔️", "set": {"runtime": "long"}, "traits": {"visual": 1}},
    ]},
    {"id": "draw", "type": "cards", "text": "What pulls you into a story most?", "options": [
        {"label": "The plot", "icon": "🧩", "genres": {"Mystery": 2, "Thriller": 1}, "traits": {"complex": 1}},
        {"label": "The characters", "icon": "🎭", "genres": {"Drama": 2, "Crime": 1}, "traits": {"heart": 2}},
        {"label": "The visuals and the world", "icon": "🪐", "genres": {"Sci-Fi": 2, "Fantasy": 2, "Adventure": 1}, "traits": {"visual": 3}},
        {"label": "The humour", "icon": "😂", "genres": {"Comedy": 3}, "traits": {"humor": 3}},
    ]},
    {"id": "animation", "type": "cards", "text": "Do you watch animation?", "options": [
        {"label": "Yes, I love it", "icon": "🎨", "genres": {"Animation": 3}, "traits": {"visual": 1}},
        {"label": "Now and then", "icon": "👌", "genres": {"Animation": 1}},
        {"label": "Not really", "icon": "🙅", "avoid": ["Animation"]},
    ]},
    {"id": "company", "type": "cards", "text": "Who do you usually watch with?", "options": [
        {"label": "On my own", "icon": "🎧", "genres": {"Drama": 1, "Mystery": 1, "Thriller": 1}},
        {"label": "With friends", "icon": "🍕", "genres": {"Comedy": 1, "Action": 1, "Horror": 1}, "traits": {"humor": 1}},
        {"label": "With family", "icon": "🏠", "genres": {"Family": 2, "Animation": 1, "Adventure": 1}, "traits": {"light": 1}},
        {"label": "With my partner", "icon": "💞", "genres": {"Romance": 2, "Comedy": 1}, "traits": {"heart": 1}},
    ]},
    {"id": "setting", "type": "cards", "text": "Where would you most like a story to take you?", "options": [
        {"label": "Space or the far future", "icon": "🚀", "genres": {"Sci-Fi": 3, "Adventure": 1}, "traits": {"visual": 1, "complex": 1}},
        {"label": "The dark streets of a big city", "icon": "🌃", "genres": {"Crime": 3, "Thriller": 1}, "traits": {"dark": 2}},
        {"label": "A quiet small town", "icon": "🏡", "genres": {"Drama": 2, "Mystery": 1}, "traits": {"heart": 1}},
        {"label": "A world of magic", "icon": "🪄", "genres": {"Fantasy": 3, "Adventure": 1}, "traits": {"visual": 2}},
        {"label": "Centuries ago", "icon": "🏰", "genres": {"History": 2, "War": 1, "Biography": 1}, "traits": {"truth": 2}},
    ]},
    {"id": "hero", "type": "cards", "text": "Which main character do you root for?", "options": [
        {"label": "The underdog who never gives up", "icon": "🥊", "genres": {"Sport": 2, "Drama": 1}, "traits": {"heart": 2}},
        {"label": "The anti-hero with a dark side", "icon": "🕶️", "genres": {"Crime": 2, "Thriller": 1}, "traits": {"dark": 2}},
        {"label": "The genius who solves everything", "icon": "🧠", "genres": {"Mystery": 2, "Biography": 1}, "traits": {"complex": 2}},
        {"label": "An ordinary person in a crazy situation", "icon": "🙃", "genres": {"Comedy": 2, "Adventure": 1}, "traits": {"humor": 1, "light": 1}},
    ]},
    {"id": "humour", "type": "cards", "text": "What kind of humour makes you laugh?", "options": [
        {"label": "Dark and dry", "icon": "🖤", "genres": {"Comedy": 1, "Crime": 1}, "traits": {"dark": 1, "humor": 2}},
        {"label": "Silly and over the top", "icon": "🤪", "genres": {"Comedy": 2, "Family": 1}, "traits": {"humor": 2, "light": 1}},
        {"label": "Clever, witty dialogue", "icon": "💬", "genres": {"Comedy": 2, "Drama": 1}, "traits": {"humor": 2}},
        {"label": "I'm not here to laugh", "icon": "😐", "genres": {"Drama": 1, "Thriller": 1}},
    ]},
    {"id": "romance", "type": "scale", "text": "How much romance do you want in a story?",
     "low": {"label": "None, thanks", "genres": {"Thriller": 1, "Action": 1}},
     "high": {"label": "Love stories all the way", "genres": {"Romance": 4, "Drama": 1}, "traits": {"heart": 2}}},
    {"id": "fantasy", "type": "scale", "text": "Dragons, magic and made-up worlds?",
     "low": {"label": "Keep it realistic", "genres": {"Drama": 1, "Crime": 1, "Biography": 1}, "traits": {"truth": 1}},
     "high": {"label": "The more magic the better", "genres": {"Fantasy": 4, "Adventure": 1, "Animation": 1}, "traits": {"visual": 2}}},
    {"id": "war", "type": "cards", "text": "How about war stories and big historical epics?", "options": [
        {"label": "Yes, I love them", "icon": "⚔️", "genres": {"War": 3, "History": 2}, "traits": {"truth": 1}},
        {"label": "Only if they're really good", "icon": "🤔", "genres": {"War": 1}},
        {"label": "Not for me", "icon": "🕊️", "avoid": ["War"]},
    ]},
    {"id": "sport", "type": "cards", "text": "Do you enjoy sports stories?", "options": [
        {"label": "Yes, the more the better", "icon": "🏆", "genres": {"Sport": 4}, "traits": {"heart": 1}},
        {"label": "Sometimes", "icon": "⚽", "genres": {"Sport": 1}},
        {"label": "Not really", "icon": "🙅", "avoid": ["Sport"]},
    ]},
    {"id": "music", "type": "cards", "text": "Musicals and stories about musicians?", "options": [
        {"label": "Love them", "icon": "🎤", "genres": {"Music": 3, "Musical": 3}, "traits": {"heart": 1}},
        {"label": "Films about music, yes. People singing, no", "icon": "🎸", "genres": {"Music": 2}, "avoid": ["Musical"]},
        {"label": "Not my thing", "icon": "🔇", "avoid": ["Musical", "Music"]},
    ]},
    {"id": "documentary", "type": "cards", "text": "Do you watch documentaries?", "options": [
        {"label": "Yes, often", "icon": "🎥", "genres": {"Documentary": 4}, "traits": {"truth": 2}},
        {"label": "Once in a while", "icon": "📖", "genres": {"Documentary": 1}},
        {"label": "Never", "icon": "🚫", "avoid": ["Documentary"]},
    ]},
    {"id": "quality", "type": "cards", "text": "How picky are you?", "options": [
        {"label": "Only the highest rated, please", "icon": "⭐", "set": {"min_rating": 7.5}},
        {"label": "A solid rating is enough", "icon": "👍", "set": {"min_rating": 6.5}},
        {"label": "I'll watch anything that sounds fun", "icon": "🎉", "set": {"min_rating": None}, "traits": {"hidden": 1}},
    ]},
]

SCALE_STEPS = 5
GENRE_PICK_POINTS = 3
MIN_GENRES = 5          # at least this many genres; no upper limit
MIN_FAVORITES = 5       # at least this many favourite titles; no upper limit

VIEWER_TYPES = [
    {"id": "mind-bender", "name": "The Mind-Bender", "traits": {"complex": 2}, "genres": ["Sci-Fi", "Mystery"],
     "text": "You love stories that play with your head: puzzles, twists and ideas you keep thinking about long after the credits."},
    {"id": "dark-detective", "name": "The Dark Detective", "traits": {"dark": 2}, "genres": ["Crime", "Thriller"],
     "text": "You are drawn to the shadows: crime, tension and morally grey characters, told without sugar-coating."},
    {"id": "comfort-watcher", "name": "The Comfort Watcher", "traits": {"light": 2}, "genres": ["Comedy", "Family", "Romance"],
     "text": "For you, a good watch is a warm blanket: feel-good stories, kind characters and a smile at the end."},
    {"id": "thrill-seeker", "name": "The Thrill Seeker", "traits": {"pace": 2}, "genres": ["Action", "Horror"],
     "text": "You want your heart rate up: chases, fights, scares and no time to check your phone."},
    {"id": "dreamer", "name": "The Dreamer", "traits": {"visual": 2}, "genres": ["Fantasy", "Animation", "Adventure"],
     "text": "You watch to be taken somewhere else: big worlds, stunning visuals and a sense of wonder."},
    {"id": "heart-follower", "name": "The Heart Follower", "traits": {"heart": 2}, "genres": ["Drama", "Romance"],
     "text": "Characters come first for you: relationships, emotions and stories that make you feel something real."},
    {"id": "history-buff", "name": "The History Buff", "traits": {"truth": 2}, "genres": ["Biography", "History"],
     "text": "Real life is the best script for you: true stories, real people and moments that changed the world."},
    {"id": "laugh-chaser", "name": "The Laugh Chaser", "traits": {"humor": 2}, "genres": ["Comedy"],
     "text": "Life is better with laughter: sharp jokes, silly situations and characters you would love to hang out with."},
    {"id": "gem-hunter", "name": "The Hidden-Gem Hunter", "traits": {"hidden": 2}, "genres": [],
     "text": "You skip the hype and dig for treasure: great films and series that most people have never heard of."},
]
VIEWER_TYPE_BY_ID = {t["id"]: t for t in VIEWER_TYPES}


def option_effects(question: dict, answer) -> list[tuple[dict, float]]:
    """The effects an answer has, each with its strength (1.0 = full)."""
    if question["type"] == "scale":
        value = int(answer)
        middle = (SCALE_STEPS + 1) / 2
        strength = (value - middle) / (middle - 1)           # -1 ... +1
        if strength == 0:
            return []
        side = question["high"] if strength > 0 else question["low"]
        return [(side, abs(strength))]
    return [(question["options"][int(answer)], 1.0)]


def valid_answer(question: dict, answer) -> bool:
    try:
        value = int(answer)
    except (TypeError, ValueError):
        return False
    if question["type"] == "scale":
        return 1 <= value <= SCALE_STEPS
    return 0 <= value < len(question["options"])


def build_taste(answers: dict, picked_genres: list[str]) -> dict:
    """Turn quiz answers (question id -> answer) and picked genres into a taste profile."""
    genres = defaultdict(float)
    traits = defaultdict(float)
    prefs = {"kind": None, "series_length": None, "era": None, "popularity": "balanced", "runtime": None,
             "min_rating": None}
    avoid = set()

    for question in QUESTIONS:
        if question["id"] not in answers:
            continue
        for effects, strength in option_effects(question, answers[question["id"]]):
            for genre, points in effects.get("genres", {}).items():
                genres[genre] += points * strength
            for trait, points in effects.get("traits", {}).items():
                traits[trait] += points * strength
            prefs.update(effects.get("set", {}))
            avoid.update(effects.get("avoid", []))

    intensity = int(answers.get("intensity", 3))
    if intensity == 1:
        avoid.update(["Horror", "War"])
    elif intensity == 2:
        avoid.add("Horror")

    for genre in picked_genres:
        genres[genre] += GENRE_PICK_POINTS
        avoid.discard(genre)          # a genre picked by hand is never hidden

    return {"genres": dict(genres), "traits": dict(traits), "prefs": prefs, "avoid": sorted(avoid)}


def viewer_type(taste: dict) -> dict:
    """The viewer type that fits the taste profile best."""
    traits, genres = taste["traits"], taste["genres"]

    def score(t):
        return (sum(w * traits.get(trait, 0) for trait, w in t["traits"].items())
                + sum(genres.get(g, 0) for g in t["genres"]) / max(len(t["genres"]), 1))
    return max(VIEWER_TYPES, key=score)
