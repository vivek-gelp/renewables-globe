from shared.py.countries import INDIA_STATES


def test_india_state_codes_follow_current_iso_3166_2():
    # ISO 3166-2:IN changed these codes (Telangana IN-TG -> IN-TS, Odisha IN-OR -> IN-OD,
    # Chhattisgarh IN-CT -> IN-CG); the source register and plants/v1 state_code use the current list.
    assert INDIA_STATES["telangana"] == "IN-TS"
    assert INDIA_STATES["odisha"] == "IN-OD"
    assert INDIA_STATES["chhattisgarh"] == "IN-CG"
    assert not {"IN-TG", "IN-OR", "IN-CT"} & set(INDIA_STATES.values())
    assert len(set(INDIA_STATES.values())) == len(INDIA_STATES)
