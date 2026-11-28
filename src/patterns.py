
from typing import Any
from .errors import RegexErr
import re

class Patterns:
    _PAIR = r"""
            [ ]*              # Zero or more spaces
            (?P<key>[\w]+)    # Any word character
            :[ ]+             # Colon followed by one or more spaces
            (?P<value>[^:]+)  # one or more chars except ':'
        """

    _NB_DRONES = r"""
            (?P<nb_drones>[+]?[\d]+) # zero or one of '+', one or more digits
            [ ]*               # Zero or more spaces
        """

    _ZONE = r"""
            (?P<name>[^-\s\[\]]+)      # one or more of any non-whitespace character
            [ ]+               # one or more spaces
            (?P<x>[^\s\[\]]+)  # A character except: any whitespace and []
            [ ]+               # one or more spaces
            (?P<y>[^\s\[\]]+)  # A character except: any whitespace and []
            (?:                # Optional metadata
                [ ]+           # One or more spaces
                \[             # '['
                (?P<metadata>[^\[\]]+) # one or more chars except []
                \]             # '['
            )?
            [ ]*               # Zero or more spaces
        """

    _CONNECTION = r"""
            (?P<start>[^-\s\[\]]+) # one or more chars except '-' and any whitespace
            -                  # dash
            (?P<end>[^-\s\[\]]+)   # one or more chars except '-' and any whitespace
            (?:                # Optional
                [ ]+           # One or more spaces
                \[             # '['
                (?P<metadata>[^\[\]]+) # one or more chars except []
                \]             # '['
            )?
            [ ]*               # Zero or more spaces
        """

    _EXPRESSIONS = {
        "pair": _PAIR,
        "nb_drones": _NB_DRONES,
        "zone": _ZONE,
        "connection": _CONNECTION,
    }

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

        pattern_key = "zone" if key in ["start_hub", "end_hub", "hub"] else key

        pattern = Patterns._EXPRESSIONS[pattern_key]
        format = Patterns._FORMATS[pattern_key]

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
                msg=f"Expected '{format}'"
            )

        return match.groupdict()

