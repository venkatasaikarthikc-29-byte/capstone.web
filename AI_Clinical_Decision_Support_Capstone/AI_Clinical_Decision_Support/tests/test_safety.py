from safety import emergency_flags

def test_no_flags():
    assert emergency_flags(["fever"]) == []

def test_chest_pain_flag():
    assert "Chest pain" in emergency_flags(["chest_pain"])

def test_multiple_flags():
    result = emergency_flags(["chest_pain", "breathing_difficulty"])
    assert len(result) == 2
