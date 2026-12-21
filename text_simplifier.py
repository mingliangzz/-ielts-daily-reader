# -*- coding: utf-8 -*-
"""
Article Difficulty Adaptation Engine (AI LLM + Built-in Hybrid Simplifier).
Supports 4 reading levels:
  - original   : 原文原版 (Band 7.5-8.5)
  - ielts65    : 雅思 6.5 进阶 (B2, clear academic)
  - highschool : 高中英语 (B1, accessible everyday academic)
  - junior     : 初中英语 (A2, simple words & short clear sentences)

Layer 1: Uses Cloud LLM if env var is configured (GEMINI_API_KEY / DEEPSEEK_API_KEY / GROQ_API_KEY / OPENAI_API_KEY / AI_API_KEY).
Layer 2: Built-in high-precision Lexical + Syntactic Simplifier (zero external key needed, always works instantly!).
"""

import hashlib
import json
import os
import re
import requests

from ielts_nlp import DATA_DIR, analyze_article

ADAPT_CACHE_PATH = os.path.join(DATA_DIR, "adapt_cache.json")

LEVEL_META = {
    "original": {"label": "原版", "badge": "原文原版", "cefr": "C1-C2"},
    "ielts65": {"label": "雅思6.5", "badge": "雅思 6.5 难度", "cefr": "B2"},
    "highschool": {"label": "高中", "badge": "高中英语难度", "cefr": "B1"},
    "junior": {"label": "初中", "badge": "初中英语难度", "cefr": "A2"},
}

# ===== LEXICAL SIMPLIFICATION MAPS =====
# Tier 1: C2/C1 rare academic -> B2 clear English (used in ielts65, highschool, junior)
C2_TO_B2 = {
    "exacerbate": "worsen", "exacerbated": "worsened", "exacerbating": "worsening",
    "mitigate": "reduce", "mitigated": "reduced", "mitigating": "reducing",
    "alleviate": "ease", "alleviated": "eased", "alleviating": "easing",
    "ameliorate": "improve", "ameliorated": "improved",
    "ubiquitous": "widespread", "pervasive": "widespread", "omnipresent": "everywhere",
    "detrimental": "harmful", "deleterious": "harmful", "injurious": "harmful",
    "corroborate": "confirm", "corroborated": "confirmed", "substantiate": "prove",
    "counterintuitive": "unexpected", "unprecedented": "never seen before",
    "prohibitive": "very expensive", "exorbitant": "very expensive",
    "scrutinize": "examine closely", "scrutinized": "examined closely",
    "proliferate": "grow rapidly", "proliferated": "grew rapidly", "proliferating": "growing rapidly",
    "dwindle": "shrink", "dwindled": "shrank", "dwindling": "shrinking",
    "plummet": "drop sharply", "plummeted": "dropped sharply", "plummeting": "dropping sharply",
    "skyrocket": "rise sharply", "skyrocketed": "rose sharply",
    "discrepancy": "difference", "discrepancies": "differences",
    "repercussion": "consequence", "repercussions": "consequences",
    "aftermath": "result", "catalyst": "trigger",
    "ephemeral": "short-lived", "transient": "temporary",
    "indispensable": "essential", "paramount": "most important", "pivotal": "key",
    "negligible": "very small", "minuscule": "tiny", "colossal": "huge", "mammoth": "huge",
    "predominantly": "mainly", "exclusively": "only", "solely": "only", "invariably": "always",
    "subsequent": "later", "subsequently": "later", "preceding": "earlier",
    "contemporary": "modern", "obsolete": "outdated", "antiquated": "old-fashioned",
    "conventional": "traditional", "orthodox": "traditional",
    "ambiguous": "unclear", "obscure": "unclear", "conspicuous": "obvious",
    "clandestine": "secret", "covert": "hidden", "latent": "hidden",
    "skeptical": "doubtful", "dubious": "doubtful", "contentious": "controversial",
    "precarious": "unstable", "volatile": "unstable", "erratic": "unpredictable",
    "resilient": "strong", "robust": "strong", "viable": "workable", "feasible": "possible",
    "lucrative": "profitable", "affluent": "wealthy", "impoverished": "very poor",
    "indigenous": "native", "endemic": "local", "exotic": "foreign",
    "deplete": "use up", "depleted": "used up", "depleting": "using up",
    "eradicate": "wipe out", "eradicated": "wiped out", "obliterate": "destroy",
    "stifle": "hold back", "impede": "slow down", "hinder": "block", "thwart": "block",
    "facilitate": "help", "facilitated": "helped", "facilitating": "helping",
    "disseminate": "spread", "disseminated": "spread",
    "relinquish": "give up", "forsake": "give up", "abstain": "stay away",
    "notwithstanding": "despite", "albeit": "although", "whereas": "while",
    "nonetheless": "however", "nevertheless": "however", "consequently": "therefore",
    "furthermore": "also", "moreover": "also", "thereby": "so",
    "inextricably": "closely", "exponentially": "very fast", "precipitously": "sharply",
    "paradigm": "model", "trajectory": "path", "enigma": "mystery",
    "conundrum": "puzzle", "dichotomy": "split", "plethora": "large number",
    "dearth": "shortage", "scarcity": "shortage", "myriad": "countless",
}

