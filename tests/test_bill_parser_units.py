"""
Unit tests for bill_parser helper functions.

These tests focus on individual parsing functions in isolation,
without requiring full PDF files.
"""
import pytest
from datetime import date
import sys
from pathlib import Path

# Add parent of parent directory to path (the directory containing family_mobile_ledger)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from family_mobile_ledger.bill_parser import _parse_dates


class TestParseDates:
    """Tests for the _parse_dates() helper function."""

    def test_parse_dates_standard_format(self):
        """Test date extraction with standard bill format."""
        text = """
        Bill issue date Mar 24, 2025
        Your bill period Mar 04 - Apr 03
        TOTAL DUE $393.59
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 3, 24)
        assert result['cycle_start'] == date(2025, 3, 4)
        assert result['cycle_end'] == date(2025, 4, 3)

    def test_parse_dates_fallback_due_by_pattern(self):
        """Test date extraction using 'due by' fallback pattern."""
        text = """
        Your bill is due by Apr 24, 2025
        bill period Apr 04 - May 03
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 4, 24)
        assert result['cycle_start'] == date(2025, 4, 4)
        assert result['cycle_end'] == date(2025, 5, 3)

    def test_parse_dates_year_wraparound(self):
        """Test handling of year boundary (Dec to Jan)."""
        text = """
        Bill issue date Jan 03, 2025
        bill period Dec 04 - Jan 03
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 1, 3)
        assert result['cycle_start'] == date(2024, 12, 4)
        # Year wraparound: cycle_end should be in 2025
        assert result['cycle_end'] == date(2025, 1, 3)

    def test_parse_dates_between_keyword(self):
        """Test cycle parsing with 'between' keyword."""
        text = """
        Bill issue date Jun 24, 2025
        between Jun 04 - Jul 03
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 6, 24)
        assert result['cycle_start'] == date(2025, 6, 4)
        assert result['cycle_end'] == date(2025, 7, 3)

    def test_parse_dates_case_insensitive(self):
        """Test that date parsing is case-insensitive."""
        text = """
        BILL ISSUE DATE MAY 24, 2025
        BILL PERIOD MAY 04 - JUN 03
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 5, 24)
        assert result['cycle_start'] == date(2025, 5, 4)
        assert result['cycle_end'] == date(2025, 6, 3)

    def test_parse_dates_fallback_when_cycle_missing(self):
        """Test fallback cycle calculation when cycle dates not found."""
        text = """
        Bill issue date Mar 24, 2025
        TOTAL DUE $100.00
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 3, 24)
        # Fallback logic: cycle_end = issue_date
        assert result['cycle_end'] == date(2025, 3, 24)
        # Cycle start should be approximately 4th of previous month
        assert result['cycle_start'].day == 4
        assert result['cycle_start'].month == 2  # February
        assert result['cycle_start'].year == 2025

    def test_parse_dates_single_digit_day(self):
        """Test parsing with single-digit day numbers."""
        text = """
        Bill issue date Mar 3, 2025
        bill period Mar 4 - Apr 3
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 3, 3)
        assert result['cycle_start'] == date(2025, 3, 4)
        assert result['cycle_end'] == date(2025, 4, 3)

    def test_parse_dates_missing_raises_error(self):
        """Test that missing date information raises ValueError."""
        text = """
        This is a bill with no dates
        TOTAL DUE $100.00
        """

        with pytest.raises(ValueError, match="Could not find bill issue or due date"):
            _parse_dates(text)

    def test_parse_dates_with_extra_whitespace(self):
        """Test parsing handles extra whitespace correctly."""
        text = """
        Bill issue date    Jun   24,   2025
        bill   period   Jun  04  -  Jul  03
        """

        result = _parse_dates(text)

        assert result['issue_date'] == date(2025, 6, 24)
        assert result['cycle_start'] == date(2025, 6, 4)
        assert result['cycle_end'] == date(2025, 7, 3)

    def test_parse_dates_validates_cycle_order(self):
        """Test that year wraparound is properly handled."""
        # December to January should correctly increment year
        text = """
        Bill issue date Jan 15, 2025
        bill period Dec 20 - Jan 19
        """

        result = _parse_dates(text)

        # cycle_start should be in previous year
        assert result['cycle_start'] == date(2024, 12, 20)
        # cycle_end should be in current year
        assert result['cycle_end'] == date(2025, 1, 19)
        # Sanity check: end should be after start
        assert result['cycle_end'] > result['cycle_start']
