import pytest
from tools.recovery_upgrade_plan import plan

BASE = {'R006':'6','R007':'7','R008':'8','R009':'9','R010':'10','R012':'12'}

@pytest.mark.parametrize('old, expected', [
    ({k:v for k,v in BASE.items() if k!='R012'}, ('R010',True,False,False)),
    (BASE, ('R012',False,False,False)),
    ({**BASE,'R013':'13'}, ('R013',False,True,False)),
    ({**BASE,'R013':'13','R016':'16'}, ('R016',False,True,True)),
])
def test_exact_plan(old, expected):
    assert plan(BASE,old,'13','16') == expected

@pytest.mark.parametrize('old',[None,{}, {**BASE,'R016':'16'}, {**BASE,'R013':'wrong','R016':'16'}, {**BASE,'R013':'13','R016':'16','R021':'21'}, {**BASE,'R012':'wrong'}])
def test_reject_unknown(old):
    with pytest.raises(ValueError): plan(BASE,old,'13','16')
