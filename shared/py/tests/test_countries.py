from shared.py.countries import INDIA_STATES

# ISO 3166-2:IN as of the 23 Nov 2023 update (28 states, 8 union territories).
CURRENT = {
    "IN-AN", "IN-AP", "IN-AR", "IN-AS", "IN-BR", "IN-CH", "IN-CG", "IN-DH", "IN-DL", "IN-GA", "IN-GJ", "IN-HR",
    "IN-HP", "IN-JK", "IN-JH", "IN-KA", "IN-KL", "IN-LA", "IN-LD", "IN-MP", "IN-MH", "IN-MN", "IN-ML", "IN-MZ",
    "IN-NL", "IN-OD", "IN-PY", "IN-PB", "IN-RJ", "IN-SK", "IN-TN", "IN-TS", "IN-TR", "IN-UP", "IN-UK", "IN-WB",
}


def test_india_state_codes_follow_current_iso_3166_2():
    # The 2023 update changed Telangana IN-TG -> IN-TS, Odisha IN-OR -> IN-OD, Chhattisgarh IN-CT -> IN-CG
    # and Uttarakhand IN-UT -> IN-UK; the source register and plants/v1 state_code use the current list.
    assert INDIA_STATES["telangana"] == "IN-TS"
    assert INDIA_STATES["odisha"] == "IN-OD"
    assert INDIA_STATES["chhattisgarh"] == "IN-CG"
    assert INDIA_STATES["uttarakhand"] == "IN-UK"
    assert not {"IN-TG", "IN-OR", "IN-CT", "IN-UT"} & set(INDIA_STATES.values())


def test_every_state_and_union_territory_has_its_code():
    assert set(INDIA_STATES.values()) == CURRENT
    assert len(set(INDIA_STATES.values())) == len(INDIA_STATES)