# Tier 2: B2 academic -> B1 high school English (added for highschool & junior)
B2_TO_B1 = {
    "dramatically": "greatly", "significantly": "greatly", "substantially": "greatly",
    "considerably": "greatly", "remarkably": "very", "astonishingly": "surprisingly",
    "approximately": "about", "virtually": "almost", "essentially": "mainly",
    "fundamentally": "basically", "ultimately": "finally", "eventually": "finally",
    "initially": "at first", "previously": "before", "simultaneously": "at the same time",
    "frequently": "often", "occasionally": "sometimes", "rarely": "seldom",
    "inexpensive": "cheap", "costly": "expensive", "affordable": "cheap enough",
    "combat": "fight", "combating": "fighting", "tackle": "handle", "tackling": "handling",
    "suppress": "hold down", "suppressed": "held down", "suppressing": "holding down",
    "impair": "harm", "impaired": "harmed", "impairing": "harming",
    "undermine": "weaken", "undermined": "weakened", "undermining": "weakening",
    "deteriorate": "get worse", "deteriorated": "got worse", "deteriorating": "getting worse",
    "accelerate": "speed up", "accelerated": "sped up", "accelerating": "speeding up",
    "accumulate": "build up", "accumulated": "built up", "accumulating": "building up",
    "demonstrate": "show", "demonstrated": "showed", "demonstrating": "showing",
    "indicate": "show", "indicated": "showed", "indicating": "showing",
    "reveal": "show", "revealed": "showed", "revealing": "showing",
    "investigate": "study", "investigated": "studied", "investigating": "studying",
    "examine": "check", "examined": "checked", "examining": "checking",
    "evaluate": "judge", "evaluated": "judged", "assess": "judge", "assessed": "judged",
    "anticipate": "expect", "anticipated": "expected", "predict": "forecast",
    "comprehend": "understand", "perceive": "see", "recognize": "notice", "recognized": "noticed",
    "acknowledge": "admit", "acknowledged": "admitted", "contend": "argue", "assert": "state",
    "utilize": "use", "utilized": "used", "utilizing": "using", "employ": "use",
    "implement": "carry out", "implemented": "carried out", "establish": "set up", "established": "set up",
    "obtain": "get", "obtained": "got", "acquire": "get", "acquired": "got",
    "retain": "keep", "retained": "kept", "preserve": "protect", "conserve": "save",
    "consume": "use", "consumed": "used", "consumption": "use",
    "eliminate": "remove", "eliminated": "removed", "abolish": "end",
    "disrupt": "upset", "disrupted": "upset", "disrupting": "upsetting",
    "contaminate": "pollute", "contaminated": "polluted",
    "relocate": "move", "relocated": "moved", "migrate": "move", "migrated": "moved",
    "exceed": "pass", "exceeded": "passed", "surpass": "beat", "outnumber": "be more than",
    "coincide": "happen together", "persist": "continue", "persisted": "continued",
    "resemble": "look like", "resembled": "looked like",
    "sufficient": "enough", "adequate": "enough", "abundant": "plenty of", "scarce": "rare",
    "substantial": "large", "enormous": "huge", "immense": "huge", "vast": "huge",
    "fragile": "weak", "vulnerable": "easily hurt", "susceptible": "easily affected",
    "inevitable": "certain", "definitive": "final", "conclusive": "clear",
    "sophisticated": "advanced", "intricate": "complex", "elaborate": "detailed",
    "artificial": "man-made", "synthetic": "man-made", "authentic": "real",
    "diverse": "varied", "distinct": "clear", "distinctive": "special", "unique": "one-of-a-kind",
    "beneficial": "helpful", "adverse": "bad", "hazardous": "dangerous", "lethal": "deadly",
    "chronic": "long-term", "acute": "sharp", "progressive": "step-by-step",
    "cognitive": "thinking", "neurological": "brain", "psychological": "mental",
    "biological": "living", "ecological": "natural", "archaeological": "ancient",
    "behavioral": "behavior", "dietary": "food", "nutritional": "food",
    "disorder": "illness", "ailment": "illness", "pathology": "disease",
    "inflammation": "swelling", "compound": "substance", "compounds": "substances",
    "supplement": "nutrient", "supplements": "nutrients",
    "hypothesis": "idea", "consensus": "agreement", "phenomenon": "event", "phenomena": "events",
    "mechanism": "way it works", "mechanisms": "ways it works",
    "infrastructure": "basic facilities", "innovation": "new idea", "innovations": "new ideas",
    "obstacle": "problem", "obstacles": "problems", "drawback": "downside", "drawbacks": "downsides",
    "incentive": "reward", "incentives": "rewards", "expenditure": "spending", "revenue": "income",
    "inhabitant": "resident", "inhabitants": "residents", "offspring": "young",
    "predator": "hunter", "predators": "hunters", "habitat": "natural home",
    "excavate": "dig up", "excavated": "dug up", "artifact": "old object", "artifacts": "old objects",
    "decipher": "read", "civilization": "ancient society",
    "despite": "even with", "however": "but", "therefore": "so", "thus": "so", "hence": "so",
    "although": "even though", "regarding": "about", "concerning": "about",
}

