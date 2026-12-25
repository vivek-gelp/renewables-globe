from shared.py import decode_line, encode_line, simplify


def test_line_text_round_trips_at_5_decimals():
    line = [[-179.99999, -54.80123], [0.0, 0.0], [55.27078, 25.20485], [179.99999, 71.5]]
    assert decode_line(encode_line(line)) == line
    assert encode_line([[-120.2, 38.5], [-120.95, 40.7], [-126.453, 43.252]]) == "_p~iF~ps|U_ulLnnqC_mqNvxq`@"  # Google's published example


def test_simplify_drops_points_on_a_straight_run():
    assert simplify([[0, 0], [1, 0.00001], [2, 0]], 0.0001) == [[0.0, 0.0], [2.0, 0.0]]
