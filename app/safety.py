"""Words that must work even if the language model is wrong or offline."""
import re

URGENT = re.compile(
    r"burn(ing|t)|smoke|spark|fire|shock|gas leak|gas smell|"
    r"jal(ne|ti|a|ey)?\s*(ki|ka)?\s*(smell|badbu|boo)|dhu(a|an|aa)n?\b|\baag\b|chingari|current lag|"
    r"जलने|धुआ|धुएँ|आग|चिंगारी|करंट|झटका", re.I)

STOP_CALLING = re.compile(
    r"(do not|don'?t|never|stop) call(ing)?\b|call mat|phone mat|(कॉल|फ़ोन|फोन) मत", re.I)

TIME_WORDS = re.compile(
    r"[\d०-९]|\b(morning|noon|afternoon|evening|lunch|am|pm|time|slot|yes|ok|okay|fine|works|suits|"
    r"nine|ten|eleven|twelve|one|two|three|four|five|six|"
    r"subah|dopahar|shaam|sham|baje|samay|wahi|haan|theek|thik)\b|"
    r"सुबह|दोपहर|शाम|बजे|समय|वही|हाँ|हां|ठीक", re.I)


def is_urgent(text: str) -> bool:
    return bool(URGENT.search(text))


def wants_no_calls(text: str) -> bool:
    return bool(STOP_CALLING.search(text))


def names_a_time(text: str) -> bool:
    """True if the customer could be choosing a time. Without this we ignore a time the model reports."""
    return bool(TIME_WORDS.search(text))
