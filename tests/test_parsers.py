"""Unit tests for the device output parsers (no iPhone required)."""
from iphone_storage_inspector.device import _afc_names, _intify, parse_text_kv


def test_parse_colon_form():
    assert parse_text_kv("st_size: 4096\nst_ifmt: S_IFDIR") == {
        "st_size": "4096", "st_ifmt": "S_IFDIR"}


def test_parse_equals_form():
    d = parse_text_kv("FSTotalBytes=127993995264\nFSFreeBytes=8589934592")
    assert d["FSTotalBytes"] == "127993995264"
    assert d["FSFreeBytes"] == "8589934592"


def test_intify_strips_noise():
    assert _intify("127,993,995,264 bytes") == 127993995264
    assert _intify("nothing") == 0


def test_afc_names_newline_and_space():
    assert _afc_names(b"DCIM\nPhotoData\nPodcasts\n") == ["DCIM", "PhotoData", "Podcasts"]
    assert _afc_names(b". .. DCIM PhotoData") == ["DCIM", "PhotoData"]
