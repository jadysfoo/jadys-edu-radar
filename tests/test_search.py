import copy
import pytest
from search import accepts, parse_query
from conftest import STAMP

CASES = [
    ("小学一年级10以内加减法",dict(subjects=["mathematics"],education_stages=["primary"],grades=["1"],topics=["10以内加减法"])),
    ("6岁儿童英语自然拼读",dict(subjects=["english"],age=6,topics=["自然拼读 Phonics"])),
    ("儿童英语听力音频",dict(subjects=["english"],resource_types=["audio"],topics=["英语听力"])),
    ("小学语文汉字识字",dict(subjects=["chinese"],education_stages=["primary"],topics=["汉字认知"])),
    ("可打印数学练习题",dict(subjects=["mathematics"],resource_types=["worksheets"],printable=True)),
    ("初中物理互动实验",dict(subjects=["physics"],education_stages=["middle_school"],resource_types=["interactive","experiments"])),
    ("高中数学函数学习",dict(subjects=["mathematics"],education_stages=["high_school"],topics=["函数"])),
    ("儿童Scratch编程",dict(subjects=["coding"],topics=["Scratch"])),
    ("无需API的教育工具",dict(api_required=False)),
    ("可以直接在线使用的教育游戏",dict(resource_types=["games"],direct_use=True,online_demo=True))
]


@pytest.mark.parametrize("query,expected",CASES)
def test_natural_language_requests(query,expected,record):
    filters = parse_query(query)
    for name,value in expected.items():
        if isinstance(value,list):
            assert set(value) <= set(filters[name])
        else:
            assert filters[name] == value
    row = copy.deepcopy(record)
    for field,value in filters.items():
        if field in row["usage"]:
            row["usage"][field] = value
        elif field=="topics":
            row["knowledge_points"] = value
        elif field!="age":
            row[field]=value
    assert accepts(row,filters,STAMP)
    row["safety"]["status"]="suspicious"
    assert not accepts(row,filters,STAMP)


@pytest.mark.parametrize("query",["自然拼讀","phonics","自然拼读"])
def test_multilingual(query):
    assert "自然拼读 Phonics" in parse_query(query)["topics"]


def test_strict_age_type_exclusion_and_unknown(record):
    assert not accepts(record,{"age":10},STAMP)
    assert not accepts(record,{"resource_types":["audio"]},STAMP)
    assert not accepts(record,{"api_required":False},STAMP)
    rule=parse_query("10以内加减法，不要20以内的")
    assert rule["exclude_terms"] == ["20以内加减法"]
    record["knowledge_points"]=["10以内加减法","20以内加减法"]
    assert not accepts(record,rule,STAMP)
    assert not accepts(record,{"education_systems":["China"]},STAMP)
