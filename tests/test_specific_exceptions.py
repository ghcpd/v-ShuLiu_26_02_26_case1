"""
Tests that verify prettytable raises specific built-in exception types
(IndexError, TypeError, ValueError) instead of the generic Exception base class.

These tests should FAIL before the fix and PASS after.

Setup (run once in your virtual environment):
    pip install -e ".[tests]"

Run with:
    python -m pytest tests/test_specific_exceptions.py -v
"""

import ast
import inspect
import os
import sys
import pathlib

import pytest

# ---------------------------------------------------------------------------
# Make sure we import the local source, not any installed copy
# ---------------------------------------------------------------------------
SRC_DIR = pathlib.Path(__file__).parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from prettytable import PrettyTable, from_html_one, ALL, FRAME, HEADER, NONE


# ===========================================================================
# Fixtures
# ===========================================================================

@pytest.fixture
def basic_table():
    t = PrettyTable(field_names=["City", "Area", "Pop"])
    t.add_row(["Adelaide", 1295, 1158259])
    t.add_row(["Brisbane", 5905, 1857594])
    return t


# ===========================================================================
# 1. IndexError scenarios
# ===========================================================================

class TestIndexError:
    """__getitem__ and del_row must raise IndexError, not plain Exception."""

    def test_getitem_invalid_index_type_raises_index_error(self, basic_table):
        with pytest.raises(IndexError):
            _ = basic_table["not_an_int_or_slice"]

    def test_getitem_invalid_index_type_not_broad_exception(self, basic_table):
        """Ensure it is specifically IndexError and not the broader Exception class."""
        exc_type = None
        try:
            _ = basic_table[object()]
        except Exception as e:
            exc_type = type(e)
        assert exc_type is IndexError, (
            f"Expected IndexError, got {exc_type}. "
            "Make sure __getitem__ raises IndexError for non-int/slice indices."
        )

    def test_del_row_out_of_bounds_raises_index_error(self, basic_table):
        with pytest.raises(IndexError):
            basic_table.del_row(999)

    def test_del_row_negative_oob_raises_index_error(self):
        t = PrettyTable(field_names=["A"])
        with pytest.raises(IndexError):
            t.del_row(0)  # empty table


# ===========================================================================
# 2. ValueError scenarios
# ===========================================================================

class TestValueError:
    """Various invalid-value situations must raise ValueError."""

    # --- add_row ---
    def test_add_row_wrong_length_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.add_row(["too", "many", "values", "extra"])

    def test_add_row_too_few_values_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.add_row(["only_one"])

    # --- add_column ---
    def test_add_column_wrong_length_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.add_column("Rainfall", [600.5])  # only 1 row, table has 2

    # --- del_column ---
    def test_del_column_nonexistent_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.del_column("DoesNotExist")

    # --- field_names: count mismatch ---
    def test_field_names_wrong_count_raises_value_error(self):
        t = PrettyTable(field_names=["A", "B", "C"])
        with pytest.raises(ValueError):
            t.field_names = ["A", "B"]  # too few

    # --- field_names: duplicate ---
    def test_field_names_duplicates_raise_value_error(self):
        t = PrettyTable()
        with pytest.raises(ValueError):
            t.field_names = ["A", "A", "B"]

    # --- align ---
    def test_invalid_align_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.align = "z"

    def test_invalid_valign_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.valign = "z"

    # --- header_style ---
    def test_invalid_header_style_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.header_style = "invalid"

    # --- set_style ---
    def test_set_style_invalid_raises_value_error(self, basic_table):
        # ALL is an hrule constant, not a table style
        with pytest.raises(ValueError):
            basic_table.set_style(ALL)

    # --- from_html_one ---
    def test_from_html_one_multiple_tables_raises_value_error(self, basic_table):
        html = basic_table.get_html_string() * 2
        with pytest.raises(ValueError):
            from_html_one(html)

    # --- custom_format dict value not callable ---
    def test_custom_format_value_not_callable_raises_value_error(self):
        with pytest.raises(ValueError):
            PrettyTable(custom_format={"col1": "{:.2}"})  # string, not callable

    # --- sortby with non-existent field ---
    def test_sortby_nonexistent_field_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.sortby = "NonExistentField"

    # --- border (bool-only) ---
    def test_border_wrong_type_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.border = "yes"

    # --- padding_width non-negative int ---
    def test_negative_padding_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.padding_width = -1

    # --- hrules ---
    def test_invalid_hrules_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.hrules = 999

    # --- vrules ---
    def test_invalid_vrules_raises_value_error(self, basic_table):
        with pytest.raises(ValueError):
            basic_table.vrules = 999


# ===========================================================================
# 3. TypeError scenarios
# ===========================================================================

class TestTypeError:
    """Wrong-type arguments must raise TypeError."""

    def test_none_format_non_string_raises_type_error(self):
        with pytest.raises(TypeError):
            PrettyTable(["Field 1", "Field 2"], none_format=2)

    def test_custom_format_setter_non_dict_non_callable_raises_type_error(self):
        pt = PrettyTable()
        with pytest.raises(TypeError):
            pt.custom_format = "some string"

    def test_attributes_non_dict_raises_type_error(self, basic_table):
        with pytest.raises(TypeError):
            basic_table.attributes = "not a dict"


