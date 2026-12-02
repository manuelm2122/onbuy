"""Unit test for _annex_label in case_bundle.py (Excel-style column labels)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from case_bundle import _annex_label  # noqa: E402


def test_annex_label_single_letters():
    assert _annex_label(0) == "Anexo 1-A"
    assert _annex_label(1) == "Anexo 1-B"
    assert _annex_label(25) == "Anexo 1-Z"


def test_annex_label_double_letters():
    assert _annex_label(26) == "Anexo 1-AA"
    assert _annex_label(27) == "Anexo 1-AB"
    assert _annex_label(51) == "Anexo 1-AZ"
    assert _annex_label(52) == "Anexo 1-BA"
    assert _annex_label(77) == "Anexo 1-BZ"
    assert _annex_label(78) == "Anexo 1-CA"


def test_annex_label_sixty_unique():
    labels = [_annex_label(i) for i in range(60)]
    assert len(set(labels)) == 60
    assert labels[0] == "Anexo 1-A"
    assert labels[25] == "Anexo 1-Z"
    assert labels[26] == "Anexo 1-AA"
    assert labels[27] == "Anexo 1-AB"
    assert labels[52] == "Anexo 1-BA"
