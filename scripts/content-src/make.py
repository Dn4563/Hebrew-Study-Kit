"""Hebrew 10 Advanced: writes content/unit-07 and content/unit-08 (cards.md, asks.json, guide.json, watch.md,
scenarios.json, practice.json) from the word lists below.
Sources: David's Unit 7 study guide (מדריך למידה), the Unit 7 practice test (תרגול למבחן), the Unit 7 review
(חזרה על בשביל 1), "Hebrew Midterm Vocab - All Quizlet Lists" and David's own rules (Dec 7).
Run: python3 scripts/content-src/make.py && npm test"""
import json, os, re

# Mixed Hebrew/English text: each Hebrew phrase is wrapped in invisible isolate marks (RLI ... PDI) so it reads right
# to left inside an English sentence, and the line takes its direction from the English (kit.css uses
# unicode-bidi: plaintext). Text that is only Hebrew, or only English, is left alone.
RLI, PDI = "\u2067", "\u2069"
HEB = "\u05D0-\u05EA"
RUN = re.compile("[" + HEB + "][" + HEB + "\u0591-\u05C7\\s\\d_\u05BE,·/'\\-]*[" + HEB + "\u0591-\u05C7_]|[" + HEB + "]")
QUOTED = re.compile('"([^"A-Za-z]*[' + HEB + '][^"A-Za-z]*)"')
LAT = re.compile("[A-Za-z]")


def iso(t):
    """A Hebrew phrase in quotes (a sentence with a blank, numbers in parentheses) is one isolate; elsewhere each run
    of Hebrew words is one. Parentheses outside quotes stay in the English text, so they never get mirrored."""
    if not isinstance(t, str) or RLI in t or not re.search("[" + HEB + "]", t) or not LAT.search(t):
        return t
    parts = re.split('("[^"]*")', t)
    out = []
    for part in parts:
        m = QUOTED.fullmatch(part)
        if m:
            out.append('"' + RLI + m.group(1) + PDI + '"')
        else:
            out.append(RUN.sub(lambda mm: RLI + mm.group(0) + PDI, part))
    return "".join(out)


def first_strong_hebrew(t):
    """True if the first letter outside isolates is Hebrew (the line would lay out right to left)."""
    depth = 0
    for ch in t:
        if ch == RLI: depth += 1
        elif ch == PDI: depth -= 1
        elif depth == 0 and re.match("[A-Za-z]", ch): return False
        elif depth == 0 and re.match("[" + HEB + "]", ch): return True
    return False


SKIP_KEYS = {"accept", "check", "model", "options"}


def bidi(x, key=None):
    if isinstance(x, str):
        y = iso(x)
        assert not (LAT.search(y) and first_strong_hebrew(y)), "mixed text starts in Hebrew: " + y
        return y
    if isinstance(x, list):
        return x if key in ("accept", "check") else [bidi(i, key) for i in x]
    if isinstance(x, dict):
        return {iso(k): (v if k in ("accept", "check") else bidi(v, k)) for k, v in x.items()}
    return x

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "content")

# ---------- numbers ----------
EIGHT_M, EIGHT_F = "שְׁמוֹנָה", "שְׁמוֹנֶה"
NUM = {1: ("אחד", "אחת"), 2: ("שני", "שתי"), 3: ("שלושה", "שלוש"), 4: ("ארבעה", "ארבע"), 5: ("חמישה", "חמש"),
       6: ("שישה", "שש"), 7: ("שבעה", "שבע"), 8: (EIGHT_M, EIGHT_F), 9: ("תשעה", "תשע"), 10: ("עשרה", "עשר")}
EN_NUM = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
GN = {"m": "masculine", "f": "feminine"}


def num(n, g):
    return NUM[n][0 if g == "m" else 1]


def gdesc(g, pl):
    s = GN[g]
    if g == "m" and pl.endswith("ות"):
        s += " (its plural ends in ות, but it stays masculine)"
    return s


def phrase_q(stem, n, sg, pl, g, exp=None):
    """Number + noun: right phrase and three real traps (gender, singular/plural, word order)."""
    other = "f" if g == "m" else "m"
    if n == 1:
        right = sg + " " + num(1, g)
        wrong = [[sg + " " + num(1, other), num(1, other) + " is the " + GN[other] + " form; " + sg + " is " + gdesc(g, pl) + "."],
                 [num(1, g) + " " + sg, "One is the only number that comes after the noun."],
                 [pl + " " + num(1, g), "With one, the noun stays singular: " + sg + "."]]
    else:
        right = num(n, g) + " " + pl
        gw = num(n, other) + " is the " + GN[other] + " form; " + sg + " is " + gdesc(g, pl) + "."
        if n == 8:
            gw = "Same letters, different vowels: " + EIGHT_M + " (shmona) goes with masculine nouns, " + EIGHT_F + " (shmone) with feminine. " + sg + " is " + GN[g] + "."
        wrong = [[num(n, other) + " " + pl, gw],
                 [num(n, g) + " " + sg, "After a number from 2 up, the noun is plural: " + pl + "."]]
        if n == 2 and g == "f":
            wrong.append(["שתיים " + pl, "שתיים is two on its own (counting, the hour). Before a noun use שתי."])
        else:
            wrong.append([pl + " " + num(n, g), "Only one (אחד/אחת) comes after the noun. Every other number comes before it."])
    e = exp or ("The " + GN[g] + " noun " + sg + " takes " + ("the number after it: " if n == 1 else "the " + GN[g] + " number: ") + right + ".")
    return {"q": stem, "right": right, "wrong": wrong, "exp": e}


# ---------- adjectives ----------
def adj_q(stem_subj, subj_g, subj_pl, forms, eng, english_subj):
    """forms = (m, f, mpl, fpl). The subject is a definite noun; the blank takes the agreeing form."""
    labels = {0: ("m", False), 1: ("f", False), 2: ("m", True), 3: ("f", True)}
    want = [k for k, v in labels.items() if v == (subj_g, subj_pl)][0]
    desc = lambda g, p: GN[g] + (" plural" if p else " singular")
    sd = desc(subj_g, subj_pl)
    if subj_g == "m" and subj_pl and stem_subj.endswith("ות"):
        sd += " (it ends in ות, but it's masculine)"
    right = forms[want]
    wrong, seen = [], {right}
    for k in (0, 1, 2, 3):
        if k == want or forms[k] in seen:
            continue
        seen.add(forms[k])
        wrong.append([forms[k], forms[k] + " is " + desc(*labels[k]) + "; " + stem_subj + " is " + sd + "."])
    wrong = sorted(wrong, key=lambda w: -len(w[0]))[:3]
    return {"q": "Fill in the right form: \"" + stem_subj + " ___\" (" + forms[0] + ", " + eng + ")",
            "right": right, "wrong": wrong,
            "exp": "The describing word matches the noun. " + english_subj[0].upper() + english_subj[1:] + " (" + stem_subj + ") " + ("are " if subj_pl else "is ")
                   + desc(subj_g, subj_pl) + (", even though the word ends in ות" if subj_g == "m" and subj_pl and stem_subj.endswith("ות") else "")
                   + ", so: " + stem_subj + " " + right + "."}


# ---------- verbs ----------
def verb_q(frame, subj_desc, right_key, forms, eng, inf_after=None):
    """forms: dict m, f, mpl, fpl, inf. frame has ___. right_key is the form that fits."""
    names = {"m": "masculine singular", "f": "feminine singular", "mpl": "masculine plural", "fpl": "feminine plural"}
    right = forms[right_key]
    cands = []
    for k in ("inf", "m", "f", "mpl", "fpl"):
        v = forms[k]
        if k == right_key or v == right or v in [c[0] for c in cands]:
            continue
        if k == "inf":
            why = "That's the infinitive (to " + eng + "). Use it only after a word like רוצה, צריך, אוהב or יכול."
        elif right_key == "inf":
            why = v + " is the present tense. After " + inf_after + " the next verb is the infinitive."
        else:
            why = v + " is " + names[k] + "; " + subj_desc + "."
        cands.append([v, why])
    cands.sort(key=lambda w: -len(w[0]))
    wrong = cands[:3]
    if right_key == "inf":
        exp = "After " + inf_after + " comes the infinitive: " + right + "."
    else:
        exp = "No רוצה/צריך/אוהב/יכול before it, so use the present tense that matches the subject: " + right + "."
    return {"q": "Fill in the verb (" + forms["inf"] + "): \"" + frame + "\"", "right": right, "wrong": wrong, "exp": exp}


# ---------- meaning in a sentence ----------
def mean_q(word, sentence, eng, pool):
    """English meaning of a word in a sentence. Wrong choices: other words' meanings, at least one as long as the answer."""
    pick = pick_wrong(eng, [p for p in pool if p[0] != word])
    wrong = [[p[1], "That's " + p[0] + "."] for p in pick]
    return {"q": "What does \"" + word + "\" mean here? \"" + sentence + "\"", "right": eng, "wrong": wrong,
            "exp": word + " = " + eng + "."}


def pick_wrong(e, others):
    """Three distractor meanings: one at least as long as the answer, two of nearby length."""
    others = [p for p in others if p[1] != e]
    longer = sorted([p for p in others if len(p[1]) >= len(e)], key=lambda p: len(p[1]))
    rest = sorted([p for p in others if p not in longer[:1]], key=lambda p: abs(len(p[1]) - len(e)))
    return (longer[:1] + rest)[:3]


def check_len(term, a, strict=False):
    r = len(a["right"]); m = max(len(w[0]) for w in a["wrong"])
    assert r <= m, (term, a["right"], [w[0] for w in a["wrong"]])