# Tier 3: B1 -> A2 Junior High English (super simple everyday words!)
B1_TO_A2 = {
    "researchers": "scientists", "researcher": "scientist",
    "available": "easy to get", "surprisingly": "very",
    "processes": "changes", "process": "change",
    "naturally": "in nature", "occurring": "found",
    "toxic": "harmful", "performance": "work",
    "gradually": "slowly", "advances": "gets worse", "advance": "move forward",
    "decade": "10 years", "decades": "many years", "century": "100 years", "centuries": "hundreds of years",
    "millennium": "1,000 years", "millennia": "thousands of years",
    "worldwide": "around the world", "global": "world", "international": "world",
    "environment": "nature", "environmental": "nature", "ecosystem": "nature",
    "climate": "weather", "emissions": "waste gas", "emission": "waste gas",
    "biodiversity": "many kinds of life", "extinction": "dying out", "extinct": "died out",
    "species": "animals or plants", "organism": "living thing", "organisms": "living things",
    "evolution": "slow change over time", "evolutionary": "long-term",
    "genetic": "body-code", "genes": "body codes", "gene": "body code",
    "clinical": "medical", "therapy": "care", "treatment": "care", "treatments": "care",
    "symptoms": "signs", "symptom": "sign", "immune": "body defense",
    "participants": "people in the test", "participant": "person in the test",
    "experiment": "test", "experiments": "tests", "evidence": "proof", "findings": "results",
    "analysis": "study", "analyze": "study", "analyzed": "studied",
    "significant": "big", "essential": "very important", "crucial": "very important", "vital": "very important",
    "fundamental": "basic", "primary": "main", "principal": "main", "dominant": "main",
    "numerous": "many", "various": "many kinds of", "multiple": "many", "several": "a few",
    "massive": "very big", "enormous": "very big", "tremendous": "very big",
    "minimal": "very small", "slight": "small", "moderate": "medium",
    "complex": "hard", "complicated": "hard", "challenging": "hard", "difficult": "hard",
    "obvious": "clear", "apparent": "clear", "evident": "clear", "accurate": "right", "precise": "exact",
    "reliable": "trustworthy", "effective": "useful", "efficient": "fast and good",
    "traditional": "old-style", "contemporary": "modern", "ancient": "very old", "prehistoric": "very old",
    "urban": "city", "rural": "countryside", "domestic": "home", "foreign": "other-country",
    "financial": "money", "economic": "money", "commercial": "business",
    "consumers": "buyers", "consumer": "buyer", "employees": "workers", "employee": "worker",
    "productivity": "work speed", "recession": "hard money times", "subsidy": "money help",
    "architecture": "building design", "congestion": "traffic jams", "pedestrian": "walker",
    "autonomous": "self-driving", "automated": "machine-run", "automation": "machine work",
    "algorithm": "computer rule", "algorithms": "computer rules",
    "agriculture": "farming", "agricultural": "farming", "cultivate": "grow", "livestock": "farm animals",
    "marine": "sea", "aquatic": "water", "fertile": "rich", "drought": "long dry time",
    "strategy": "plan", "strategies": "plans", "approach": "way", "method": "way", "technique": "way",
    "objective": "goal", "consequence": "result", "consequences": "results", "outcome": "result",
    "factor": "reason", "factors": "reasons", "feature": "part", "features": "parts",
    "characteristic": "special part", "characteristics": "special parts",
    "proportion": "part", "majority": "most", "minority": "a small part",
    "tendency": "habit", "perspective": "view", "opinion": "view", "attitude": "feeling",
    "alternative": "other choice", "alternatives": "other choices",
    "capacity": "power", "potential": "possible power", "ability": "power",
    "promote": "help", "encourages": "helps", "encourage": "help",
    "maintain": "keep", "maintained": "kept", "sustain": "keep going", "sustained": "kept going",
    "transform": "change", "transformed": "changed", "modify": "change", "modified": "changed",
    "alter": "change", "altered": "changed", "adjust": "change", "adjusted": "changed",
    "expand": "grow", "expanded": "grew", "decline": "drop", "declined": "dropped",
    "decrease": "go down", "decreased": "went down", "increase": "go up", "increased": "went up",
    "prevent": "stop", "prevented": "stopped", "restrict": "limit", "prohibit": "ban",
    "survive": "stay alive", "survived": "stayed alive", "adapt": "get used to", "adapted": "got used to",
    "encounter": "meet", "encountered": "met", "abandon": "give up", "abandoned": "gave up",
    "ignore": "pay no mind to", "ignored": "paid no mind to", "overlook": "miss", "overlooked": "missed",
    "estimate": "guess", "estimated": "guessed", "assume": "think", "assumed": "thought",
    "conclude": "decide", "concluded": "decided", "confirm": "make sure", "confirmed": "made sure",
    "specifically": "in detail", "particularly": "especially", "generally": "usually",
    "typically": "usually", "consistently": "always", "constantly": "all the time",
    "immediately": "right away", "rapidly": "fast", "swiftly": "fast", "abruptly": "suddenly",
}

