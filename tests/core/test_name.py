from mjooln.core.name import Name


def test_camel_to_snake():
    assert Name.camel_to_snake('ThisIsCamel') == 'this_is_camel'
    assert Name.camel_to_snake('AlsoCamel2') == 'also_camel2'
    assert Name.camel_to_snake('Very') == 'very'


def test_snake_to_camel():
    assert Name.snake_to_camel('this_is_snake') == 'ThisIsSnake'
    assert Name.snake_to_camel('this_snake') == 'ThisSnake'
    assert Name.snake_to_camel('this') == 'This'