# ======================================================================================
# UNIT 7
# ======================================================================================
U7_HOUSE = [  # (sg, pl, g, eng, engpl, N for the applied question)
    ("ארון", "ארונות", "m", "closet", "closets", 4),
    ("חלון", "חלונות", "m", "window", "windows", 3),
    ("כיסא", "כיסאות", "m", "chair", "chairs", 6),
    ("קיר", "קירות", "m", "wall", "walls", 4),
    ("מדף", "מדפים", "m", "shelf", "shelves", 2),
    ("מטבח", "מטבחים", "m", "kitchen", "kitchens", 1),
    ("שטיח", "שטיחים", "m", "rug", "rugs", 5),
    ("אור", "אורות", "m", "light", "lights", 8),
    ("דירה", "דירות", "f", "apartment", "apartments", 2),
    ("מיטה", "מיטות", "f", "bed", "beds", 3),
    ("ספה", "ספות", "f", "sofa", "sofas", 8),
    ("מקלחת", "מקלחות", "f", "shower", "showers", 1),
    ("אמבטיה", "אמבטיות", "f", "bathtub", "bathtubs", 5),
]
U7_HOUSE_CTX = [  # (term, eng, gender note, sentence)
    ("סלון", "living room", "", "בסלון שלנו יש שלוש ספות."),
    ("חדר אוכל", "dining room", "", "בחדר האוכל יש שולחן ושישה כיסאות."),
    ("שירותים", "bathroom (toilet)", "", "סליחה, איפה השירותים?"),
]
U7_PEOPLE = [
    ("אח", "אחים", "m", "brother", "brothers", 2),
    ("אחות", "אחיות", "f", "sister", "sisters", 2),
    ("בן", "בנים", "m", "son", "sons", 3),
    ("בת", "בנות", "f", "daughter", "daughters", 4),
    ("הורה", "הורים", "m", "parent", "parents", 2),
    ("חודש", "חודשים", "m", "month", "months", 9),
    ("דבר", "דברים", "m", "thing", "things", 7),
    ("צבע", "צבעים", "m", "color", "colors", 10),
    ("ציון", "ציונים", "m", "grade (on a test)", "grades", 6),
    ("ציור", "ציורים", "m", "drawing, painting", "drawings", 7),
    ("פרסומת", "פרסומות", "f", "ad (advertisement)", "ads", 9),
    ("עץ", "עצים", "m", "tree", "trees", 8),
    ("פרח", "פרחים", "m", "flower", "flowers", 10),
]
U7_PEOPLE_CTX = [
    ("אמת", "truth", "feminine", "זאת האמת!"),
    ("בלגן", "mess", "masculine", "אני שונא בלגן בחדר שלי."),
    ("כסף", "money", "", "היא צריכה לשלם כסף."),
    ("סדר", "order (tidiness)", "", "אנחנו שומרים על הסדר."),
    ("זמן", "time", "masculine; plural זמנים", "אין לי זמן היום."),
]
U7_COLORS = [  # (m, f, mpl, fpl, eng, subject, g, pl, english subject)
    ("אדום", "אדומה", "אדומים", "אדומות", "red", "הספה", "f", False, "the sofa"),
    ("ורוד", "ורודה", "ורודים", "ורודות", "pink", "המדפים", "m", True, "the shelves"),
    ("ירוק", "ירוקה", "ירוקים", "ירוקות", "green", "הקירות", "m", True, "the walls"),
    ("כחול", "כחולה", "כחולים", "כחולות", "blue", "המיטות", "f", True, "the beds"),
    ("לבן", "לבנה", "לבנים", "לבנות", "white", "הארונות", "m", True, "the closets"),
    ("סגול", "סגולה", "סגולים", "סגולות", "purple", "השטיח", "m", False, "the rug"),
    ("צהוב", "צהובה", "צהובים", "צהובות", "yellow", "הפרחים", "m", True, "the flowers"),
    ("שחור", "שחורה", "שחורים", "שחורות", "black", "החלונות", "m", True, "the windows"),
    ("חום", "חומה", "חומים", "חומות", "brown", "האמבטיה", "f", False, "the bathtub"),
    ("כתום", "כתומה", "כתומים", "כתומות", "orange", "הספות", "f", True, "the sofas"),
]
OLD = ("יָשָׁן", "יְשָׁנָה", "יְשָׁנִים", "יְשָׁנוֹת")
U7_ADJ = [
    ("חשוב", "חשובה", "חשובים", "חשובות", "important", "הציונים", "m", True, "the grades"),
    ("הפוך", "הפוכה", "הפוכים", "הפוכות", "upside down", "המיטה", "f", False, "the bed"),
    OLD + ("old (not new)", "האמבטיה", "f", False, "the bathtub"),
    ("מודרני", "מודרנית", "מודרניים", "מודרניות", "modern", "הדירה", "f", False, "the apartment"),
    ("משוגע", "משוגעת", "משוגעים", "משוגעות", "crazy", "הצבעים", "m", True, "the colors"),
    ("נוח", "נוחה", "נוחים", "נוחות", "comfortable", "הכיסאות", "m", True, "the chairs"),
    ("נחמד", "נחמדה", "נחמדים", "נחמדות", "nice", "ההורים", "m", True, "the parents"),
    ("קשה", "קשה", "קשים", "קשות", "difficult, hard", "החודשים", "m", True, "the months"),
]
# (inf, m, f, mpl, fpl, eng, frame, subject description, right key, helper word if infinitive)
U7_VERBS = [
    ("לשלם", "משלם", "משלמת", "משלמים", "משלמות", "pay", "דנה ___ עבור הספרים.", "דנה is one girl", "f", None),
    ("לעבור", "עובר", "עוברת", "עוברים", "עוברות", "move (to a new place), pass", "אנחנו רוצים ___ לדירה חדשה.", "", "inf", "רוצים"),
    ("לספר", "מספר", "מספרת", "מספרים", "מספרות", "tell", "הוא ___ לחברים שלו על המשפחה.", "הוא is one boy", "m", None),
    ("לצייר", "מצייר", "מציירת", "מציירים", "מציירות", "draw", "את אוהבת ___ פרחים?", "", "inf", "אוהבת"),
    ("לשנוא", "שונא", "שונאת", "שונאים", "שונאות", "hate", "יוסי ___ בלגן בחדר שלו.", "יוסי is one boy", "m", None),
    ("למצוא", "מוצא", "מוצאת", "מוצאים", "מוצאות", "find", "היא רוצה ___ דירה מודרנית.", "", "inf", "רוצה"),
    ("לזרוק", "זורק", "זורקת", "זורקים", "זורקות", "throw (away)", "הם ___ דברים ישנים.", "הם is masculine plural", "mpl", None),
    ("לשמור", "שומר", "שומרת", "שומרים", "שומרות", "keep, guard", "את ___ על הסדר בחדר?", "את is you (one girl)", "f", None),
    ("להזמין", "מזמין", "מזמינה", "מזמינים", "מזמינות", "invite, order", "אמא ___ ספה חדשה.", "אמא is one woman", "f", None),
    ("לסדר", "מסדר", "מסדרת", "מסדרים", "מסדרות", "tidy, put in order", "הוא צריך ___ את הארון.", "", "inf", "צריך"),
    ("לבקש", "מבקש", "מבקשת", "מבקשים", "מבקשות", "ask for, request", "הבנות ___ כסף מאבא.", "הבנות is feminine plural", "fpl", None),
    ("למכור", "מוכר", "מוכרת", "מוכרים", "מוכרות", "sell", "אבא ___ את הספה.", "אבא is one man", "m", None),
    ("לצבוע", "צובע", "צובעת", "צובעים", "צובעות", "paint (color a surface)", "אנחנו ___ את החדר מחדש.", "אנחנו here is a mixed group (masculine plural)", "mpl", None),
    ("לשים", "שם", "שמה", "שמים", "שמות", "put", "היא ___ את הספרים על המדף.", "היא is one girl", "f", None),
    ("להסתכל", "מסתכל", "מסתכלת", "מסתכלים", "מסתכלות", "look at (ב… or על…)", "הם אוהבים ___ על הציורים.", "", "inf", "אוהבים"),
]
U7_VARIOUS = [  # (term, eng, sentence)
    ("אף פעם (לא)", "never", "אני אף פעם לא זורק דברים."),
    ("בדיוק", "exactly", "השעה בדיוק שלוש."),
    ("כזה / כזאת", "like this, such a", "אני רוצה ספה כזאת!"),
    ("כמה עולה?", "how much is it?", "כמה עולה הספה הזאת?"),
    ("לבד", "alone", "הוא גר לבד בדירה."),
    ("מחדש", "anew, over again", "אנחנו צובעים את החדר מחדש."),
    ("למשל", "for example", "אני אוהבת צבעים, למשל כחול וירוק."),
]


def noun_rows(rows, ctx):
    cards, asks = [], {}
    for sg, pl, g, eng, engpl, n in rows:
        defi = eng[0].upper() + eng[1:] + "; a " + GN[g] + " noun" + (" (its plural ends in ות, but it stays masculine)" if g == "m" and pl.endswith("ות") else "") + "."
        cards.append((sg, defi, "pl. " + pl + " · " + GN[g]))
        stem = "How do you say \"" + EN_NUM[n] + " " + (eng if n == 1 else engpl) + "\"?"
        asks[sg] = [phrase_q(stem.replace(" (on a test)", "").replace(" (advertisement)", "").replace(", painting", ""), n, sg, pl, g)]
    return cards, asks


def ctx_rows(rows, pool):
    cards, asks = [], {}
    for term, eng, note, sent in rows:
        cards.append((term, eng[0].upper() + eng[1:] + ".", note))
        asks[term] = [mean_q(term, sent, eng, pool)]
    return cards, asks


def adj_rows(rows):
    cards, asks = [], {}
    for m, f, mp, fp, eng, subj, g, pl, esubj in rows:
        defi = eng[0].upper() + eng[1:] + " (a describing word: it comes after the noun and matches it)."
        if m == OLD[0]:
            defi = "Old (not new). Same letters as the verb sleeps, יָשֵׁן; the vowels tell them apart."
        cards.append((m, defi, f + " · " + mp + " · " + fp))
        asks[m] = [adj_q(subj, g, pl, (m, f, mp, fp), eng, esubj)]
    return cards, asks


def verb_rows(rows):
    cards, asks = [], {}
    for inf, m, f, mp, fp, eng, frame, sd, rk, helper in rows:
        same = " (the same for masculine and feminine)" if m == f else ""
        cards.append((inf, "To " + eng + ". Present: " + m + " / " + f + same + ".", m + " · " + f + " · " + mp + " · " + fp))
        asks[inf] = [verb_q(frame, sd, rk, {"inf": inf, "m": m, "f": f, "mpl": mp, "fpl": fp}, eng.split(" (")[0].split(",")[0], helper)]
    return cards, asks


def various_rows(rows, pool):
    cards, asks = [], {}
    for term, eng, sent in rows:
        cards.append((term, eng[0].upper() + eng[1:] + ".", ""))
        word = term.split(" (")[0].split(" / ")[-1] if "/" in term else term.split(" (")[0]
        asks[term] = [mean_q(word if word in sent else term.split(" (")[0], sent, eng, pool)]
    return cards, asks


def q_of(stem, right, wrong, exp):
    return {"q": stem, "right": right, "wrong": wrong, "exp": exp}


