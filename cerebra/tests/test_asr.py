from core.types import Perception


def test_perception_defaults():
    p = Perception(source="test", text="hello")
    assert p.source == "test"
    assert p.text == "hello"
    assert p.confidence == 1.0
