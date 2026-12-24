from services.jobs.build_grid_world import country_codes
from services.research.grid_world_spike import drop_hidden
from shared.py import decode_line, encode_line


def test_rows_inside_russia_are_never_stored():
    def line(i, pts):
        return [i, "line", "330000", None, None, None, None, encode_line(pts)]

    lines = {"w1": line("w1", [[40.0, 56.0], [41.0, 56.2]]),        # near Vladimir
             "w2": line("w2", [[24.0, 56.9], [25.0, 57.0]]),        # Latvia
             "w3": line("w3", [[27.5, 61.0], [31.0, 60.5]])}        # Finland to Russia
    subs = {"w8": ["w8", "330000", "x", None, 56.0, 40.0], "w9": ["w9", "330000", "y", None, 56.9, 24.0]}
    kept_lines, kept_subs, report = drop_hidden(lines, subs)
    assert set(kept_lines) == {"w2", "w3"} and set(kept_subs) == {"w9"}
    assert report == {"RUS": {"removed": 1, "cut": 1, "substations": 1}}
    crossing = decode_line(kept_lines["w3"][-1])
    assert crossing[0] == [27.5, 61.0] and not (country_codes([p[1] for p in crossing], [p[0] for p in crossing]) == "RUS").any()