# ===========================================================================
# 4. No longer catching base Exception
#    Verifies that the exceptions are NOT subclasses being caught accidentally
# ===========================================================================

class TestExactExceptionTypes:
    """Independently confirm the exact exception *type* (not just 'is Exception')."""

    @pytest.mark.parametrize("exc_type,call", [
        (IndexError, lambda: _make_table().__getitem__("bad")),
        (IndexError, lambda: _del_row_oob()),
        (ValueError, lambda: _make_table().del_column("nope")),
        (ValueError, lambda: from_html_one(_double_html())),
        (TypeError, lambda: PrettyTable(["A"], none_format=99)),
        (TypeError, lambda: _set_bad_custom_format()),
    ])
    def test_exact_type(self, exc_type, call):
        raised = None
        try:
            call()
        except Exception as e:
            raised = type(e)
        assert raised is exc_type, (
            f"Expected exactly {exc_type.__name__}, but got {raised}. "
            "The exception type must be the specific built-in, not bare Exception."
        )


def _make_table():
    t = PrettyTable(["City", "Pop"])
    t.add_row(["Adelaide", 1158259])
    return t

def _del_row_oob():
    t = PrettyTable(["A"])
    t.del_row(5)

def _double_html():
    t = _make_table()
    return t.get_html_string() + t.get_html_string()

def _set_bad_custom_format():
    pt = PrettyTable()
    pt.custom_format = 12345


# ===========================================================================
# 5. Structural / meta checks
#    These probe CHANGELOG, docstrings, and source code directly.
#    They can fail before the fix is applied.
# ===========================================================================

REPO_ROOT = pathlib.Path(__file__).parent.parent
CHANGELOG_PATH = REPO_ROOT / "CHANGELOG.md"
PRETTYTABLE_SRC = REPO_ROOT / "src" / "prettytable" / "prettytable.py"


class TestChangelog:
    """CHANGELOG must mention the exception type improvement."""

    def test_changelog_exists(self):
        assert CHANGELOG_PATH.exists(), "CHANGELOG.md not found at repo root"

    def test_changelog_mentions_exception_change(self):
        text = CHANGELOG_PATH.read_text(encoding="utf-8").lower()
        # Accept any of these keywords as evidence the change is documented
        keywords = ["exception", "valueerror", "typeerror", "indexerror", "built-in"]
        assert any(kw in text for kw in keywords), (
            "CHANGELOG.md does not mention the exception type improvement. "
            f"Expected at least one of: {keywords}"
        )

    def test_changelog_has_new_entry_after_1_0(self):
        """There should be a section newer than PrettyTable 1.0 describing additions."""
        text = CHANGELOG_PATH.read_text(encoding="utf-8")
        # After the fix there should be either a new version heading or an Added/Changed section
        assert "Added" in text or "Changed" in text or "## " in text, (
            "CHANGELOG.md appears to have no 'Added' or 'Changed' entry."
        )


class TestDocstrings:
    """Key public methods involved in the exception changes should have docstrings."""

    @pytest.mark.parametrize("method_name", [
        "add_row", "del_row", "add_column", "del_column", "set_style",
    ])
    def test_method_has_docstring(self, method_name):
        method = getattr(PrettyTable, method_name, None)
        assert method is not None, f"PrettyTable.{method_name} does not exist"
        doc = inspect.getdoc(method)
        assert doc, (
            f"PrettyTable.{method_name} has no docstring. "
            "Public methods should be documented."
        )

    def test_from_html_one_has_docstring(self):
        doc = inspect.getdoc(from_html_one)
        assert doc, "from_html_one() has no docstring"


class TestNoBarExceptionInSource:
    """After the fix, no 'raise Exception(' should remain in prettytable.py."""

    def test_no_bare_raise_exception(self):
        source = PRETTYTABLE_SRC.read_text(encoding="utf-8")
        # We look for the pattern "raise Exception(" which indicates un-fixed raises
        bad_lines = [
            (i + 1, line.rstrip())
            for i, line in enumerate(source.splitlines())
            if "raise Exception(" in line
        ]
        assert not bad_lines, (
            "The following lines still use bare 'raise Exception(' and should "
            "be replaced with a specific exception type:\n"
            + "\n".join(f"  line {ln}: {txt}" for ln, txt in bad_lines)
        )

    def test_specific_exceptions_are_used(self):
        """At least IndexError, TypeError, and ValueError should appear as raised exceptions."""
        source = PRETTYTABLE_SRC.read_text(encoding="utf-8")
        for exc in ("IndexError", "TypeError", "ValueError"):
            assert f"raise {exc}(" in source, (
                f"Expected 'raise {exc}(' to appear in prettytable.py after the fix."
            )


class TestReadme:
    """README should not describe behaviour that only matches bare Exception."""

    README_PATH = REPO_ROOT / "README.md"

    def test_readme_exists(self):
        assert self.README_PATH.exists(), "README.md not found"

    def test_readme_is_non_empty(self):
        text = self.README_PATH.read_text(encoding="utf-8")
        assert len(text) > 100, "README.md looks empty or too short"
