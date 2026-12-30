"""The census's ages of homes: the table's block groups and periods, and the numbers beside the outlines."""

from types import SimpleNamespace

import pytest

from atlas.importers import acs_housing_age as acs


def dbase(fields: dict[str, int], rows: list[tuple[str, ...]]) -> bytes:
    size = 1 + sum(fields.values())
    head = bytes([3, 0, 0, 0]) + len(rows).to_bytes(4, "little") + (33 + 32 * len(fields)).to_bytes(2, "little") + size.to_bytes(2, "little") + bytes(20)
    head += b"".join(name.encode().ljust(11, b"\0") + b"C" + bytes(4) + bytes([wide]) + bytes(15) for name, wide in fields.items()) + b"\r"
    return head + b"".join(b" " + b"".join(value.encode().ljust(wide) for value, wide in zip(row, fields.values(), strict=True)) for row in rows)


def test_a_column_of_the_table_beside_the_outlines():
    table = dbase({"STATEFP": 2, "GEOID": 12}, [("42", "421010001001"), ("34", "340076001002")])
    assert acs._column(table, "GEOID") == ["421010001001", "340076001002"]
    with pytest.raises(ValueError, match="no column"):
        acs._column(table, "NAME")


def test_homes_come_by_block_group_with_the_oldest_first(tmp_path, monkeypatch):
    numbers = [f"B25034_E{n:03d}" for n in range(1, 12)]
    file = tmp_path / acs.TABLE
    file.write_text("\n".join(["|".join(["GEO_ID", *numbers]),
                               "|".join(["1500000US421010001001", "120", "0", "0", "0", "0", "0", "0", "0", "0", "20", "100"]),
                               "|".join(["1400000US42101000100", *["9"] * 11]), "|".join(["1500000US360610001001", *["9"] * 11])]) + "\n")
    monkeypatch.setattr(acs, "raw_path", lambda *_: file)
    found = acs.homes({acs.TABLE: SimpleNamespace(sha256="")}, tmp_path)
    assert list(found) == ["421010001001"]
    assert len(acs.PERIODS) == len(acs.COLUMNS) == 10
    assert found["421010001001"].tolist() == [100, 20, 0, 0, 0, 0, 0, 0, 0, 0]
