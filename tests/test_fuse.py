from retrieve import fuse


def test_single_list_keeps_order():
    assert fuse([[1, 2]]) == [1, 2]


def test_chunk_in_both_lists_wins():
    assert fuse([[1, 2], [3, 2]])[0] == 2


def test_all_chunks_are_returned():
    assert set(fuse([[7, 3, 9], [3, 7, 5]])) == {7, 3, 9, 5}