import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from common import *
from validate import validate
from classify import classify
from transform import transform
from import_data import dry_run

def test_real_source():
    assert digest(RAW)=="c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6"
    report=validate(RAW)
    assert report["total"]==515
    result=classify(read(RAW))
    assert all(f["properties"]["_review"]["status"]=="pendiente" for f in result["features"])
    assert not dry_run(result)["eligible"]

def fixture(coords):
    return {"type":"Feature","id":"way/1","properties":{"@id":"way/1"},"geometry":{"type":"Polygon","coordinates":coords}}

def test_holes_and_invalid():
    import pytest
    outer=[[0,0],[5,0],[5,5],[0,5],[0,0]];hole=[[1,1],[1,2],[2,2],[2,1],[1,1]]
    f=fixture([outer,hole]);result=transform(f)
    assert len(result["geometry"]["coordinates"][0])==2
    assert result["properties"]["@id"]=="way/1"
    with pytest.raises(ValueError): transform(fixture([[[0,0],[2,2],[0,2],[2,0],[0,0]]]))