# Number cards (one card per form) and the grammar deck
NUM_CTX = {  # (n, g): (frame, english, sg, pl)
    (1, "m"): ("במטבח יש ___.", "one table", "שולחן", "שולחנות"),
    (1, "f"): ("בדירה החדשה יש ___.", "one balcony", "מרפסת", "מרפסות"),
    (2, "m"): ("בסלון יש ___.", "two rugs", "שטיח", "שטיחים"),
    (2, "f"): ("בבית שלנו יש ___.", "two showers", "מקלחת", "מקלחות"),
    (3, "m"): ("בחדר שלי יש ___.", "three closets", "ארון", "ארונות"),
    (3, "f"): ("בסלון שלנו יש ___.", "three sofas", "ספה", "ספות"),
    (4, "m"): ("בדירה החדשה יש ___ גדולים.", "four windows", "חלון", "חלונות"),
    (4, "f"): ("במשפחה שלי יש ___.", "four daughters", "בת", "בנות"),
    (5, "m"): ("במטבח יש ___.", "five chairs", "כיסא", "כיסאות"),
    (5, "f"): ("בעיתון יש ___.", "five ads", "פרסומת", "פרסומות"),
    (6, "m"): ("בבית שלנו יש ___.", "six rooms", "חדר", "חדרים"),
    (6, "f"): ("בבניין יש ___.", "six apartments", "דירה", "דירות"),
    (7, "m"): ("על המדף יש ___.", "seven drawings", "ציור", "ציורים"),
    (7, "f"): ("בחנות יש ___.", "seven beds", "מיטה", "מיטות"),
    (8, "m"): ("על המדף יש ___.", "eight flowers", "פרח", "פרחים"),
    (8, "f"): ("במלון יש ___.", "eight bathtubs", "אמבטיה", "אמבטיות"),
    (9, "m"): ("בכיתה יש ___.", "nine students (boys)", "תלמיד", "תלמידים"),
    (9, "f"): ("בבית הספר יש ___.", "nine showers", "מקלחת", "מקלחות"),
    (10, "m"): ("בגינה יש ___.", "ten trees", "עץ", "עצים"),
    (10, "f"): ("בכיתה יש ___.", "ten students (girls)", "תלמידה", "תלמידות"),
}


def number_rows():
    cards, asks = [], {}
    for n in range(1, 11):
        for g in ("m", "f"):
            w = num(n, g)
            if n == 1:
                d = "One, the " + GN[g] + " form. It comes after the noun."
            elif n == 8:
                d = "Eight with " + GN[g] + " nouns: " + ("shmona (vowel ָ at the end)." if g == "m" else "shmone (vowel ֶ at the end).")
            else:
                d = EN_NUM[n].capitalize() + ", the form for " + GN[g] + " nouns" + (" (it ends in ה)." if g == "m" and n > 2 else ".")
            ex = {"m": "e.g. ", "f": "e.g. "}[g]
            frame, eng, sg, pl = NUM_CTX[(n, g)]
            hook = ex + (sg + " " + w if n == 1 else w + " " + pl)
            cards.append((w, d, hook))
            asks[w] = [phrase_q("Fill in: \"" + frame + "\" (" + eng + ")", n, sg, pl, g)]
    # שתיים
    cards.append(("שתיים", "Two said on its own: counting (אחת, שתיים, שלוש) or the hour (two o'clock). Before a noun use שני or שתי.", "השעה שתיים = it's two o'clock"))
    asks["שתיים"] = [q_of("It's 2:00. Which completes \"השעה ___\"?", "שתיים",
                         [["שתי", "שתי goes right before a feminine noun (שתי מיטות), never on its own."],
                          ["שני", "שני goes right before a masculine noun (שני חדרים)."],
                          ["שתי שעות", "That's not how you say two o'clock (and two hours is שעתיים)."]],
                         "For the hour, or counting, two on its own is שתיים.")]
    return cards, asks


def grammar_rows():
    cards, asks = [], {}
    cards.append(("The ה ending on a number", "Marks the masculine form, used with masculine nouns: שלושה חלונות, but שלוש מיטות.", "ה = masculine noun"))
    asks["The ה ending on a number"] = [phrase_q("Fill in: \"בבית שלנו יש (6) ___ ו־(2) מקלחות.\" (rooms)", 6, "חדר", "חדרים", "m")]
    cards.append(("Where one goes", "One (אחד/אחת) comes after the noun: חדר אחד, מיטה אחת. Every other number comes before the noun.", "number 1 after, the rest before"))
    asks["Where one goes"] = [phrase_q("Fill in: \"בדירה החדשה יש (4) חלונות גדולים ו___.\" (one balcony; מרפסת is feminine)", 1, "מרפסת", "מרפסות", "f")]
    cards.append(("חלונות, ארונות, כיסאות, קירות", "Masculine nouns whose plural ends in ות. They still take masculine numbers and describing words: שלושה חלונות גדולים.", "ות ≠ always feminine"))
    asks["חלונות, ארונות, כיסאות, קירות"] = [q_of("Which is right for \"four big windows\"?", "ארבעה חלונות גדולים",
        [["ארבע חלונות גדולות", "חלון is masculine: the ות plural doesn't make it feminine."],
         ["ארבעה חלונות גדולות", "The number is right, but the describing word must be masculine too: גדולים."],
         ["ארבע חלונות גדולים", "The describing word is right, but the number must be masculine: ארבעה."]],
        "חלון is masculine, so both the number and the describing word are masculine.")]
    cards.append(("Describing word after the noun", "The describing word comes after the noun and matches it in gender and number: כיסא נוח, ספה נוחה, חלונות גדולים, מיטות גדולות.", "noun first, then it matches"))
    asks["Describing word after the noun"] = [q_of("Which means \"a comfortable sofa\"?", "ספה נוחה",
        [["ספה נוח", "ספה is feminine, so the describing word takes ה: נוחה."],
         ["נוחה ספה", "In Hebrew the describing word comes after the noun."],
         ["נוח ספה", "Wrong order and wrong gender."]],
        "Noun first, then the describing word in the same gender: ספה נוחה.")]
    cards.append(("ה on both words", "When the noun has ה (the), the describing word gets ה too: הספה הלבנה, הכיסאות הכחולים.", "the sofa the white"))
    asks["ה on both words"] = [q_of("Which means \"the white sofa\"?", "הספה הלבנה",
        [["הספה לבנה", "Without the second ה this is a sentence: the sofa is white."],
         ["ספה הלבנה", "The noun needs ה too."],
         ["הספה הלבנות", "לבנות is plural; there is one sofa: הלבנה."]],
        "Both the noun and the describing word take ה: הספה הלבנה.")]
    cards.append(("Infinitive after רוצה, צריך, אוהב, יכול", "After want, need, like or can, the next verb is the infinitive (the ל־ form): אני רוצה לסדר את החדר.", "want/need/like/can → ל…"))
    asks["Infinitive after רוצה, צריך, אוהב, יכול"] = [q_of("Which completes \"היא צריכה ___ כסף.\" (to pay)?", "לשלם",
        [["משלמת", "That's present tense. After צריכה the next verb is the infinitive."],
         ["משלמים", "Present tense and plural; after צריכה use the infinitive."],
         ["משלם", "Present tense, masculine; after צריכה use the infinitive."]],
        "After צריכה comes the infinitive: היא צריכה לשלם כסף.")]
    cards.append(("Present tense", "Has four forms that match who is doing it: masculine, feminine, masculine plural, feminine plural (מסדר, מסדרת, מסדרים, מסדרות).", "match the subject"))
    asks["Present tense"] = [verb_q("דנה ומיכל ___ את החדר.", "דנה ומיכל are two girls (feminine plural)", "fpl",
                                    {"inf": "לסדר", "m": "מסדר", "f": "מסדרת", "mpl": "מסדרים", "fpl": "מסדרות"}, "tidy", None)]
    # של
    shel = [("שלי", "my, mine", "This is my room", "זה החדר ___.", "שלי"),
            ("שלך", "your, yours (one person: שלךָ to a boy, שלךְ to a girl)", "Is this your sofa?", "זאת הספה ___?", "שלך"),
            ("שלו", "his", "This is Yossi's room. It's his room.", "זה החדר ___ (Yossi's).", "שלו"),
            ("שלה", "her, hers", "Dana's closet: the closet is hers.", "הארון ___ (Dana's).", "שלה"),
            ("שלנו", "our, ours", "In our living room there are three sofas.", "בסלון ___ יש שלוש ספות.", "שלנו"),
            ("שלכם / שלכן", "your, yours (more than one person)", "Is this your (plural) apartment?", "זאת הדירה ___? (asking a family)", "שלכם"),
            ("שלהם / שלהן", "their, theirs", "The parents' apartment: their apartment.", "הדירה ___ (the parents').", "שלהם")]
    allshel = ["שלי", "שלך", "שלו", "שלה", "שלנו", "שלכם", "שלהם"]
    who = {"שלי": "I/me", "שלך": "you (one person)", "שלו": "he/him", "שלה": "she/her", "שלנו": "we/us", "שלכם": "you (more than one)", "שלהם": "they/them"}
    for term, eng, _, frame, right in shel:
        cards.append((term, eng[0].upper() + eng[1:] + ". It comes after the noun: " + frame.replace("___", right).split(" (")[0], ""))
        wr = [w for w in allshel if w != right]
        wr = sorted(wr, key=lambda w: -len(w))
        pick = [wr[0]] + [w for w in wr[1:] if len(w) <= len(right)][:2]
        if len(pick) < 3:
            pick = wr[:3]
        asks[term] = [q_of("Fill in: \"" + frame + "\"", right, [[w, w + " belongs to " + who[w] + "."] for w in pick], right + " = " + eng.split(" (")[0] + ".")]
    return cards, asks


