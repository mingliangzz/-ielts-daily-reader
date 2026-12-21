# -*- coding: utf-8 -*-
"""
Exam-Style Reading Comprehension Quiz Generator for YasiReading.
- Supports optional LLM generation when GEMINI_API_KEY / DEEPSEEK_API_KEY / GROQ_API_KEY / OPENAI_API_KEY is set.
- Includes a high-quality, 100% free built-in NLP Exam Quiz Generator (zero API key required!) that creates
  4 authentic exam-tailored questions per article:
    * IELTS A/G : T/F/NG statement judgment + Contextual Synonym MCQ + Passage Detail MCQ + Discourse/Cloze MCQ
    * CET / Kaoyan : Detail Judgment + Contextual Vocabulary/熟词僻义 MCQ + Main Claim MCQ + Sentence Logic Cloze
- Server-side disk cache (data/quiz_cache.json) ensures each article generates once and serves instantly to all users.
"""

import hashlib
import json
import os
import random
import re
import threading

import requests

from exam_modes import normalize_mode
from ielts_nlp import DATA_DIR, get_mode_lexicon, split_sentences

QUIZ_CACHE_PATH = os.path.join(DATA_DIR, "quiz_cache.json")
_QUIZ_LOCK = threading.RLock()


def _load_cache() -> dict:
    if os.path.exists(QUIZ_CACHE_PATH):
        try:
            with open(QUIZ_CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def _save_cache(obj: dict):
    tmp = QUIZ_CACHE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, QUIZ_CACHE_PATH)