PHRASE_SIMPLIFY = {
    "ielts65": [
        (r"\bin spite of the fact that\b", "although"),
        (r"\bowing to the fact that\b", "because"),
        (r"\bin the aftermath of\b", "after"),
        (r"\bto the detriment of\b", "harming"),
        (r"\bby virtue of\b", "because of"),
        (r"\bin lieu of\b", "instead of"),
    ],
    "highschool": [
        (r"\bin spite of\b", "despite"),
        (r"\bas a consequence of\b", "because of"),
        (r"\bon account of\b", "because of"),
        (r"\bwith regard to\b", "about"),
        (r"\bin terms of\b", "in"),
        (r"\bprior to\b", "before"),
        (r"\bsubsequent to\b", "after"),
        (r"\bregardless of\b", "no matter"),
        (r"\bat the expense of\b", "at the cost of"),
        (r"\bin the wake of\b", "right after"),
        (r"\ba multitude of\b", "many"),
        (r"\ba host of\b", "many"),
        (r"\btake into account\b", "consider"),
        (r"\bgive rise to\b", "cause"),
        (r"\bstem from\b", "come from"),
        (r"\baccount for\b", "explain"),
        (r"\bcarry out\b", "do"),
        (r"\bdietary supplement\b", "health food"),
        (r"\bbiological processes\b", "body processes"),
        (r"\bnaturally occurring\b", "natural"),
    ],
    "junior": [
        (r"\bwidely available\b", "easy to buy"),
        (r"\bnaturally occurring\b", "natural"),
        (r"\bdietary supplement\b", "health food"),
        (r"\bbiological processes\b", "body changes"),
        (r"\bbehavioral performance\b", "daily actions"),
        (r"\banimal models\b", "lab animals"),
        (r"\bin addition to\b", "also"),
        (r"\bon the other hand\b", "but"),
        (r"\bin contrast\b", "but"),
        (r"\bfor instance\b", "for example"),
        (r"\bsuch as\b", "like"),
        (r"\bin order to\b", "to"),
        (r"\bso as to\b", "to"),
        (r"\bas well as\b", "and"),
        (r"\brather than\b", "instead of"),
        (r"\bnot only\b", "both"),
        (r"\bwhether or not\b", "if"),
        (r"\bdue to\b", "because of"),
        (r"\bowing to\b", "because of"),
        (r"\bassociated with\b", "linked to"),
        (r"\bresponsible for\b", "behind"),
        (r"\bcapable of\b", "able to"),
        (r"\bsusceptible to\b", "easily hurt by"),
        (r"\bprone to\b", "likely to get"),
        (r"\bcontrary to\b", "unlike"),
        (r"\baccording to\b", "based on"),
        (r"\bplays a (?:crucial|vital|key|major|important) role in\b", "is very important for"),
        (r"\bhave a (?:significant|major|dramatic|profound) impact on\b", "strongly affect"),
        (r"\bin recent decades\b", "in recent years"),
        (r"\bover the past decade\b", "in the past 10 years"),
    ],
}


