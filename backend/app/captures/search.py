"""Full-text search over saved items: an SQLite FTS5 index ranked by BM25.

Synonyms are expanded when a user searches, not when an item is saved, so an
edit to SYNONYM_GROUPS applies to every saved item at once with no reindex,
and it does not matter which spelling the tagging model happened to write.
"""

import re

from sqlalchemy import Connection, text

# Each group is a set of words or phrases that mean the same thing to a shopper.
# Write phrases with spaces: a hyphen splits a word into two tokens in the index.
SYNONYM_GROUPS: list[set[str]] = [
    {"grey", "gray"},
    {"colour", "color"},
    {"tee", "t shirt", "tshirt"},
    {"jumper", "sweater", "pullover"},
    {"hoodie", "hoody", "hooded sweatshirt"},
    {"cardigan", "cardi"},
    {"jacket", "coat"},
    {"overshirt", "shacket", "shirt jacket"},
    {"trousers", "pants", "slacks"},
    {"shorts", "short pants"},
    {"trainers", "sneakers", "running shoes"},
    {"vest", "tank top", "singlet"},
    {"plaid", "checked", "checkered", "check", "tartan", "gingham"},
    {"spotted", "polka dot", "dotted"},
    {"navy", "dark blue"},
    {"beige", "tan", "khaki", "camel"},
    {"maroon", "burgundy", "wine"},
]

# The same characters FTS5's unicode61 tokenizer keeps: letters and digits.
_WORD = re.compile(r"[^\W_]+")


def _tokens(value: str) -> tuple[str, ...]:
    return tuple(_WORD.findall(value.lower()))


def _build_synonym_index(groups: list[set[str]]) -> dict[tuple[str, ...], set[tuple[str, ...]]]:
    index: dict[tuple[str, ...], set[tuple[str, ...]]] = {}
    for group in groups:
        phrases = {_tokens(phrase) for phrase in group}
        for phrase in phrases:
            # A phrase in two groups gets both, so overlapping groups widen a search.
            index.setdefault(phrase, set()).update(phrases)
    return index


_SYNONYMS = _build_synonym_index(SYNONYM_GROUPS)
_LONGEST_PHRASE = max(len(phrase) for phrase in _SYNONYMS)


def _quote(phrase: tuple[str, ...]) -> str:
    # Tokens hold only letters and digits, so quoting cannot break out of the string.
    return '"' + " ".join(phrase) + '"'


def build_match_query(query: str) -> str | None:
    """Turn what a user typed into an FTS5 MATCH expression, or None if it has no words.

    Every word must match (AND). A word with synonyms matches any of them (OR).
    The last word, if it has no synonyms, also matches as a prefix so results
    appear while the user is still typing ("jack" finds "jacket").
    """
    tokens = _tokens(query)
    clauses: list[str] = []
    position = 0
    while position < len(tokens):
        # Longest phrase first, so "t shirt" matches as one term, not "t" and "shirt".
        for length in range(min(_LONGEST_PHRASE, len(tokens) - position), 0, -1):
            phrase = tokens[position : position + length]
            synonyms = _SYNONYMS.get(phrase)
            if synonyms is not None:
                clauses.append("(" + " OR ".join(sorted(_quote(s) for s in synonyms)) + ")")
                position += length
                break
        else:
            clause = _quote(tokens[position : position + 1])
            if position == len(tokens) - 1:
                clause += "*"
            clauses.append(clause)
            position += 1
    return " AND ".join(clauses) or None


_CREATE_STATEMENTS = [
    # External content table: the text stays in `item`, FTS5 keeps only the index.
    # porter stems words so "checked" finds "check" and "shirts" finds "shirt".
    """
    CREATE VIRTUAL TABLE item_search USING fts5(
        name, category, description,
        content='item', content_rowid='id',
        tokenize='porter unicode61 remove_diacritics 2'
    )
    """,
    """
    CREATE TRIGGER item_search_after_insert AFTER INSERT ON item BEGIN
        INSERT INTO item_search(rowid, name, category, description)
        VALUES (new.id, new.name, new.category, new.description);
    END
    """,
    # Without this, a deleted item's words stay indexed under its id, and SQLite
    # can give that id to the next item.
    """
    CREATE TRIGGER item_search_after_delete AFTER DELETE ON item BEGIN
        INSERT INTO item_search(item_search, rowid, name, category, description)
        VALUES ('delete', old.id, old.name, old.category, old.description);
    END
    """,
    """
    CREATE TRIGGER item_search_after_update AFTER UPDATE ON item BEGIN
        INSERT INTO item_search(item_search, rowid, name, category, description)
        VALUES ('delete', old.id, old.name, old.category, old.description);
        INSERT INTO item_search(rowid, name, category, description)
        VALUES (new.id, new.name, new.category, new.description);
    END
    """,
    # Index the items saved before the index existed.
    "INSERT INTO item_search(item_search) VALUES ('rebuild')",
]


def create_search_index(connection: Connection) -> None:
    """Create the FTS5 index and its sync triggers if the database has none yet.

    create_all cannot create virtual tables or triggers, so this runs after it
    at startup. Run it inside one transaction so a failure leaves no half index.
    """
    exists = connection.execute(
        text("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'item_search'")
    ).first()
    if exists:
        return
    for statement in _CREATE_STATEMENTS:
        connection.execute(text(statement))
