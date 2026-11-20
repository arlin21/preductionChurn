"""Prétraitement des textes clients pour le modèle de Deep Learning."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable, Sequence

URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")
EMAIL_PATTERN = re.compile(r"\S+@\S+\.\S+")
NUMBER_PATTERN = re.compile(r"\d+")
WHITESPACE_PATTERN = re.compile(r"\s+")
TOKEN_PATTERN = re.compile(r"[a-zà-öø-ÿ0-9']+")

# Mots vides français les plus fréquents (liste volontairement courte : le
# vocabulaire reste appris sur les données d'entraînement).
FRENCH_STOPWORDS = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "et", "ou", "à", "au",
    "aux", "en", "dans", "sur", "pour", "par", "avec", "sans", "ce", "cet", "cette",
    "ces", "je", "tu", "il", "elle", "nous", "vous", "ils", "elles", "on", "que",
    "qui", "quoi", "dont", "où", "est", "sont", "était", "être", "avoir", "ai",
    "as", "a", "avons", "avez", "ont", "mon", "ma", "mes", "ton", "ta", "tes",
    "son", "sa", "ses", "notre", "nos", "votre", "vos", "leur", "leurs", "ne",
    "pas", "plus", "très", "trop", "bien", "aussi", "mais", "donc", "car", "si",
    "comme", "tout", "tous", "toute", "toutes", "se", "s", "y", "l", "c", "n", "j",
}

TEXT_CLEANING_DESCRIPTION = (
    "Mise en minuscules, suppression des URL, e-mails et chiffres, "
    "normalisation des espaces, conservation des accents français."
)


def clean_text(text: str) -> str:
    """Normalise un texte brut destiné au modèle DL."""
    if text is None:
        return ""
    value = str(text)
    value = unicodedata.normalize("NFC", value)
    value = value.lower()
    value = URL_PATTERN.sub(" ", value)
    value = EMAIL_PATTERN.sub(" ", value)
    value = NUMBER_PATTERN.sub(" ", value)
    value = value.replace("\u2019", "'").replace("\u2018", "'")
    value = re.sub(r"[^\w\sà-öø-ÿ']", " ", value, flags=re.UNICODE)
    value = WHITESPACE_PATTERN.sub(" ", value)
    return value.strip()


def tokenize(text: str, remove_stopwords: bool = True) -> list[str]:
    """Découpe un texte nettoyé en tokens."""
    cleaned = clean_text(text)
    tokens = TOKEN_PATTERN.findall(cleaned)
    if remove_stopwords:
        tokens = [token for token in tokens if token not in FRENCH_STOPWORDS and len(token) > 1]
    return tokens


def texts_to_document(texts: Iterable[tuple[str, str]], max_tokens: int = 200) -> str:
    """Regroupe les textes d'un client en un document unique.

    Stratégie documentée : les textes du client sont triés par ordre
    chronologique croissant, nettoyés puis concaténés token par token.
    Le document est ensuite tronqué à ``max_tokens`` tokens.
    La prédiction obtenue est donc une prédiction au niveau du client.
    """
    tokens: list[str] = []
    for text_content, _text_type in texts:
        tokens.extend(tokenize(text_content))
        if len(tokens) >= max_tokens:
            break
    return " ".join(tokens[:max_tokens])
