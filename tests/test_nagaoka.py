import datetime as dt

import nagaoka as k
import pytest

HEAD = ",".join(k.COLUMNS)
ROW = "22,平成26年6月27日 目撃,目撃,栃尾,田之口,県道走行中。,138.976179,37.43206189,目撃"


def csv_of(*lines):
    return (HEAD + "\n" + "\n".join(lines) + "\n").encode()


def test_parse_date():
    assert k.parse_date("平成26年6月27日 目撃") == (dt.date(2014, 6, 27), "目撃")
    assert k.parse_date("令和元年5月1日 痕跡") == (dt.date(2019, 5, 1), "痕跡")
    with pytest.raises(ValueError):
        k.parse_date("2014/6/27")


def test_parse_csv_ok_and_encodings():
    r = k.parse_csv(csv_of(ROW), "utf-8")[0]
    assert r["_date"] == dt.date(2014, 6, 27) and r["_kind"] == "目撃" and r["_lon"] == 138.976179
    assert k.parse_csv(csv_of(ROW).decode().encode("cp932"), "cp932")[0]["場所"] == "田之口"


def test_kind_word_and_classification_may_differ():
    r = k.parse_csv(csv_of(ROW[:-2] + "痕跡"), "utf-8")[
        0
    ]  # the source has such rows; they are kept as they are
    assert r["_kind"] == "目撃" and r["分類"] == "痕跡"


@pytest.mark.parametrize(
    "bad",
    [
        ROW.replace("138.976179,37.43206189", "37.43206189,138.976179"),
        ROW.replace("平成26年", "26年"),
    ],
)
def test_refuses(bad):
    with pytest.raises(ValueError):
        k.parse_csv(csv_of(bad), "utf-8")


def test_two_fiscal_years():
    assert list(k.FILES) == [2014, 2015]
