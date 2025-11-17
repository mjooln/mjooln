from mjooln import Key, Keys, Atom, Atoms

K1 = Key("this__is__one_key")
K2 = Key("this__is__two_key")
K3 = Key("this__is__three_key")
K4 = Key("three_key__is__different_key")
K5 = Key("three_key__is_different_key")
K6 = Key("two_key__is_different_key")

KEYS = Keys([K1, K2, K3, K4, K5, K6])

A1 = Atom.from_seed(
    "20251115T110203u340268Z___this__is__one_key___B2B774DD_C814_4B58_9E86_04DBE6AE55CB"
)
A2 = Atom.from_seed(
    "20251115T110203u341093Z___this__is__two_key___7C50B7B9_FAE9_4861_9539_6D00B54A0FC9"
)
A3 = Atom.from_seed(
    "20251115T110203u341233Z___this__is__three_key___F90021BA_2D89_4745_9AE3_7312BD0E7410"
)
A4 = Atom.from_seed(
    "20251115T110203u341322Z___three_key__is__different_key___E5FC397E_84BA_412F_8F76_ECF43AF1D7C3"
)
A5 = Atom.from_seed(
    "20251115T110203u341369Z___three_key__is_different_key___3F865D21_474E_4FF6_AFFB_6ED717BECD44"
)
A6 = Atom.from_seed(
    "20251115T110203u341404Z___two_key__is_different_key___83C8C891_F86E_42B2_B5FE_F27E55833D2A"
)


def test_list_behaviour():
    ats = Atoms([A1, A2, A3])
    assert A1 in ats
    assert A2 in ats
    assert A3 in ats
    assert ats[0] == A1
    assert ats[1] == A2
    assert ats[2] == A3
    assert ats[-1] == A3
    assert ats[-2] == A2
    assert ats[-3] == A1
    assert len(ats) == 3
    ats += A3
    assert len(ats) == 4
    assert len(ats.unique()) == 3
    li = [A1, A2, A3]
    ats = ats[:-1]
    for x, y in zip(ats, li):
        assert x == y


def test_filter():
    ks = Keys([K1, K2, K3, K4, K5, K6])
    ats = Atoms([A1, A2, A3, A4, A5, A6])
    for k in ks:
        fats = ats.filter(key=k)
        assert len(fats) == 1
        assert fats[0].key() == k
