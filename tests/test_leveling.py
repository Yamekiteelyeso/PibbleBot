from cogs.community import level_for
def test_level_for():
    assert level_for(0)==0
    assert level_for(99)==0
    assert level_for(100)==1
    assert level_for(400)==2