def _try_llm_quiz(title: str, paragraphs: list, mode: str) -> list:
    """Optional LLM quiz generation if user configures any free/cheap API key on Render."""
    api_key = (
        os.environ.get("GEMINI_API_KEY")
        or os.environ.get("DEEPSEEK_API_KEY")
        or os.environ.get("GROQ_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or os.environ.get("AI_API_KEY")
        or ""
    ).strip()
    if not api_key:
        return []

    passage = "\n\n".join(f"[P{i+1}] {p}" for i, p in enumerate(paragraphs[:8]))[:4600]
    mode_desc = {
        "ielts_a": "IELTS Academic Reading (Q1: TRUE/FALSE/NOT GIVEN judgment; Q2: Contextual Synonym/Paraphrase 4-option MCQ; Q3: Main Idea or Author Attitude Inference 4-option MCQ)",
        "ielts_g": "IELTS General Training Reading (Q1: TRUE/FALSE/NOT GIVEN judgment; Q2: Contextual Synonym/Paraphrase 4-option MCQ; Q3: Practical Detail or Purpose 4-option MCQ)",
        "cet": "CET-4/CET-6 Reading Comprehension (Q1: Detail Judgment T/F/NG or 4-option MCQ; Q2: Contextual Vocabulary 4-option MCQ; Q3: Main Idea or Inference 4-option MCQ)",
        "kaoyan": "Kaoyan English I/II Reading (Q1: Careful Detail Judgment; Q2: 熟词僻义 / Contextual Vocabulary 4-option MCQ; Q3: Author Attitude or Inference 4-option MCQ)",
    }.get(mode, "IELTS Academic Reading")

    prompt = (
        f"You are an expert English exam writer. Create exactly 3 crisp, authentic reading comprehension questions "
        f"in {mode_desc} style for the passage below.\n"
        f"Return STRICT JSON array of 3 items only (no markdown fences), each item having:\n"
        f'{{"type":"tfng" or "mcq", "badge":"short Chinese label like T/F/NG 判断题 / 同义替换 / 主旨推断", "question":"English question", '
        f'"options":["A. ...","B. ...","C. ...","D. ..."] (or ["TRUE (与原文一致)","FALSE (与原文矛盾)","NOT GIVEN (原文未提及)"] for tfng), '
        f'"answer":0 (0-based integer index), "explanation":"concise Chinese explanation pointing to evidence", '
        f'"evidence_para":0 (0-based paragraph index), "evidence_quote":"exact short quote from passage"}}\n\n'
        f"Title: {title}\n\n{passage}"
    )

    try:
        gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
        if gemini_key:
            endpoints = [
                ("ai_studio", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"),
                ("vertex_express", "https://aiplatform.googleapis.com/v1/publishers/google/models/{model}:generateContent"),
            ]
            for ep_name, ep_tpl in endpoints:
                auth_rejected = False
                for model in ("gemini-3.5-flash-lite", "gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-flash"):
                    try:
                        gen_cfg = {"temperature": 0.3, "responseMimeType": "application/json"}
                        if model == "gemini-2.5-flash":
                            gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                        req_kwargs = {
                            "headers": {"Content-Type": "application/json"},
                            "json": {
                                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                                "generationConfig": gen_cfg,
                            },
                            "timeout": 12,
                        }
                        if ep_name == "vertex_express":
                            req_kwargs["params"] = {"key": gemini_key}
                        else:
                            req_kwargs["headers"]["x-goog-api-key"] = gemini_key
                        r = requests.post(ep_tpl.format(model=model), **req_kwargs)
                        if r.ok:
                            parts = r.json()["candidates"][0]["content"]["parts"]
                            txt = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                            parsed = _parse_llm_json(txt)
                            if parsed:
                                return parsed
                        elif r.status_code in (401, 403):
                            auth_rejected = True
                            break
                    except Exception:
                        continue
                if not auth_rejected:
                    break
        else:
            if os.environ.get("DEEPSEEK_API_KEY"):
                ep, model = "https://api.deepseek.com/v1/chat/completions", "deepseek-chat"
            elif os.environ.get("GROQ_API_KEY"):
                ep, model = "https://api.groq.com/openai/v1/chat/completions", "llama-3.3-70b-versatile"
            else:
                ep, model = os.environ.get("AI_API_BASE", "https://api.openai.com/v1/chat/completions"), os.environ.get("AI_MODEL", "gpt-4o-mini")
            r = requests.post(
                ep,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3},
                timeout=18,
            )
            if r.ok:
                txt = r.json()["choices"][0]["message"]["content"]
                return _parse_llm_json(txt)
    except Exception:
        return []
    return []


def _parse_llm_json(txt: str) -> list:
    s = txt.strip()
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    arr = json.loads(s)
    if isinstance(arr, list) and len(arr) >= 2:
        valid = []
        for q in arr[:3]:
            if all(k in q for k in ("question", "options", "answer", "explanation")):
                valid.append({
                    "type": q.get("type", "mcq"),
                    "badge": str(q.get("badge", "阅读理解")),
                    "question": str(q["question"]),
                    "options": [str(o) for o in q["options"]],
                    "answer": int(q["answer"]),
                    "explanation": str(q["explanation"]),
                    "evidence_para": max(0, int(q.get("evidence_para", 0))),
                    "evidence_quote": str(q.get("evidence_quote", "")),
                })
        return valid
    return []


# Polarity-flip dictionary for realistic FALSE statements in built-in T/F/NG generator
_ANTONYM_FLIPS = [
    ("increase", "decrease"), ("increases", "decreases"), ("increased", "decreased"),
    ("rise", "fall"), ("rising", "falling"), ("grow", "shrink"), ("growing", "shrinking"),
    ("more", "fewer"), ("higher", "lower"), ("larger", "smaller"), ("greater", "less"),
    ("improve", "worsen"), ("improves", "worsens"), ("improved", "worsened"),
    ("reduce", "increase"), ("reduces", "increases"), ("reduced", "increased"),
    ("enhance", "weaken"), ("preserve", "abandon"), ("support", "oppose"),
    ("ancient", "brand-new"), ("traditional", "strictly modern"),
    ("global", "purely local"), ("essential", "unnecessary"), ("beneficial", "harmful"),
    ("sustainable", "unsustainable"), ("accelerates", "halts"), ("accelerate", "halt"),
    ("allows", "prevents"), ("allow", "prevent"), ("enables", "blocks"),
    ("can", "cannot"), ("has", "has never"), ("have", "have never"),
]


def _pick_first_clean_synonym(syns_str: str, exclude_word: str) -> str:
    ex = exclude_word.lower()
    for piece in re.split(r"[,;/]", syns_str or ""):
        cand = re.sub(r"\([^)]*\)", "", piece).strip()
        if cand and cand.lower() != ex and 3 <= len(cand) <= 32 and all(ord(c) < 128 for c in cand):
            return cand
    return ""


def _build_local_exam_quiz(title: str, paragraphs: list, vocab: list, mode: str) -> list:
    """
    100% Free built-in NLP Exam Quiz Generator:
    Constructs 4 authentic, passage-grounded comprehension questions with exact paragraph evidence & Chinese explanations.
    """
    rng = random.Random(hashlib.md5((title + mode).encode("utf-8")).hexdigest())
    lex, _ = get_mode_lexicon(mode)
    all_clusters = list(lex["clusters"].values())
    is_ielts = mode in ("ielts_a", "ielts_g")

    # Map each clean sentence to its paragraph index
    para_sents = []
    for pidx, p in enumerate(paragraphs):
        for s in split_sentences(p):
            wc = len(s.split())
            if 12 <= wc <= 42:
                para_sents.append((pidx, s))

    questions = []
    used_quotes = set()

    # ------------------------------------------------------------------
    # Q1: Contextual Synonym / 熟词僻义 Question (4-option MCQ)
    # ------------------------------------------------------------------
    vocab_candidates = [v for v in (vocab or []) if v.get("surface") and v.get("synonyms")]
    q1_built = False
    for v in vocab_candidates[:18]:
        surf = v["surface"]
        correct_syn = _pick_first_clean_synonym(v["synonyms"], surf)
        if not correct_syn:
            continue
        # Find the sentence containing this exact surface term
        found_p, found_s = -1, ""
        pat = re.compile(r"\b" + re.escape(surf) + r"\b", re.IGNORECASE)
        for pidx, s in para_sents:
            if pat.search(s):
                found_p, found_s = pidx, s
                break
        if found_p < 0:
            continue

        # Build 3 plausible distractors from unrelated clusters
        distractors = []
        target_syns_low = (v["synonyms"] + " " + surf + " " + v["headword"]).lower()
        sample_pool = rng.sample(all_clusters, min(40, len(all_clusters)))
        for c in sample_pool:
            if str(c["id"]) == str(v["id"]):
                continue
            cand = _pick_first_clean_synonym(c.get("synonyms", ""), surf)
            if cand and cand.lower() not in target_syns_low and cand.lower() not in [d.lower() for d in distractors]:
                distractors.append(cand)
            if len(distractors) >= 3:
                break
        if len(distractors) < 3:
            continue

        opts = [correct_syn] + distractors[:3]
        rng.shuffle(opts)
        ans_idx = opts.index(correct_syn)
        labels = ["A", "B", "C", "D"]
        formatted_opts = [f"{labels[i]}. {opts[i]}" for i in range(4)]

        badge = "考研熟词僻义" if (mode == "kaoyan" and v.get("is_mode_core")) else ("同义替换考点" if is_ielts else "语境词汇题")
        snippet = found_s if len(found_s) <= 175 else found_s[:172].rsplit(" ", 1)[0] + "..."
        questions.append({
            "type": "mcq",
            "badge": badge,
            "question": f'In Paragraph {found_p + 1} ("{snippet}"), which word or phrase is closest in meaning to "{surf}"?',
            "options": formatted_opts,
            "answer": ans_idx,
            "explanation": f'原文第 {found_p + 1} 段中 "{surf}"（{v["cn"]}）的核心同义替换为 "{correct_syn}"。拓展替换：{v["synonyms"]}。' + (f' 考点提示：{v["note"]}' if v.get("note") else ""),
            "evidence_para": found_p,
            "evidence_quote": found_s[:140],
        })
        used_quotes.add(found_s)
        q1_built = True
        break

    # ------------------------------------------------------------------
    # Q2: TRUE / FALSE / NOT GIVEN (for IELTS) or Detail Judgment (for CET/Kaoyan)
    # Construct a FALSE contradiction statement by flipping a real key factual sentence!
    # ------------------------------------------------------------------
    for pidx, s in para_sents:
        if s in used_quotes or len(s) > 190:
            continue
        flipped = None
        orig_tok, new_tok = "", ""
        for a, b in _ANTONYM_FLIPS:
            m = re.search(rf"\b{re.escape(a)}\b", s)
            if m:
                flipped = s[:m.start()] + b + s[m.end():]
                orig_tok, new_tok = a, b
                break
        if flipped:
            if is_ielts:
                questions.append({
                    "type": "tfng",
                    "badge": "T / F / NG 判断题",
                    "question": f"Do the following statements agree with the information given in the passage?\n\nStatement: {flipped}",
                    "options": ["TRUE (与原文一致)", "FALSE (与原文矛盾)", "NOT GIVEN (原文未提及)"],
                    "answer": 1,
                    "explanation": f'选 FALSE。原文第 {pidx + 1} 段明确表述为 "{orig_tok}"，而题干被反义替换成了 "{new_tok}"，与原文事实直接矛盾。',
                    "evidence_para": pidx,
                    "evidence_quote": s[:140],
                })
            else:
                questions.append({
                    "type": "mcq",
                    "badge": "细节正误辨析",
                    "question": f"According to Paragraph {pidx + 1}, is the following statement true or contradicted by the passage?\n\n\"{flipped}\"",
                    "options": [
                        "A. True — it accurately reflects the author's point.",
                        "B. False — it directly contradicts a key detail in the paragraph.",
                        "C. Not mentioned anywhere in the passage.",
                        "D. Only presented as an unproven rumor.",
                    ],
                    "answer": 1,
                    "explanation": f'选 B。原文第 {pidx + 1} 段原词为 "{orig_tok}"，题干篡改为相反含义 "{new_tok}"，属于典型的细节反义偷换陷阱。',
                    "evidence_para": pidx,
                    "evidence_quote": s[:140],
                })
            used_quotes.add(s)
            break

    # ------------------------------------------------------------------
    # Q3: TRUE Paraphrased Statement (IELTS T/F/NG) or Context Cloze (CET/Kaoyan)
    # ------------------------------------------------------------------
    for v in vocab_candidates[1:24]:
        surf = v["surface"]
        syn = _pick_first_clean_synonym(v["synonyms"], surf)
        if not syn or " " in surf or len(surf) < 5:
            continue
        pat = re.compile(r"\b" + re.escape(surf) + r"\b")
        found_p, found_s = -1, ""
        for pidx, s in para_sents:
            if s not in used_quotes and len(s) <= 185 and pat.search(s):
                found_p, found_s = pidx, s
                break
        if found_p >= 0:
            if is_ielts:
                # Paraphrase the sentence cleanly to test true synonym recognition!
                para_stmt = pat.sub(syn, found_s, count=1)
                questions.append({
                    "type": "tfng",
                    "badge": "T / F / NG 同义改写",
                    "question": f"Does this statement agree with the passage?\n\nStatement: {para_stmt}",
                    "options": ["TRUE (与原文一致)", "FALSE (与原文矛盾)", "NOT GIVEN (原文未提及)"],
                    "answer": 0,
                    "explanation": f'选 TRUE。题干将原文第 {found_p + 1} 段的 "{surf}"（{v["cn"]}）同义改写为 "{syn}"，核心意思与原文完全一致，这是雅思阅读最高频的 TRUE 命题手法！',
                    "evidence_para": found_p,
                    "evidence_quote": found_s[:140],
                })
            else:
                # Contextual Cloze MCQ (great for CET-4/6 & Kaoyan!)
                blanked = pat.sub("________", found_s, count=1)
                distractors = []
                for c in rng.sample(all_clusters, min(35, len(all_clusters))):
                    w = re.sub(r"\([^)]*\)", "", c["headword"]).split("/")[0].strip()
                    if w and " " not in w and len(w) >= 4 and w.lower() != surf.lower() and w.lower() not in [d.lower() for d in distractors]:
                        distractors.append(w)
                    if len(distractors) >= 3:
                        break
                if len(distractors) == 3:
                    opts = [surf] + distractors
                    rng.shuffle(opts)
                    ans_i = opts.index(surf)
                    labels = ["A", "B", "C", "D"]
                    questions.append({
                        "type": "mcq",
                        "badge": "语境选词填空",
                        "question": f"Choose the word that best completes this sentence from Paragraph {found_p + 1}:\n\n\"{blanked}\"",
                        "options": [f"{labels[i]}. {opts[i]}" for i in range(4)],
                        "answer": ans_i,
                        "explanation": f'选 {labels[ans_i]}（{surf}）。该词意为「{v["cn"]}」，最符合原文第 {found_p + 1} 段上下文语义。同义词：{v["synonyms"]}。',
                        "evidence_para": found_p,
                        "evidence_quote": found_s[:140],
                    })
            used_quotes.add(found_s)
            break

    # ------------------------------------------------------------------
    # Q4: Paragraph Main Information Matching / Locating (tested in ALL 4 exams!)
    # ------------------------------------------------------------------
    if len(paragraphs) >= 4:
        # Pick a clean informative sentence from paragraph 1..N-1
        cand_list = [(pidx, s) for pidx, s in para_sents if s not in used_quotes and 0 <= pidx < len(paragraphs)]
        if cand_list:
            target_p, target_s = cand_list[-1]
            # Extract clean key phrase / concept from target sentence
            short_claim = target_s if len(target_s) <= 135 else target_s[:132].rsplit(" ", 1)[0] + "..."
            p_choices = [target_p]
            other_ps = [i for i in range(len(paragraphs)) if i != target_p]
            rng.shuffle(other_ps)
            p_choices.extend(other_ps[:3])
            p_choices.sort()
            ans_idx = p_choices.index(target_p)
            labels = ["A", "B", "C", "D"]
            opts = [f"{labels[i]}. Paragraph {p_num + 1}" for i, p_num in enumerate(p_choices)]
            questions.append({
                "type": "mcq",
                "badge": "段落信息定位",
                "question": f"Which paragraph in the passage contains the following key information or argument?\n\n\"{short_claim}\"",
                "options": opts,
                "answer": ans_idx,
                "explanation": f"选 {labels[ans_idx]}（第 {target_p + 1} 段）。该核心论述直接出自第 {target_p + 1} 段，可点击下方按钮立刻高亮定位原文位置。",
                "evidence_para": target_p,
                "evidence_quote": target_s[:140],
            })

    return questions[:3]


def get_or_generate_quiz(aid: str, title: str, paragraphs: list, vocab: list, mode: str = "ielts_a") -> dict:
    """Return cached exam quiz for this article or generate & cache it once for all users."""
    m = normalize_mode(mode)
    cache_key = f"{m}:{aid}"
    with _QUIZ_LOCK:
        cache = _load_cache()
        if cache_key in cache and cache[cache_key].get("questions"):
            return cache[cache_key]

    # Try optional LLM first, otherwise use zero-cost built-in NLP exam generator
    qs = _try_llm_quiz(title, paragraphs, m)
    engine = "AI 真题命题引擎" if qs else "智能考点命题引擎"
    if not qs:
        qs = _build_local_exam_quiz(title, paragraphs, vocab, m)

    payload = {
        "article_id": aid,
        "mode": m,
        "engine": engine,
        "questions": qs,
    }
    if qs:
        with _QUIZ_LOCK:
            cache = _load_cache()
            # Cap disk cache at 120 articles so Render stays tiny & fast
            if len(cache) >= 120:
                cache.pop(next(iter(cache)))
            cache[cache_key] = payload
            _save_cache(cache)
    return payload
