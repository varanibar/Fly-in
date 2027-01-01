"""Define regular expressions for parsing map declarations."""

# Standard library modules
import re
from typing import Any

# Project modules
from .errors import RegexErr


class Patterns:
    """Define the expected format of each map declaration.

    Uses regular expressions with named groups to validate
    declaration formats and extract fields for the parser.
    """

    _PAIR = r"""
            [ ]*                     # Optional leading spaces
            (?P<key>\w+)             # Declaration key
            :[ ]+                    # Colon followed by spaces
            (?P<value>.+)            # Declaration value
        """

    _NB_DRONES = r"""
            (?P<nb_drones>\+?\d+)    # Digits with an optional '+' sign
            [ ]*                     # Optional trailing spaces
        """

    _ZONE = r"""
            (?P<name>[^\s]+)         # Zone name without whitespace
            [ ]+                     # One or more spaces
            (?P<x>[^\s\[\]]+)        # X coordinate
            [ ]+                     # One or more spaces
            (?P<y>[^\s\[\]]+)        # Y coordinate
            (?:                      # Optional metadata block
                [ ]+                 # One or more spaces
                \[                   # Opening square bracket
                (?P<metadata>[^\[\]]+)  # Nonempty metadata content
                \]                   # Closing square bracket
            )?
            [ ]*                     # Optional trailing spaces
        """

    _CONNECTION = r"""
            (?P<start>[^-\s]+)       # First zone name
            -                        # Dash separating zone names
            (?P<end>[^-\s]+)         # Second zone name
            (?:                      # Optional metadata block
                [ ]+                 # One or more spaces
                \[                   # Opening square bracket
                (?P<metadata>[^\[\]]+)  # Nonempty metadata content
                \]                   # Closing square bracket
            )?
            [ ]*                     # Optional trailing spaces
        """

    # Associate each declaration with its regular expression.
    _EXPRESSIONS = {
        "pair": _PAIR,
        "nb_drones": _NB_DRONES,
        "zone": _ZONE,
        "connection": _CONNECTION,
    }

    # Expected formats displayed in error messages.
    _FORMATS = {
        "pair": "key: value",
        "nb_drones": "nb_drones: <positive_integer>",
        "zone": "hub: <name> <x> <y> [metadata]",
        "connection": "connection: <zone1>-<zone2> [metadata]",
    }

    @staticmethod
    def match_value(
            key: str,
            val: str,
            idx: int
            ) -> dict[str, Any]:
        """Match input against the corresponding declaration pattern.

        Args:
            key: Declaration or pattern name.
            val: Input string to validate.
            idx: Line number associated with the input.

        Returns:
            Dictionary containing the extracted named groups.
            Unmatched optional groups have a value of None.

        Raises:
            RegexErr: If the input does not match the expected format.
            KeyError: If no pattern exists for the given key.
        """

        # All hub declarations follow the same zone format.
        pattern_key = "zone" if key in ["start_hub", "end_hub", "hub"] else key

        pattern = Patterns._EXPRESSIONS[pattern_key]
        expected_format = Patterns._FORMATS[pattern_key]

        # Require the entire input to match the pattern.
        # re.VERBOSE allows whitespace and comments in regex definitions.
        match = re.fullmatch(
            pattern,
            val,
            re.VERBOSE
        )

        if match is None:
            raise RegexErr(
                idx=idx,
                input=val,
                type=f"invalid_format({key})",
                msg=f"Expected '{expected_format}'"
            )

        return match.groupdict()