def _match_case(src: str, repl: str) -> str:
    if src.isupper() and len(src) > 1:
        return repl.upper()
    if src and src[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def _split_long_sentences_rule(text: str, level: str) -> str:
    """Break long multi-clause IELTS sentences into shorter, clearer sentences."""
    s = text

    if level in ("highschool", "junior"):
        # Turn em-dash parentheticals into separate sentence or clean removal
        s = re.sub(r"\s*—\s*([^—]{10,140})\s*—\s*", r". (\1) ", s)
        # Split semicolons into periods
        s = re.sub(r";\s+", ". ", s)
        # Split non-restrictive ", which ..." -> ". This ..."
        s = re.sub(r",\s+which\s+", ". This ", s)
        # Split ", however, " -> ". However, " / ". But "
        join_but = ". But " if level == "junior" else ". However, "
        s = re.sub(r",\s+(?:however|nevertheless|nonetheless),?\s+", join_but, s, flags=re.IGNORECASE)
        s = re.sub(r",\s+(?:whereas|while)\s+", ". Meanwhile, ", s, flags=re.IGNORECASE)

    if level == "junior":
        # Split participial tail clauses: ", meaning / suggesting / showing / leading to / making"
        s = re.sub(r",\s+(meaning|suggesting|indicating|showing)\s+", r". This is \1 ", s)
        s = re.sub(r"\bThis is meaning\b", "This means", s)
        s = re.sub(r"\bThis is suggesting\b", "This shows", s)
        s = re.sub(r"\bThis is indicating\b", "This shows", s)
        s = re.sub(r"\bThis is showing\b", "This shows", s)
        s = re.sub(r",\s+leading to\s+", ". This leads to ", s)
        s = re.sub(r",\s+resulting in\s+", ". This causes ", s)
        s = re.sub(r",\s+allowing\s+", ". This lets ", s)
        s = re.sub(r",\s+making\s+", ". This makes ", s)
        # Split long ", although / though"
        s = re.sub(r",\s+(?:although|though|even though)\s+", ". Still, ", s, flags=re.IGNORECASE)
        # Split long sentences (>18 words) at natural conjunction/relative boundaries for junior-high readability
        parts = re.split(r"(?<=[.!?])\s+", s)
        shortened = []
        for sent in parts:
            if len(sent.split()) > 18:
                m = re.search(r",\s+(and|but|so|because|while|as)\s+", sent, flags=re.IGNORECASE)
                if m and len(sent[:m.start()].split()) >= 7 and len(sent[m.end():].split()) >= 5:
                    conj = m.group(1).lower()
                    lead = {"and": "Also, ", "but": "But ", "so": "So ", "because": "This is because ", "while": "At the same time, ", "as": "As "}[conj]
                    sent = sent[:m.start()] + f". {lead}" + sent[m.end():]
            shortened.append(sent)
        s = " ".join(shortened)

    # Fix indefinite article a/an agreement after lexical substitution (e.g. "An cheap" -> "A cheap")
    def _fix_article(m):
        art, nxt = m.group(1), m.group(2)
        starts_vowel = nxt[0].lower() in "aeiou" and not re.match(r"^(uni|use|eur|one)", nxt, re.I)
        if art.lower() == "an" and not starts_vowel:
            return ("A " if art[0].isupper() else "a ") + nxt
        if art.lower() == "a" and starts_vowel:
            return ("An " if art[0].isupper() else "an ") + nxt
        return m.group(0)

    s = re.sub(r"\b(An|an|A|a)\s+([A-Za-z]+)", _fix_article, s)

    # Clean capitalization after periods & double spaces
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\.\s+([a-z])", lambda m: ". " + m.group(1).upper(), s)
    s = re.sub(r"\.\.+", ".", s)
    return s


def _simplify_paragraphs_local(paragraphs: list, level: str) -> list:
    """Apply curated lexical + syntactic simplification rules locally (zero API key, instant)."""
    vocab_map = dict(C2_TO_B2)
    phrase_rules = list(PHRASE_SIMPLIFY["ielts65"])
    if level in ("highschool", "junior"):
        vocab_map.update(B2_TO_B1)
        phrase_rules.extend(PHRASE_SIMPLIFY["highschool"])
    if level == "junior":
        vocab_map.update(B1_TO_A2)
        phrase_rules.extend(PHRASE_SIMPLIFY["junior"])

    word_re = re.compile(r"\b([A-Za-z]+)\b")
    out = []
    for p in paragraphs:
        s = p
        for pat, rep in phrase_rules:
            s = re.sub(pat, lambda m, r=rep: _match_case(m.group(0), r), s, flags=re.IGNORECASE)

        def _rep_word(m):
            w = m.group(1)
            wl = w.lower()
            if wl in vocab_map:
                return _match_case(w, vocab_map[wl])
            return w

        s = word_re.sub(_rep_word, s)
        s = _split_long_sentences_rule(s, level)
        out.append(s)
    return out


def _try_llm_simplify(title: str, paragraphs: list, level: str):
    """
    If an AI LLM API key is configured in environment variables (OpenAI-compatible / DeepSeek / Groq / Gemini),
    rewrite the full article at the requested difficulty level with genuine LLM fluency!
    """
    level_instructions = {
        "ielts65": (
            "Rewrite this English article at IELTS Band 6.0-6.5 (CEFR B2) level. "
            "Replace rare C2 words with clear, standard academic vocabulary and keep sentences clear (14-20 words). "
            "Preserve all facts and the exact same number of paragraphs."
        ),
        "highschool": (
            "Rewrite this English article at Chinese High School / CEFR B1 level. "
            "Use clear everyday vocabulary (around 3,000-word level) and break complex multi-clause sentences into clean, easy-to-follow sentences (12-16 words). "
            "Preserve all facts and the exact same number of paragraphs."
        ),
        "junior": (
            "Rewrite this English article at Chinese Junior High School (初中英语, CEFR A2) level. "
            "Use very simple, common everyday words (top 1,500 words) and short, direct sentences (8-14 words each). "
            "Explain any hard scientific idea in super plain words. Keep the exact same number of paragraphs."
        ),
    }
    instr = level_instructions.get(level)
    if not instr:
        return None

    joined = "\n\n".join(f"[P{i+1}] {p}" for i, p in enumerate(paragraphs))
    prompt = (
        f"{instr}\n\n"
        f"Rules:\n"
        f"1. Output ONLY the rewritten English paragraphs, separated by blank lines.\n"
        f"2. Keep each paragraph prefixed with [P1], [P2], etc. matching the input.\n"
        f"3. Do not add Chinese, markdown, or explanations.\n\n"
        f"Title: {title}\n\n{joined}"
    )

    # Option A: Google Gemini API (supports AIza... & AQ... AI Studio / Vertex Express Mode keys)
    gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if gemini_key:
        endpoints = [
            ("ai_studio", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"),
            ("vertex_express", "https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:generateContent"),
        ]
        models = ("gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-flash")
        for ep_name, ep_tpl in endpoints:
            auth_rejected = False
            for model in models:
                try:
                    gen_cfg = {"temperature": 0.35}
                    if model == "gemini-2.5-flash":
                        gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                    req_kwargs = {
                        "headers": {"Content-Type": "application/json"},
                        "json": {
                            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                            "generationConfig": gen_cfg,
                        },
                        "timeout": 18,
                    }
                    if ep_name == "vertex_express":
                        req_kwargs["params"] = {"key": gemini_key}
                    else:
                        req_kwargs["headers"]["x-goog-api-key"] = gemini_key
                    r = requests.post(ep_tpl.format(model=model), **req_kwargs)
                    if r.ok:
                        parts = r.json()["candidates"][0]["content"]["parts"]
                        txt = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                        parsed = _parse_numbered_paragraphs(txt, len(paragraphs))
                        if parsed:
                            return parsed, "AI 大模型实时改写 (Gemini)"
                    elif r.status_code in (401, 403):
                        auth_rejected = True
                        break
                except Exception:
                    pass
            if not auth_rejected:
                break

    # Option B: OpenAI-compatible API (DeepSeek / Groq / SiliconFlow / OpenAI)
    api_key = (
        os.environ.get("AI_API_KEY")
        or os.environ.get("GROQ_API_KEY")
        or os.environ.get("DEEPSEEK_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    ).strip()
    if api_key:
        if os.environ.get("AI_BASE_URL"):
            base_url = os.environ["AI_BASE_URL"].rstrip("/")
            model = os.environ.get("AI_MODEL", "gpt-4o-mini")
        elif os.environ.get("GROQ_API_KEY"):
            base_url = "https://api.groq.com/openai/v1"
            model = os.environ.get("AI_MODEL", "llama-3.3-70b-versatile")
        elif os.environ.get("DEEPSEEK_API_KEY"):
            base_url = "https://api.deepseek.com/v1"
            model = os.environ.get("AI_MODEL", "deepseek-chat")
        else:
            base_url = "https://api.openai.com/v1"
            model = os.environ.get("AI_MODEL", "gpt-4o-mini")
        try:
            r = requests.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3},
                timeout=30,
            )
            if r.ok:
                txt = r.json()["choices"][0]["message"]["content"]
                parsed = _parse_numbered_paragraphs(txt, len(paragraphs))
                if parsed:
                    return parsed, f"AI 大模型实时改写 ({model})"
        except Exception:
            pass

    return None


def _parse_numbered_paragraphs(text: str, expected_count: int):
    cleaned = text.strip()
    blocks = re.split(r"\n\s*\n", cleaned)
    paras = []
    for b in blocks:
        b = re.sub(r"^\[P\d+\]\s*", "", b.strip())
        if len(b) >= 20:
            paras.append(b)
    if len(paras) >= max(2, expected_count - 2):
        return paras
    return None


def _load_adapt_cache() -> dict:
    if os.path.exists(ADAPT_CACHE_PATH):
        try:
            with open(ADAPT_CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_adapt_cache(cache: dict):
    # Cap cache at 120 entries so disk stays compact
    if len(cache) > 120:
        keys = list(cache.keys())[-100:]
        cache = {k: cache[k] for k in keys}
    tmp = ADAPT_CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    os.replace(tmp, ADAPT_CACHE_PATH)


def adapt_article_difficulty(article_id: str, title: str, paragraphs: list, level: str, source_hint: str = "") -> dict:
    """
    Adapt an article to target difficulty level (`ielts65`, `highschool`, `junior`)
    and re-run IELTS NLP analysis so highlights, vocab cards, and sentence stats stay intact!
    """
    if level not in ("ielts65", "highschool", "junior"):
        raise ValueError(f"Unsupported level: {level}")

    cache_key = hashlib.md5(f"{article_id}:{level}:{len(paragraphs)}".encode("utf-8")).hexdigest()
    cache = _load_adapt_cache()
    if cache_key in cache:
        return cache[cache_key]

    engine = "智能词汇句式降难引擎"
    llm_res = _try_llm_simplify(title, paragraphs, level)
    if llm_res:
        new_paras, engine = llm_res
    else:
        new_paras = _simplify_paragraphs_local(paragraphs, level)

    analysis = analyze_article(title, new_paras, source_hint)
    meta = LEVEL_META[level]
    result = {
        "level": level,
        "level_label": meta["label"],
        "level_badge": meta["badge"],
        "cefr": meta["cefr"],
        "engine": engine,
        "word_count": analysis["word_count"],
        "avg_sentence_len": analysis["avg_sentence_len"],
        "ielts_unique_vocab": analysis["ielts_unique_vocab"],
        "target_minutes": analysis["target_minutes"],
        "paragraphs": analysis["paragraphs"],
        "vocab": analysis["vocab"],
        "complex_sentences": analysis["complex_sentences"],
    }

    cache[cache_key] = result
    _save_adapt_cache(cache)
    return result
