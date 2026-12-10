from daily_text_widget.text_utils import describe_special_chars, normalize_text


def test_keeps_accents_and_typographic_punctuation():
    text = "Ele ‘se apegará’ à “esposa” — § 3 …"

    assert normalize_text(text) == text


def test_composes_decomposed_accents():
    decomposed = "a\u0301"  # 'a' + acento agudo combinante

    assert normalize_text(decomposed) == "á"


def test_removes_invisible_and_private_use_characters():
    assert normalize_text("a\u200bb\u2060c\ue000d\u00ade") == "abcde"


def test_replaces_special_spaces_with_plain_space():
    assert normalize_text("a\u00a0b\u202fc\u2009d") == "a b c d"


def test_collapses_whitespace_and_newlines():
    assert normalize_text("  a \n\t b   c ") == "a b c"


def test_ascii_quotes_option():
    assert normalize_text("‘a’ “b”", ascii_quotes=True) == "'a' \"b\""


def test_describe_special_chars_ignores_letters_and_counts_others():
    rows = describe_special_chars("café ‘x’ ‘y’ \ue000")

    by_char = {r[0]: r for r in rows}
    assert "é" not in by_char
    assert by_char["\u2018"][1:3] == (0x2018, "Pi")
    assert by_char["\u2018"][4] == 2
    assert by_char["\ue000"][2] == "Co"
