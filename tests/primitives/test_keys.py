from mjooln import Key, Keys

K1 = Key("this__is__one_key")
K2 = Key("this__is__two_key")
K3 = Key("this__is__three_key")
K4 = Key("three_key__is__different_key")
K5 = Key("three_key__is_different_key")
K6 = Key("two_key__is_different_key")


def test_list_behaviour():
    ks = Keys([K1, K2, K3])
    assert K1 in ks
    assert K2 in ks
    assert K3 in ks
    assert ks[0] == K1
    assert ks[1] == K2
    assert ks[2] == K3
    assert ks[-1] == K3
    assert ks[-2] == K2
    assert ks[-3] == K1
    assert len(ks) == 3
    ks += K3
    assert len(ks) == 4
    assert len(ks.unique()) == 3
    li = [K1, K2, K3]
    ks = ks[:-1]
    for x, y in zip(ks, li):
        assert x == y


def test_filter():
    ks = Keys([K1, K2, K3, K4, K5, K6])
    assert len(ks) == 6
    assert len(ks.filter(first="this")) == 3
    assert len(ks.filter(last="is_different_key")) == 2
    assert len(ks.filter(contains="is")) == 4
    assert len(ks.filter(width=2)) == 2
    assert len(ks.filter(width=3)) == 4
