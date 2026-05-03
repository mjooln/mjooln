from mjooln import Serializer


class TestJsonRoundtrip:
    def test_dumps_loads(self):
        data = {"key": "value", "number": 42, "nested": {"a": [1, 2, 3]}}
        s = Serializer.json_dumps(data)
        assert isinstance(s, str)
        result = Serializer.json_loads(s)
        assert result == data

    def test_dumps_compact(self):
        data = {"key": "value"}
        compact = Serializer.json_dumps(data, human=False)
        human = Serializer.json_dumps(data, human=True)
        assert len(compact) < len(human)


class TestYamlRoundtrip:
    def test_dumps_loads(self):
        data = {"key": "value", "items": [1, 2, 3]}
        s = Serializer.yaml_dumps(data)
        assert isinstance(s, str)
        result = Serializer.yaml_loads(s)
        assert result == data


class TestCrossFormat:
    def test_json_to_yaml(self):
        data = {"key": "value", "number": 42}
        json_str = Serializer.json_dumps(data)
        yaml_str = Serializer.json_to_yaml(json_str)
        result = Serializer.yaml_loads(yaml_str)
        assert result == data

    def test_yaml_to_json(self):
        data = {"key": "value", "number": 42}
        yaml_str = Serializer.yaml_dumps(data)
        json_str = Serializer.yaml_to_json(yaml_str)
        result = Serializer.json_loads(json_str)
        assert result == data