# ======================================================================================
# UNIT 8
# ======================================================================================
U8_NOUNS = [
    ("ארוחה", "ארוחות", "f", "meal", "meals", 3),
    ("ארץ", "ארצות", "f", "country, land", "countries", 2),
    ("דקה", "דקות", "f", "minute", "minutes", 10),
    ("הופעה", "הופעות", "f", "show, performance", "shows", 2),
    ("להקה", "להקות", "f", "band", "bands", 4),
    ("כרטיס", "כרטיסים", "m", "ticket", "tickets", 2),
    ("לוח", "לוחות", "m", "board", "boards", 3),
    ("מבוגר", "מבוגרים", "m", "adult", "adults", 5),
    ("מיץ", "מיצים", "m", "juice", "juices", 1),
    ("עלה", "עלים", "m", "leaf", "leaves", 8),
    ("עץ", "עצים", "m", "tree", "trees", 6),
    ("ראש", "ראשים", "m", "head", "heads", 1),
]
U8_CTX = [
    ("אביב", "spring (season)", "", "באביב יש הרבה פרחים."),
    ("ארוחת ערב", "dinner", "", "אמא מכינה ארוחת ערב."),
    ("דרך", "way, road", "", "אני בדרך הביתה."),
    ("התעמלות", "exercise, gym (class)", "", "יש לי התעמלות אחר הצהריים."),
    ("כניסת שבת", "the start of Shabbat", "", "כניסת שבת היום בארבע וחצי."),
    ("מוצאי שבת", "Saturday night", "", "במוצאי שבת אנחנו יוצאים להופעה."),
    ("מודיעין", "information desk", "", "המודיעין בתחנה המרכזית סגור."),
    ("פתיחה", "opening", "", "הפתיחה של ההופעה בשמונה."),
    ("צהריים", "noon, midday", "", "אני אוכל בצהריים."),
    ("אחר הצהריים", "afternoon", "", "אחר הצהריים הוא מתעמל."),
    ("רוסית", "Russian (language)", "", "סבתא שלי מדברת רוסית."),
    ("תחנה מרכזית", "central bus station", "", "אני מגיעה לתחנה מרכזית בשבע."),
]
U8_ADJ = [
    ("ארוך", "ארוכה", "ארוכים", "ארוכות", "long", "ההופעה", "f", False, "the show"),
    ("מאוחר", "מאוחרת", "מאוחרים", "מאוחרות", "late", "הארוחה", "f", False, "the meal"),
    ("סגור", "סגורה", "סגורים", "סגורות", "closed", "המודיעין", "m", False, "the information desk"),
    ("פתוח", "פתוחה", "פתוחים", "פתוחות", "open", "החלונות", "m", True, "the windows"),
    ("עייף", "עייפה", "עייפים", "עייפות", "tired", "ההורים", "m", True, "the parents"),
    ("מוקדם", "מוקדמת", "מוקדמים", "מוקדמות", "early", "ההופעות", "f", True, "the shows"),
]
SLEEP = ("לִישׁוֹן", "יָשֵׁן", "יְשֵׁנָה", "יְשֵׁנִים", "יְשֵׁנוֹת")
U8_VERBS = [
    ("לבנות", "בונה", "בונה", "בונים", "בונות", "build", "הם ___ בית חדש.", "הם is masculine plural", "mpl", None),
    ("לצאת", "יוצא", "יוצאת", "יוצאים", "יוצאות", "go out", "במוצאי שבת אנחנו ___ להופעה.", "אנחנו here is a mixed group (masculine plural)", "mpl", None),
    SLEEP + ("sleep", "סבא ___ בסלון.", "סבא is one man", "m", None),
    ("להגיע", "מגיע", "מגיעה", "מגיעים", "מגיעות", "arrive", "דנה ___ לתחנה המרכזית.", "דנה is one girl", "f", None),
    ("להכין", "מכין", "מכינה", "מכינים", "מכינות", "prepare, make", "אמא ___ ארוחת ערב.", "אמא is one woman", "f", None),
    ("להסביר", "מסביר", "מסבירה", "מסבירים", "מסבירות", "explain", "המורה רוצה ___ את השיעור.", "", "inf", "רוצה"),
    ("להצטער", "מצטער", "מצטערת", "מצטערים", "מצטערות", "be sorry", "דני ___, הוא לא יכול לבוא.", "דני is one boy", "m", None),
    ("להצליח", "מצליח", "מצליחה", "מצליחים", "מצליחות", "succeed (ב…)", "הן רוצות ___ במבחן.", "", "inf", "רוצות"),
    ("להתעמל", "מתעמל", "מתעמלת", "מתעמלים", "מתעמלות", "work out, exercise", "אחר הצהריים הוא ___.", "הוא is one boy", "m", None),
    ("להיגמר", "נגמר", "נגמרת", "נגמרים", "נגמרות", "end, be over", "ההופעה ___ בעשר.", "הופעה is feminine singular", "f", None),
    ("לקום", "קם", "קמה", "קמים", "קמות", "get up", "בדרך כלל היא ___ בשבע.", "היא is one girl", "f", None),
    ("לרוץ", "רץ", "רצה", "רצים", "רצות", "run", "הם ___ מהר.", "הם is masculine plural", "mpl", None),
    ("לשתות", "שותה", "שותה", "שותים", "שותות", "drink", "אני רוצה ___ מיץ.", "", "inf", "רוצה"),
]
U8_VARIOUS = [
    ("בדרך כלל", "usually", "בדרך כלל אני קם בשבע."),
    ("בקשר ל־", "regarding, about", "יש לי שאלה בקשר למבחן."),
    ("השבוע", "this week", "השבוע יש לי מבחן."),
    ("כה", "so, thus", "למה אתה כה עייף?"),
    ("מאין?", "from where?", "מאין אתה?"),
    ("מהר", "quickly, fast", "הוא רץ מהר."),
    ("קצת", "a little", "אני קצת עייפה."),
]


def time_rows():
    cards, asks = [], {}
    cards.append(("Telling time", "The hour uses the feminine numbers (no ה): שלוש, ארבע, חמש… because שעה (hour) is feminine.", "השעה שלוש, not שלושה"))
    asks["Telling time"] = [q_of("It's 5:00. Which completes \"השעה ___\"?", "חמש",
        [["חמישה", "That's the masculine form. Time uses the feminine numbers."],
         ["חמש שעות", "That means five hours, a length of time."],
         ["חמישה שעות", "Masculine number, and it means hours, not five o'clock."]], "Time uses feminine numbers: השעה חמש.")]
    cards.append(("רבע", "A quarter (of an hour): 15 minutes.", "שלוש ורבע · רבע לארבע"))
    asks["רבע"] = [q_of("Which time is \"שבע ורבע\"?", "7:15", [["7:45", "That's רבע לשמונה."], ["7:30", "That's שבע וחצי."], ["6:45", "That's רבע לשבע."]], "ו + רבע = a quarter past: 7:15.")]
    cards.append(("חצי", "Half (of an hour): 30 minutes.", "שלוש וחצי"))
    asks["חצי"] = [q_of("Which time is \"תשע וחצי\"?", "9:30", [["9:15", "That's תשע ורבע."], ["8:30", "That's שמונה וחצי."], ["9:45", "That's רבע לעשר."]], "ו + חצי = half past: 9:30.")]
    cards.append(("שלוש ורבע", "3:15 (a quarter past three).", "ו = and (past the hour)"))
    asks["שלוש ורבע"] = [q_of("How do you say 4:15?", "ארבע ורבע", [["רבע לארבע", "That's 3:45."], ["ארבעה ורבע", "Time uses the feminine number: ארבע."], ["ארבע וחצי", "That's 4:30."]], "4:15 = ארבע ורבע.")]
    cards.append(("שלוש וחצי", "3:30 (half past three).", ""))
    asks["שלוש וחצי"] = [q_of("How do you say 10:30?", "עשר וחצי", [["עשרה וחצי", "Time uses the feminine number: עשר."], ["חצי לעשר", "Hebrew doesn't say \"half to\"; 10:30 is עשר וחצי."], ["עשר ורבע", "That's 10:15."]], "10:30 = עשר וחצי.")]
    cards.append(("רבע לארבע", "3:45 (a quarter to four).", "ל = to (the next hour)"))
    asks["רבע לארבע"] = [q_of("How do you say 6:45?", "רבע לשבע", [["רבע לשש", "That's 5:45."], ["שש ורבע", "That's 6:15."], ["רבע לשבעה", "Time uses the feminine number: שבע."]], "A quarter to seven: רבע לשבע.")]
    cards.append(("שעתיים", "Two hours (a length of time).", "not שתי שעות"))
    asks["שעתיים"] = [q_of("\"The show is two hours long.\" Which fits: \"ההופעה ארוכה ___\"?", "שעתיים", [["שתיים", "שתיים is two o'clock, a time, not a length of time."], ["שתי שעות", "Hebrew uses one word for two hours: שעתיים."], ["שעה שתיים", "That's two o'clock."]], "Two hours = שעתיים.")]
    cards.append(("יָשֵׁן", "Sleeps, is sleeping (masculine). Same letters as the describing word old, יָשָׁן; the vowels tell them apart.", "יָשֵׁן = sleeps · יָשָׁן = old"))
    asks["יָשֵׁן"] = [q_of("Which word means \"is sleeping\" in \"הילד ___ בחדר שלו\"?", "יָשֵׁן",
        [["יָשָׁן", "With these vowels it means old."], ["יְשֵׁנָה", "Sleeping, but feminine; הילד is a boy."], ["יְשָׁנָה", "Old, feminine."]],
        "Sleeps (m) = יָשֵׁן (yashen); old (m) = יָשָׁן (yashan).")]
    return cards, asks


# ======================================================================================
# writing helpers
# ======================================================================================
def cards_md(decks):
    out = []
    for i, (name, intro, sections) in enumerate(decks, 1):
        out.append("# Deck " + str(i) + ": " + name + "\n\n> " + intro + "\n")
        for sname, sintro, rows in sections:
            out.append("## " + sname + "\n\n> " + sintro + "\n\n| Term | Definition | Hook |\n|---|---|---|")
            for t, d, h in rows:
                assert "|" not in t + d + h, t
                out.append("| " + t + " | " + d + " | " + h + " |")
            out.append("")
    return "\n".join(out) + "\n"


def write(unit, name, data):
    p = os.path.join(ROOT, unit, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(bidi_md(data) if isinstance(data, str) else json.dumps(bidi(data), ensure_ascii=False, indent=1) + "\n")


def bidi_md(text):
    """cards.md and watch.md: isolate Hebrew in each table cell and each line."""
    out = []
    for line in text.split("\n"):
        if line.startswith("|") and not line.startswith("|---"):
            out.append("|" + "|".join(" " + bidi(c.strip()) + " " if c.strip() else c for c in line.split("|")[1:-1]) + "|")
        elif line.startswith("- (deck") or line.startswith("> "):
            head, rest = (line[:line.index(")") + 1], line[line.index(")") + 1:]) if line.startswith("- (deck") else ("> ", line[2:])
            out.append(head + bidi(rest))
        else:
            out.append(line)
    return "\n".join(out)


def mcq(id, topic, stem, right, wrong, exp, skill="Grammar"):
    """wrong: [[text, why]]. The right answer goes in a fixed rotating slot."""
    r = len(right); m = max(len(w[0]) for w in wrong)
    assert r <= m, (id, right, wrong)
    pos = sum(ord(c) for c in id) % (len(wrong) + 1)
    opts = [w[0] for w in wrong]; whys = [w[1] for w in wrong]
    opts.insert(pos, right); whys.insert(pos, "")
    return {"id": id, "type": "mcq", "skill": skill, "topic": topic, "stem": stem, "options": opts, "ans": pos, "exp": exp, "why": whys}


def from_ask(id, topic, a, skill):
    return mcq(id, topic, a["q"], a["right"], a["wrong"], a["exp"], skill)


def typed(id, topic, title, stem, parts):
    return {"id": id, "type": "frq", "topic": topic, "title": title, "stem": stem, "data": [],
            "parts": [{"k": chr(97 + i), "prompt": p, "model": m, "accept": [m] + extra} for i, (p, m, extra) in enumerate(parts)]}


def saq(id, title, lead, parts):
    return {"id": id, "type": "saq", "title": title, "lead": lead, "parts": [
        {"k": chr(65 + i), "prompt": pr, "skill": "Writing in Hebrew", "model": mo, "earns": ea, "check": ch, "checkLabels": cl}
        for i, (pr, mo, ea, ch, cl) in enumerate(parts)]}


TYPE_TIP = "Type the Hebrew and press Check Answer. Vowels (nikkud) and extra spaces don't matter: type it the way you normally would."


# ======================================================================================
def build_u7():
    house_pool = [(r[0], r[3]) for r in U7_HOUSE] + [(r[0], r[1]) for r in U7_HOUSE_CTX] + [(r[0], r[3]) for r in U7_PEOPLE] + [(r[0], r[1]) for r in U7_PEOPLE_CTX]
    var_pool = [(r[0], r[1]) for r in U7_VARIOUS]
    asks = {}
    c1, a = noun_rows(U7_HOUSE, None); asks.update(a)
    c1b, a = ctx_rows(U7_HOUSE_CTX, house_pool); asks.update(a)
    c2, a = noun_rows(U7_PEOPLE, None); asks.update(a)
    c2b, a = ctx_rows(U7_PEOPLE_CTX, house_pool); asks.update(a)
    c3, a = adj_rows(U7_COLORS); asks.update(a)
    c4, a = adj_rows(U7_ADJ); asks.update(a)
    c5, a = verb_rows(U7_VERBS); asks.update(a)
    c6, a = number_rows(); asks.update(a)
    c7, a = grammar_rows(); asks.update(a)
    c8, a = various_rows(U7_VARIOUS, var_pool + house_pool); asks.update(a)
    for t, l in asks.items():
        for x in l:
            check_len(t, x)
    decks = [
        ("The home", "The rooms and furniture of an apartment. Each card gives the meaning and whether the noun is masculine or feminine, which decides the number and describing word that go with it.", [
            ("Rooms and furniture", "Watch the masculine nouns whose plural ends in ות: ארונות, חלונות, כיסאות, קירות, אורות. They stay masculine.", c1),
            ("Rooms with no plural on your list", "These appear in the reading about Noam's apartment and on the word list.", c1b)]),
        ("Family and things", "Family words and everyday things from the Unit 7 word list.", [
            ("Family and things you can count", "Gender matters when you count them: שני בנים, שתי בנות.", c2),
            ("Words you don't count", "Know their meaning in a sentence.", c2b)]),
        ("Colors", "Colors are describing words: they come after the noun and match it. Each has four forms: masculine, feminine, masculine plural, feminine plural.", [
            ("Colors", "The card shows the masculine form; the hook shows the other three.", c3)]),
        ("Describing words", "More describing words from the list. Same rule: after the noun, matching it in gender and number.", [
            ("Describing words", "ישן has two meanings with different vowels: יָשָׁן (yashan) = old, יָשֵׁן (yashen) = sleeps (Unit 8).", c4)]),
        ("Verbs", "Each verb card gives the infinitive (the ל־ form) and the present tense. The test asks you to pick between them and to match the present tense to the subject.", [
            ("Unit 7 verbs", "After רוצה, צריך, אוהב or יכול use the infinitive; otherwise use the present form that matches the subject.", c5)]),
        ("Numbers 1 to 10", "Every number has a masculine and a feminine form. The form with ה at the end goes with MASCULINE nouns. Eight has the same letters in both, so here it is always shown with vowels.", [
            ("Masculine and feminine numbers", "One comes after the noun; every other number comes before it.", c6)]),
        ("Grammar rules", "The rules the test checks, from your study guide and the review sheet.", [
            ("Rules", "Numbers, describing words, the ה, and infinitive vs. present.", c7[:7]),
            ("Whose is it? (של)", "של + ending = my, your, his… It comes after the noun: החדר שלי.", c7[7:])]),
        ("Useful words", "Short words from the Unit 7 list that show up in sentences.", [
            ("Useful words", "Learn them in a sentence.", c8)]),
    ]
    write("unit-07", "cards.md", cards_md(decks))
    write("unit-07", "asks.json", asks)
    write("unit-07", "scenarios.json", [])
    write("unit-07", "watch.md", "# Watch out\n\nTraps the test likes. Each starts with the deck it belongs to.\n\n" + "\n".join([
        "- (deck 6) Eight is spelled שמונה for both genders. With vowels: " + EIGHT_M + " (shmona) with masculine nouns (" + EIGHT_M + " פרחים), " + EIGHT_F + " (shmone) with feminine nouns (" + EIGHT_F + " מיטות). Without vowels on the test, both look the same.",
        "- (deck 6) Two has three forms: שני before a masculine noun (שני חדרים), שתי before a feminine noun (שתי מיטות), and שתיים on its own (counting, or השעה שתיים = two o'clock).",
        "- (deck 6) The ה at the end of a number means MASCULINE, not feminine: שלושה חלונות, שלוש מיטות. It's the opposite of nouns and describing words.",
        "- (deck 6) One goes after the noun (חדר אחד, מיטה אחת); every other number goes before it.",
        "- (deck 1) חלון, ארון, כיסא, קיר and אור are masculine even though their plurals end in ות: שלושה חלונות גדולים, ארונות לבנים.",
        "- (deck 4) ישן: יָשָׁן (yashan) = old, a describing word; יָשֵׁן (yashen) = sleeps, a verb (Unit 8). Both are on your lists.",
        "- (deck 4) קשה is the same for masculine and feminine singular (המבחן קשה, השאלה קשה); only the plurals differ (קשים, קשות).",
        "- (deck 7) After רוצה, צריך, אוהב or יכול, the next verb is the infinitive: אני רוצה לסדר, not אני רוצה מסדרת.",
        "- (deck 5) Your teacher's study guide notes the original test also used מסתכל / מסתכלת · להסתכל (look at), even though it isn't on the review sheets.",
        "- (deck 8) כמה עולה? is written the same for both genders but said עוֹלֶה (oleh) for a masculine thing and עוֹלָה (olah) for a feminine one.",
    ]) + "\n")
    # guide
    num_table = [["Number", "With masculine nouns", "With feminine nouns"]] + [[str(n), num(n, "m"), num(n, "f")] for n in range(1, 11)]
    verb_table = [["Infinitive", "Meaning", "m", "f", "m pl", "f pl"]] + [[v[0], v[5].split(" (")[0], v[1], v[2], v[3], v[4]] for v in U7_VERBS]
    adj_table = [["m", "f", "m pl", "f pl", "Meaning"]] + [[r[0], r[1], r[2], r[3], r[4]] for r in U7_COLORS + U7_ADJ]
    pres_inf = [["Present tense (matches the subject)", "Infinitive (after רוצה, צריך, אוהב, יכול)"],
                ["אני מסדרת את החדר.", "אני רוצה לסדר את החדר."], ["הוא מצייר ציור.", "הוא אוהב לצייר."],
                ["היא משלמת כסף.", "היא צריכה לשלם כסף."], ["אנחנו שומרים על הסדר.", "אנחנו רוצים לשמור על הסדר."]]
    endings = [["Who", "Ending", "Example"], ["he (m)", "no ending", "מסדר"], ["she (f)", "ת or ה", "מסדרת · מזמינה"],
               ["they (m)", "ים", "מסדרים"], ["they (f)", "ות", "מסדרות"]]
    agree = [["With a masculine noun", "With a feminine noun"], ["כיסא נוח", "ספה נוחה"], ["חדר מודרני", "דירה מודרנית"],
             ["חלונות גדולים", "מיטות גדולות"], ["ארון לבן", "אמבטיה לבנה"]]
    four = [["m", "f", "m pl", "f pl"], ["אדום", "אדומה", "אדומים", "אדומות"], ["מודרני", "מודרנית", "מודרניים", "מודרניות"],
            ["קשה", "קשה", "קשים", "קשות"], list(OLD)]
    clock = [["Hebrew", "Time"], ["שלוש ורבע", "3:15"], ["שלוש וחצי", "3:30"], ["רבע לארבע", "3:45"], ["שלוש ועשרים דקות", "3:20"], ["שעתיים", "two hours"]]
    shel_table = [["Form", "Meaning"], ["שלי", "my"], ["שלך", "your (one person)"], ["שלו", "his"], ["שלה", "her"], ["שלנו", "our"], ["שלכם / שלכן", "your (more than one)"], ["שלהם / שלהן", "their"]]
    guide = {"flows": [
        {"id": "F1", "title": "Picking the number", "deck": 6, "steps": ["Find the noun and its gender (check the card: ות doesn't always mean feminine)", "Masculine noun: the number with ה (שלושה)", "Feminine noun: the number without ה (שלוש)", "Eight: " + EIGHT_M + " (m) / " + EIGHT_F + " (f)", "One goes after the noun; 2 to 10 go before it"]},
        {"id": "F2", "title": "Picking the verb form", "deck": 5, "steps": ["Is there רוצה, צריך, אוהב or יכול before the blank?", "Yes: write the infinitive (ל…): רוצה לסדר", "No: present tense", "Match the subject: מסדר (he), מסדרת (she), מסדרים (they m), מסדרות (they f)"]},
        {"id": "F3", "title": "Picking the describing word", "deck": 3, "steps": ["Find the noun it describes", "Gender: check the card (חלונות, ארונות, כיסאות, קירות are masculine)", "Singular or plural?", "Pick the form: ­— / ה / ים / ות", "If the noun has ה (the) and it's a phrase, add ה: הספה הלבנה"]}],
        "tables": [{"title": "Numbers 1 to 10", "rows": num_table}, {"title": "Present tense vs. infinitive", "rows": pres_inf},
                   {"title": "Present tense endings", "rows": endings}, {"title": "Describing word agrees with the noun", "rows": agree},
                   {"title": "The four forms of a describing word", "rows": four}, {"title": "Unit 7 verbs", "rows": verb_table},
                   {"title": "Unit 7 describing words", "rows": adj_table}, {"title": "Whose? (של)", "rows": shel_table}],
        "cheat": [
            {"title": "Big ideas", "kind": "list", "items": [
                "Every noun has a gender, and the number, describing word and verb around it all match that gender.",
                "Numbers 3–10 look backwards: the form with ה goes with masculine nouns.",
                "A describing word comes after its noun and copies its gender, number and ה.",
                "After רוצה / צריך / אוהב / יכול the next verb is the infinitive (ל…); otherwise it's present tense matched to the subject."]},
            {"title": "What the test asks (your teacher's guide)", "kind": "list", "items": [
                "Numbers 1–10 in masculine and feminine, matched to the noun.",
                "The English meaning of every noun, describing word, verb and useful word.",
                "Present tense vs. infinitive (שם הפועל), matched to person and gender.",
                "Completing sentences: the right word, singular/plural, masculine/feminine.",
                "Writing full Hebrew sentences with the new words."]},
            {"title": "Numbers", "kind": "table", "rows": num_table},
            {"title": "Examples", "kind": "list", "items": ["שלושה חלונות · שלוש מיטות · שני כיסאות · שתי דירות · שולחן אחד · מרפסת אחת"]},
            {"title": "Number rules", "kind": "list", "items": [
                "The number with ה goes with MASCULINE nouns: שלושה חלונות, שלוש מיטות.",
                "Eight: " + EIGHT_M + " (shmona) masculine, " + EIGHT_F + " (shmone) feminine.",
                "One goes after the noun: חדר אחד, מיטה אחת. 2–10 go before it.",
                "Two: שני (m) / שתי (f) before a noun; שתיים alone (השעה שתיים).",
                "Masculine with ות plural: חלונות, ארונות, כיסאות, קירות, אורות."]},
            {"title": "Present tense vs. infinitive", "kind": "table", "rows": pres_inf},
            {"title": "Present tense endings", "kind": "list", "items": ["he: no ending (מסדר) · she: ת or ה (מסדרת, מזמינה) · they m: ים (מסדרים) · they f: ות (מסדרות)"]},
            {"title": "Describing word agrees with the noun", "kind": "table", "rows": agree},
            {"title": "The four forms (m · f · m pl · f pl)", "kind": "table", "rows": four},
            {"title": "Telling time", "kind": "table", "rows": clock},
            {"title": "Time rule", "kind": "list", "items": ["Hours use the FEMININE numbers: השעה שלוש, השעה שתיים.", "Noon = צהריים · afternoon = אחר הצהריים · Saturday night = מוצאי שבת"]},
            {"title": "Describing words", "kind": "list", "items": [
                "After the noun, matching it: כיסא נוח, ספה נוחה, חלונות גדולים, מיטות גדולות.",
                "ה on both: הספה הלבנה, הכיסאות הכחולים. Without the second ה: הספה לבנה = the sofa is white.",
                "יָשָׁן = old · יָשֵׁן = sleeps. קשה = m and f singular.",
                "Colors: אדום ורוד ירוק כחול לבן סגול צהוב שחור חום כתום."]},
            {"title": "Verbs", "kind": "list", "items": [
                "After רוצה / צריך / אוהב / יכול: infinitive (ל…).",
                "Otherwise present, matching the subject: מסדר · מסדרת · מסדרים · מסדרות.",
                "זורק לזרוק · מבקש לבקש · מוכר למכור · מוצא למצוא · מזמין להזמין",
                "מסדר לסדר · מספר לספר · מצייר לצייר · משלם לשלם · עובר לעבור",
                "צובע לצבוע · שומר לשמור · שונא לשנוא · שם לשים · מסתכל להסתכל"]},
            {"title": "Whose? (של)", "kind": "list", "items": ["שלי my · שלך your · שלו his · שלה her", "שלנו our · שלכם/שלכן your (pl) · שלהם/שלהן their"]},
            {"title": "Useful words", "kind": "list", "items": ["אף פעם לא = never · בדיוק = exactly · כזה/כזאת = like this", "כמה עולה? = how much? · לבד = alone · מחדש = anew · למשל = for example"]},
            {"title": "Comparisons", "kind": "table", "rows": [["Pair", "Difference"],
                ["שלושה vs. שלוש", "Masculine noun (שלושה חלונות) vs. feminine noun (שלוש מיטות)"],
                ["מסדר vs. לסדר", "Present, matches the subject vs. infinitive, after רוצה / צריך / אוהב / יכול"],
                ["הספה הלבנה vs. הספה לבנה", "The white sofa (ה on both) vs. the sofa is white"],
                ["יָשָׁן vs. יָשֵׁן", "Old (describing word) vs. sleeps (verb)"],
                ["שני / שתי vs. שתיים", "Two before a noun vs. two alone or for the hour"]]},
            {"title": "Common traps", "kind": "list", "items": [
                "3–10 look backwards: the form with ה (שלושה, ארבעה) goes with MASCULINE nouns; the short form (שלוש, ארבע) with FEMININE nouns.",
                "8 is spelled the same both ways; only the vowels differ: " + EIGHT_M + " (shmona) masculine, " + EIGHT_F + " (shmone) feminine.",
                "Old vs. sleeps: יָשָׁן (yashan) = old, a describing word; יָשֵׁן (yashen) = sleeps, a verb.",
                "Masculine nouns with an ות plural stay masculine: שלושה חלונות גדולים (not שלוש, not גדולות).",
                "One (אחד/אחת) comes after the noun; 2–10 before. With a noun, 2 is שני/שתי; alone or for the hour, שתיים.",
                "The original test also used מסתכל / מסתכלת · להסתכל (look at), even though it isn't on the review sheets.",
                "How much: כמה עולה? is written the same for both genders but said עוֹלֶה (m) / עוֹלָה (f)."]},
        ]}
    write("unit-07", "guide.json", guide)
    # practice
    ex1 = [("בסלון שלנו יש (3) ___ ו־(2) שטיחים.", 3, "ספה", "ספות", "f"), ("בסלון שלנו יש (3) ספות ו־(2) ___.", 2, "שטיח", "שטיחים", "m"),
           ("בדירה החדשה יש (4) ___ גדולים ומרפסת (1).", 4, "חלון", "חלונות", "m"), ("במטבח יש (5) ___ ושולחן (1).", 5, "כיסא", "כיסאות", "m"),
           ("בחדר שלי יש (2) ___ ו־(3) ארונות.", 2, "מיטה", "מיטות", "f"), ("בחדר שלי יש (2) מיטות ו־(3) ___.", 3, "ארון", "ארונות", "m"),
           ("על המדף יש (7) ___ ו־(8) פרחים.", 7, "ציור", "ציורים", "m"), ("על המדף יש (7) ציורים ו־(8) ___.", 8, "פרח", "פרחים", "m"),
           ("בבית שלנו יש (6) ___ ו־(2) מקלחות.", 6, "חדר", "חדרים", "m"), ("בבית שלנו יש (6) חדרים ו־(2) ___.", 2, "מקלחת", "מקלחות", "f"),
           ("במשפחה שלי יש (3) ___ ו־(4) בנות.", 3, "בן", "בנים", "m"), ("במשפחה שלי יש (3) בנים ו־(4) ___.", 4, "בת", "בנות", "f"),
           ("בכיתה יש (9) ___ ו־(10) תלמידות.", 9, "תלמיד", "תלמידים", "m"), ("בכיתה יש (9) תלמידים ו־(10) ___.", 10, "תלמידה", "תלמידות", "f")]
    setA = [from_ask("N" + str(i + 1), "Numbers", phrase_q("Fill in: \"" + s + "\"", n, sg, pl, g), "Numbers") for i, (s, n, sg, pl, g) in enumerate(ex1)]
    typedN = [
        typed("NT1", "Numbers", "Write the number in words (1)", "Write the number in Hebrew so it matches the noun. Sentences from your practice test.", [
            ("בסלון שלנו יש (3) ___ ספות", "שלוש", []), ("ו־(2) ___ שטיחים", "שני", []), ("בדירה החדשה יש (4) ___ חלונות גדולים", "ארבעה", []),
            ("ומרפסת (1) ___", "אחת", []), ("במטבח יש (5) ___ כיסאות", "חמישה", []), ("ושולחן (1) ___", "אחד", []),
            ("בחדר שלי יש (2) ___ מיטות", "שתי", []), ("ו־(3) ___ ארונות", "שלושה", [])]),
        typed("NT2", "Numbers", "Write the number in words (2)", "Write the number in Hebrew so it matches the noun. Sentences from your practice test.", [
            ("על המדף יש (7) ___ ציורים", "שבעה", []), ("ו־(8) ___ פרחים", EIGHT_M, []), ("בבית שלנו יש (6) ___ חדרים", "שישה", []),
            ("ו־(2) ___ מקלחות", "שתי", []), ("במשפחה שלי יש (3) ___ בנים", "שלושה", []), ("ו־(4) ___ בנות", "ארבע", []),
            ("בכיתה יש (9) ___ תלמידים", "תשעה", []), ("ו־(10) ___ תלמידות", "עשר", [])])]
    ex4 = [("דנה ___ עבור הספרים.", "לשלם", "משלמת"), ("אנחנו רוצים ___ לדירה חדשה.", "לעבור", "לעבור"), ("הוא ___ לחברים שלו על המשפחה.", "לספר", "מספר"),
           ("את אוהבת ___ פרחים?", "לצייר", "לצייר"), ("אני (boy) ___ בלגן בחדר שלי.", "לשנוא", "שונא"), ("היא רוצה ___ דירה מודרנית.", "למצוא", "למצוא"),
           ("הם ___ דברים ישנים.", "לזרוק", "זורקים"), ("את ___ על הסדר בחדר?", "לשמור", "שומרת"), ("אמא ___ ספה חדשה.", "להזמין", "מזמינה"), ("הוא צריך ___ את הארון.", "לסדר", "לסדר")]
    vb = {v[0]: v for v in U7_VERBS}
    setC = []
    for i, (fr, inf, right) in enumerate(ex4):
        v = vb[inf]; forms = {"inf": v[0], "m": v[1], "f": v[2], "mpl": v[3], "fpl": v[4]}
        rk = [k for k, x in forms.items() if x == right][0]
        helper = next((w for w in ("רוצים", "אוהבת", "רוצה", "צריך") if w in fr), None)
        subj = {"m": "the subject is one boy", "f": "the subject is one girl or woman", "mpl": "הם is masculine plural", "fpl": "feminine plural", "inf": ""}[rk]
        setC.append(from_ask("V" + str(i + 1), "Verbs", verb_q(fr, subj, rk, forms, v[5].split(" (")[0].split(",")[0], helper), "Verbs"))
    typedV = [typed("VT1", "Verbs", "Write the verb", "Write the right form of the verb in parentheses. Sentences from your practice test.",
                    [(fr.replace("___", "___ (" + inf + ")"), right, []) for fr, inf, right in ex4])]
    ex5 = [("הספה", "אדום", "אדומה"), ("הארונות", "לבן", "לבנים"), ("הדירה", "מודרני", "מודרנית"), ("החלונות", "גדול", "גדולים"), ("הכיסאות", "נוח", "נוחים"),
           ("האמבטיה", "יָשָׁן", "יְשָׁנָה"), ("הפרחים", "צהוב", "צהובים"), ("המיטה", "נחמד", "נחמדה"), ("הציורים", "יפה", "יפים"), ("המבחן", "קשה", "קשה")]
    extra_adj = {"גדול": ("גדול", "גדולה", "גדולים", "גדולות"), "יפה": ("יפה", "יפה", "יפים", "יפות")}
    allad = {r[0]: r[:4] for r in U7_COLORS + U7_ADJ}; allad.update(extra_adj)
    subj_info = {"הספה": ("f", False, "the sofa"), "הארונות": ("m", True, "the closets"), "הדירה": ("f", False, "the apartment"), "החלונות": ("m", True, "the windows"),
                 "הכיסאות": ("m", True, "the chairs"), "האמבטיה": ("f", False, "the bathtub"), "הפרחים": ("m", True, "the flowers"), "המיטה": ("f", False, "the bed"),
                 "הציורים": ("m", True, "the drawings"), "המבחן": ("m", False, "the test")}
    setD = []
    for i, (s, base, right) in enumerate(ex5):
        g, pl, es = subj_info[s]
        a = adj_q(s, g, pl, allad[base], base, es)
        assert a["right"] == right, (s, a["right"], right)
        setD.append(from_ask("D" + str(i + 1), "Describing words", a, "Agreement"))
    typedD = [typed("DT1", "Describing words", "Write the describing word", "Write the describing word in parentheses so it matches the noun. Sentences from your practice test.",
                    [(s + " ___ (" + base + ")", right, []) for s, base, right in ex5])]
    # Exercises 2 and 6: meaning
    ex26 = [("ארונות", "closets"), ("אמבטיות", "bathtubs"), ("זורקת", "throws (she)"), ("לזרוק", "to throw"), ("חשוב", "important"), ("להזמין", "to invite, order"),
            ("מוצאת", "finds (she)"), ("לשמור", "to keep"), ("הפוכה", "upside down (f)"), ("מדפים", "shelves"), ("לצבוע", "to paint"), ("אף פעם (לא)", "never"),
            ("בדיוק", "exactly"), ("בלגן", "mess"), ("פרסומת", "ad"), ("מחדש", "anew, over again"), ("לבד", "alone"), ("למשל", "for example"),
            ("משוגע", "crazy"), ("לבקש", "to request"), ("כמה עולה?", "how much is it?")]
    pool26 = [(w, e) for w, e in ex26]
    setE = []
    for i, (w, e) in enumerate(ex26):
        pick = pick_wrong(e, [p for p in pool26 if p[0] != w])
        setE.append(mcq("M" + str(i + 1), "Meaning", "What does \"" + w + "\" mean?", e, [[p[1], "That's " + p[0] + "."] for p in pick], w + " = " + e + ".", "Vocabulary"))
    # word-bank style: choose the word that completes the sentence
    wb = [("אני רוצה לקנות ספה, אבל ___ היא?", "כמה עולה", [["למשל", "למשל means for example."], ["מחדש", "מחדש means anew."], ["אף פעם לא", "אף פעם לא means never."]]),
          ("הוא גר ___; אין לו שותפים.", "לבד", [["בדיוק", "בדיוק means exactly."], ["למשל", "למשל means for example."], ["מחדש", "מחדש means anew."]]),
          ("אנחנו צובעים את הקירות ___.", "מחדש", [["לבד", "לבד means alone."], ["כמה עולה", "That asks a price."], ["למשל", "למשל means for example."]]),
          ("אני אוהבת צבעים, ___ כחול וירוק.", "למשל", [["בדיוק", "בדיוק means exactly."], ["לבד", "לבד means alone."], ["אף פעם", "אף פעם means never."]]),
          ("הוא ___ לא זורק דברים.", "אף פעם", [["למשל", "למשל means for example."], ["כמה עולה", "That asks a price."], ["בדיוק", "בדיוק means exactly."]]),
          ("השעה ___ שלוש, לא שלוש ורבע.", "בדיוק", [["מחדש", "מחדש means anew."], ["אף פעם", "אף פעם means never."], ["לבד", "לבד means alone."]]),
          ("יש הרבה ___ בחדר שלו; הוא לא מסדר אותו.", "בלגן", [["סדר", "סדר is order, the opposite."], ["אמת", "אמת means truth."], ["ציונים", "ציונים are grades."]]),
          ("בטלוויזיה יש ___ לספה חדשה.", "פרסומת", [["אמבטיה", "An אמבטיה is a bathtub."], ["מקלחת", "A מקלחת is a shower."], ["ציון", "A ציון is a grade."]]),
          ("קיבלתי ___ טוב במבחן!", "ציון", [["צבע", "צבע is a color."], ["ציור", "ציור is a drawing."], ["שטיח", "שטיח is a rug."]]),
          ("אני שם את הספרים על ה___.", "מדף", [["קיר", "You hang things on a קיר (wall)."], ["אור", "אור is light."], ["מטבח", "מטבח is a kitchen."]])]
    setB = [mcq("W" + str(i + 1), "Word bank", "Which word completes the sentence? \"" + s + "\"", r, w, r + " fits the sentence.", "Vocabulary") for i, (s, r, w) in enumerate(wb)]
    writeQ = [
        saq("S1", "Write full sentences", "Write each sentence in Hebrew. The checklist looks for the key words; check the rest against the model answer.", [
            ("I (a girl) tidy my room.", "אני מסדרת את החדר שלי.", "Present tense, feminine (מסדרת), and שלי after the noun.", [["מסדרת"], ["שלי"]], ["Present tense, feminine: מסדרת", "My room: החדר שלי"]),
            ("Dana wants to paint her room.", "דנה רוצה לצבוע את החדר שלה.", "רוצה + the infinitive לצבוע, and שלה.", [["רוצה"], ["לצבוע"], ["שלה"]], ["רוצה", "Infinitive: לצבוע", "Her: שלה"]),
            ("In our living room there are three sofas and two rugs.", "בסלון שלנו יש שלוש ספות ושני שטיחים.", "Feminine three with ספות, masculine two with שטיחים.", [["שלוש"], ["ספות"], ["שני", "ושני"], ["שטיחים"]], ["Three (f): שלוש", "Sofas: ספות", "Two (m): שני", "Rugs: שטיחים"]),
            ("The windows are big.", "החלונות גדולים.", "חלונות is masculine, so גדולים.", [["גדולים"]], ["Masculine plural: גדולים"]),
            ("He likes to draw flowers.", "הוא אוהב לצייר פרחים.", "אוהב + the infinitive לצייר.", [["אוהב"], ["לצייר"], ["פרחים"]], ["אוהב", "Infinitive: לצייר", "Flowers: פרחים"])]),
        saq("S2", "My dream room", "Describe your dream room in 4 or 5 sentences (from your review sheet). Use numbers, colors and describing words, and of course שלי.", [
            ("Describe your dream room.", "החדר שלי גדול ומודרני. בחדר יש מיטה אחת גדולה ושני ארונות לבנים. על הקיר יש שלושה ציורים. השטיח שלי כחול והספה נוחה. אני אוהב לסדר את החדר שלי.",
             "You use יש, שלי, a number that matches its noun and a describing word that matches its noun.",
             [["יש"], ["שלי"], ["אחד", "אחת", "שני", "שתי", "שלושה", "שלוש", "ארבעה", "ארבע", "חמישה", "חמש", "שישה", "שש", "שבעה", "שבע", "שמונה", "תשעה", "תשע", "עשרה", "עשר"],
              ["גדול", "גדולה", "גדולים", "גדולות", "מודרני", "מודרנית", "נוח", "נוחה", "נוחים", "לבן", "לבנה", "לבנים", "כחול", "כחולה", "אדום", "אדומה", "ירוק", "ירוקה", "יפה", "נחמד", "נחמדה"]],
             ["There is: יש", "My: שלי", "A number", "A describing word"])])]
    tips = ["Find the noun first and check its gender on the card. ות at the end doesn't always mean feminine.",
            "The number with ה goes with masculine nouns: שלושה חלונות, שלוש מיטות.",
            "After רוצה, צריך, אוהב or יכול: infinitive. Otherwise: present tense that matches the subject."]
    src = "Sentences from your Unit 7 practice test (תרגול למבחן); the choices were written for this kit."
    practice = {"sections": [
        {"name": "Numbers (Exercise 1)", "mode": "practice", "tips": tips, "questions": setA},
        {"name": "Numbers, typed (Exercise 1)", "mode": "practice", "tips": [TYPE_TIP] + tips[:2], "questions": typedN},
        {"name": "Verbs (Exercise 4)", "mode": "practice", "tips": tips[2:], "questions": setC},
        {"name": "Verbs, typed (Exercise 4)", "mode": "practice", "tips": [TYPE_TIP] + tips[2:], "questions": typedV},
        {"name": "Describing words (Exercise 5)", "mode": "practice", "tips": ["The describing word matches the noun: ה for feminine, ים for masculine plural, ות for feminine plural.", "חלונות, ארונות, כיסאות are masculine: גדולים, לבנים, נוחים."], "questions": setD},
        {"name": "Describing words, typed (Exercise 5)", "mode": "practice", "tips": [TYPE_TIP], "questions": typedD},
        {"name": "Meaning (Exercises 2 and 6)", "mode": "practice", "tips": ["The words to translate on your practice test."], "questions": setE},
        {"name": "Word bank (Exercise 3)", "mode": "practice", "tips": ["Read the whole sentence before choosing. Sentences written for this kit from your word list."], "questions": setB},
        {"name": "Write in Hebrew", "mode": "practice", "tips": ["Write in full sentences. Vowels don't matter.", "Check: does each number, describing word and verb match its noun?"], "questions": writeQ},
    ]}
    for s in practice["sections"]:
        s["sources"] = {}
    write("unit-07", "practice.json", practice)
    return asks


def build_u8():
    pool = [(r[0], r[3]) for r in U8_NOUNS] + [(r[0], r[1]) for r in U8_CTX] + [(r[0], "to " + r[5].split(" (")[0]) for r in U8_VERBS]
    var_pool = [(r[0], r[1]) for r in U8_VARIOUS]
    asks = {}
    c1, a = noun_rows(U8_NOUNS, None); asks.update(a)
    c1b, a = ctx_rows(U8_CTX, pool); asks.update(a)
    c2, a = adj_rows(U8_ADJ); asks.update(a)
    c3, a = verb_rows(U8_VERBS); asks.update(a)
    c4, a = time_rows(); asks.update(a)
    c5, a = various_rows(U8_VARIOUS, var_pool + pool); asks.update(a)
    for t, l in asks.items():
        for x in l:
            check_len(t, x)
    decks = [
        ("Nouns", "Nouns from the midterm list (Unit 8: בשעה טובה, שעון של אמת). Gender decides the number and describing word.", [
            ("Things you can count", "לוח is masculine with an ות plural, like חלון.", c1),
            ("Times, places and events", "Know them in a sentence.", c1b)]),
        ("Describing words", "From the Unit 8 list. After the noun, matching it.", [("Describing words", "The hook shows the feminine and plural forms.", c2)]),
        ("Verbs", "Infinitive and present tense for the Unit 8 verbs.", [("Unit 8 verbs", "בונה and שותה are the same for masculine and feminine singular.", c3)]),
        ("Telling time", "Telling time uses the feminine numbers.", [("The clock", "ו = past the hour (שלוש ורבע); ל = to the next hour (רבע לארבע).", c4)]),
        ("Useful words", "Short words from the Unit 8 list.", [("Useful words", "Learn them in a sentence.", c5)]),
    ]
    write("unit-08", "cards.md", cards_md(decks))
    write("unit-08", "asks.json", asks)
    write("unit-08", "scenarios.json", [])
    write("unit-08", "watch.md", "# Watch out\n\nTraps the test likes. Each starts with the deck it belongs to.\n\n" + "\n".join([
        "- (deck 4) Telling time uses the feminine numbers: השעה שלוש, שלוש וחצי, רבע לארבע (not שלושה).",
        "- (deck 4) שעתיים = two hours (a length of time). השעה שתיים = two o'clock.",
        "- (deck 4) ישן: יָשֵׁן (yashen) = sleeps; יָשָׁן (yashan) = old (Unit 7). Same letters, different vowels.",
        "- (deck 3) בונה and שותה are the same for he and she; only the plurals differ (בונים/בונות, שותים/שותות).",
        "- (deck 1) לוח is masculine even though its plural is לוחות.",
        "- (deck 1) Your word sheets list most Unit 8 nouns without a plural or gender. The plurals and genders on these cards are the standard ones: VERIFY with your class notes if one looks different.",
    ]) + "\n")
    verb_table = [["Infinitive", "Meaning", "m", "f", "m pl", "f pl"]] + [[v[0], v[5].split(" (")[0], v[1], v[2], v[3], v[4]] for v in U8_VERBS]
    adj_table = [["m", "f", "m pl", "f pl", "Meaning"]] + [[r[0], r[1], r[2], r[3], r[4]] for r in U8_ADJ]
    time_table = [["Time", "Hebrew"], ["3:00", "שלוש"], ["3:15", "שלוש ורבע"], ["3:30", "שלוש וחצי"], ["3:45", "רבע לארבע"], ["3:20", "שלוש ועשרים דקות"], ["2:00", "שתיים"], ["8:00", EIGHT_F + " (feminine, shmone)"], ["two hours", "שעתיים"]]
    guide = {"flows": [{"id": "F1", "title": "Telling time", "deck": 4, "steps": ["Say the hour with the feminine number (שלוש, not שלושה)", "Past the hour: ו + רבע / חצי (שלוש ורבע, שלוש וחצי)", "Quarter to: רבע ל + the next hour (רבע לארבע)", "Two o'clock = שתיים; two hours = שעתיים"]}],
             "tables": [{"title": "The clock", "rows": time_table}, {"title": "Unit 8 verbs", "rows": verb_table}, {"title": "Unit 8 describing words", "rows": adj_table}],
             "cheat": [
                 {"title": "Big ideas", "kind": "list", "items": [
                     "Hours use the feminine numbers: השעה שלוש, not שלושה.",
                     "Past the hour adds ו (שלוש ורבע, שלוש וחצי); quarter to names the NEXT hour (רבע לארבע).",
                     "Verbs work as in Unit 7: present tense matched to the subject, infinitive (ל…) after רוצה / צריך / אוהב / יכול."]},
                 {"title": "The clock", "kind": "table", "rows": time_table},
                 {"title": "Verbs", "kind": "list", "items": [
                     "בונה לבנות · יוצא לצאת · יָשֵׁן לישון · מגיע להגיע · מכין להכין",
                     "מסביר להסביר · מצטער להצטער · מצליח להצליח · מתעמל להתעמל",
                     "נגמר להיגמר · קם לקום · רץ לרוץ · שותה לשתות"]},
                 {"title": "Describing words", "kind": "list", "items": ["ארוך long · מאוחר late · סגור closed · פתוח open · עייף tired · מוקדם early", "יָשֵׁן = sleeps · יָשָׁן = old"]},
                 {"title": "Useful words", "kind": "list", "items": ["בדרך כלל usually · בקשר ל־ regarding · השבוע this week · כה so", "מאין? from where · מהר quickly · קצת a little"]},
                 {"title": "Common traps", "kind": "list", "items": [
                     "Two o'clock is שתיים; two hours is שעתיים.",
                     "Time never uses the form with ה: " + EIGHT_F + " וחצי, not " + EIGHT_M + " וחצי.",
                     "Hebrew doesn't say half to: 8:30 is " + EIGHT_F + " וחצי.",
                     "יָשֵׁן = sleeps (verb, Unit 8) · יָשָׁן = old (describing word, Unit 7)."]},
                 {"title": "Times and places", "kind": "list", "items": ["צהריים noon · אחר הצהריים afternoon · כניסת שבת start of Shabbat · מוצאי שבת Saturday night", "תחנה מרכזית central station · מודיעין information desk · אביב spring"]},
             ]}
    write("unit-08", "guide.json", guide)
    # practice
    timeqs = [("3:15", "שלוש ורבע", [["שלושה ורבע", "Time uses the feminine number: שלוש."], ["רבע לשלוש", "That's 2:45."], ["שלוש וחצי", "That's 3:30."]]),
              ("8:30", EIGHT_F + " וחצי", [[EIGHT_M + " וחצי", "Time uses the feminine number: " + EIGHT_F + " (shmone)."], ["חצי לשמונה", "Hebrew doesn't say half to."], [EIGHT_F + " ורבע", "That's 8:15."]]),
              ("4:45", "רבע לחמש", [["רבע לארבע", "That's 3:45."], ["ארבע ורבע", "That's 4:15."], ["רבע לחמישה", "Time uses the feminine number: חמש."]]),
              ("2:00", "שתיים", [["שתי", "שתי goes before a feminine noun."], ["שעתיים", "שעתיים means two hours."], ["שני", "שני goes before a masculine noun."]]),
              ("6:30", "שש וחצי", [["שישה וחצי", "Time uses the feminine number: שש."], ["חצי לשבע", "Hebrew doesn't say half to."], ["שש ורבע", "That's 6:15."]])]
    setT = [mcq("T" + str(i + 1), "Telling time", "How do you say " + t + "?", r, w, t + " = " + r + ".", "Telling time") for i, (t, r, w) in enumerate(timeqs)]
    nums8 = [("יש לי (2) ___ להופעה.", 2, "כרטיס", "כרטיסים", "m"), ("בעיר יש (3) ___ חדשות.", 3, "להקה", "להקות", "f"), ("ההופעה נגמרת בעוד (10) ___.", 10, "דקה", "דקות", "f"),
             ("על העץ יש (8) ___.", 8, "עלה", "עלים", "m"), ("בכיתה יש (2) ___.", 2, "לוח", "לוחות", "m"), ("אנחנו אוכלים (3) ___ ביום.", 3, "ארוחה", "ארוחות", "f"),
             ("בגינה יש (6) ___.", 6, "עץ", "עצים", "m"), ("השבוע יש (2) ___.", 2, "הופעה", "הופעות", "f")]
    setN = [from_ask("UN" + str(i + 1), "Numbers", phrase_q("Fill in: \"" + s + "\"", n, sg, pl, g), "Numbers") for i, (s, n, sg, pl, g) in enumerate(nums8)]
    setV = [from_ask("UV" + str(i + 1), "Verbs", asks[v[0]][0], "Verbs") for i, v in enumerate(U8_VERBS)]
    vframes = [("בדרך כלל אני (boy) ___ בשבע.", "לקום", "קם"), ("אמא ___ ארוחת ערב.", "להכין", "מכינה"), ("ההופעה ___ בעשר.", "להיגמר", "נגמרת"),
               ("הם ___ בית חדש.", "לבנות", "בונים"), ("אני רוצה ___ מיץ.", "לשתות", "לשתות"), ("דני ___ מהר.", "לרוץ", "רץ"),
               ("הן רוצות ___ במבחן.", "להצליח", "להצליח"), ("סבא ___ בסלון.", SLEEP[0], SLEEP[1])]
    typedV = [typed("UVT1", "Verbs", "Write the verb", "Write the right form of the verb in parentheses.", [(f.replace("___", "___ (" + i + ")"), r, []) for f, i, r in vframes])]
    typedT = [typed("UTT1", "Telling time", "Write the time", "Write the time in Hebrew words.", [("3:15", "שלוש ורבע", []), ("3:30", "שלוש וחצי", []), ("3:45", "רבע לארבע", []),
                                                                                                 ("2:00", "שתיים", []), ("two hours", "שעתיים", []), ("7:30", "שבע וחצי", [])])]
    setA = [from_ask("UA" + str(i + 1), "Describing words", asks[r[0]][0], "Agreement") for i, r in enumerate(U8_ADJ)]
    mean = U8_NOUNS and [(r[0], r[3]) for r in U8_NOUNS] + [(r[0], r[1]) for r in U8_CTX] + [(r[0], r[1]) for r in U8_VARIOUS] + [(r[0], "to " + r[5].split(" (")[0]) for r in U8_VERBS]
    setM = []
    for i, (w, e) in enumerate(mean):
        pick = pick_wrong(e, [p for p in mean if p[0] != w])
        setM.append(mcq("UM" + str(i + 1), "Meaning", "What does \"" + w + "\" mean?", e, [[p[1], "That's " + p[0] + "."] for p in pick], w + " = " + e + ".", "Vocabulary"))
    writeQ = [saq("US1", "Write full sentences", "Write each sentence in Hebrew. The checklist looks for the key words; check the rest against the model answer.", [
        ("I (a boy) usually get up at seven.", "בדרך כלל אני קם בשבע.", "בדרך כלל and the present tense קם.", [["בדרך כלל"], ["קם"]], ["Usually: בדרך כלל", "Get up (m): קם"]),
        ("The show ends at ten.", "ההופעה נגמרת בעשר.", "הופעה is feminine, so נגמרת.", [["נגמרת"]], ["Ends (f): נגמרת"]),
        ("She wants to drink juice.", "היא רוצה לשתות מיץ.", "רוצה + the infinitive לשתות.", [["רוצה"], ["לשתות"], ["מיץ"]], ["רוצה", "Infinitive: לשתות", "Juice: מיץ"]),
        ("It's a quarter to four.", "השעה רבע לארבע.", "רבע ל + the feminine number.", [["רבע"], ["לארבע"]], ["Quarter: רבע", "To four: לארבע"]),
        ("We (boys) are tired.", "אנחנו עייפים.", "Masculine plural: עייפים.", [["עייפים"]], ["Masculine plural: עייפים"])])]
    practice = {"sections": [
        {"name": "Telling time", "mode": "practice", "tips": ["Time uses the feminine numbers.", "ו = past (שלוש ורבע); ל = to (רבע לארבע)."], "questions": setT},
        {"name": "Telling time, typed", "mode": "practice", "tips": [TYPE_TIP], "questions": typedT},
        {"name": "Numbers with Unit 8 nouns", "mode": "practice", "tips": ["The number with ה goes with masculine nouns.", "Eight: " + EIGHT_M + " (m), " + EIGHT_F + " (f)."], "questions": setN},
        {"name": "Verbs", "mode": "practice", "tips": ["After רוצה, צריך, אוהב or יכול: infinitive. Otherwise: present tense matching the subject."], "questions": setV},
        {"name": "Verbs, typed", "mode": "practice", "tips": [TYPE_TIP], "questions": typedV},
        {"name": "Describing words", "mode": "practice", "tips": ["After the noun, matching it in gender and number."], "questions": setA},
        {"name": "Meaning", "mode": "practice", "tips": ["Every word on the Unit 8 list."], "questions": setM},
        {"name": "Write in Hebrew", "mode": "practice", "tips": ["Write in full sentences. Vowels don't matter."], "questions": writeQ},
    ]}
    for s in practice["sections"]:
        s["sources"] = {}
    write("unit-08", "practice.json", practice)
    return asks


if __name__ == "__main__":
    a7 = build_u7(); a8 = build_u8()
    print("Unit 7 asks:", len(a7), "Unit 8 asks:", len(a8))
