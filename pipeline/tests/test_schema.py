"""Checks that the schema constraints enforce the data model rules.

Needs a PostGIS server: run `docker compose up -d db` at the repo root and set
ATLAS_TEST_DATABASE_URL=postgresql://atlas:atlas@localhost:54330/atlas
Each run creates and drops its own database on that server.
"""

import os
import uuid

import psycopg
import pytest
from psycopg import sql
from psycopg.types.json import Jsonb

from atlas.db import migrate

pytestmark = pytest.mark.db

SERVER_URL = os.environ.get("ATLAS_TEST_DATABASE_URL")


@pytest.fixture(scope="module")
def database():
    if not SERVER_URL:
        if os.environ.get("CI"):
            pytest.fail("ATLAS_TEST_DATABASE_URL must be set in CI")
        pytest.skip("ATLAS_TEST_DATABASE_URL is not set")
    name = f"atlas_test_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(SERVER_URL, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    url = psycopg.conninfo.make_conninfo(SERVER_URL, dbname=name)
    try:
        with psycopg.connect(url) as conn:
            assert migrate(conn) == ["0001_init.sql"]
            assert migrate(conn) == []
            conn.execute(
                "INSERT INTO atlas.source (source_id, name, version, record)"
                " VALUES ('test-source', 'Test', '1', %s)",
                (Jsonb({}),),
            )
            conn.execute(
                "INSERT INTO atlas.reconstruction VALUES"
                " ('test-recon', 'test-source', 'Test reconstruction', 'For tests')"
            )
            conn.commit()
        yield url
    finally:
        with psycopg.connect(SERVER_URL, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture
def conn(database):
    with psycopg.connect(database) as conn:
        with conn.transaction(force_rollback=True):
            yield conn


VALID = {
    "evidence_class": "observation",
    "reconstruction_id": None,
    "method": "dated shoreline",
    "chronology_status": "converted",
    "valid_from": -19999,
    "valid_to": -18000,
    "original_date": "21.0-20.0",
    "original_unit": "ka BP",
    "original_epoch": 1950,
    "uncertainty_state": "unknown",
    "geom": "POLYGON((0 0, 1 0, 1 1, 0 1, 0 0))",
}


def insert(conn, **overrides):
    row = VALID | overrides
    feature_id = conn.execute(
        "INSERT INTO atlas.feature (layer, kind) VALUES ('coastline', 'shoreline') RETURNING feature_id"
    ).fetchone()[0]
    columns = [k for k in row if k != "geom"]
    query = sql.SQL(
        "INSERT INTO atlas.feature_version (feature_id, source_id, geom, {cols})"
        " VALUES (%s, 'test-source', ST_GeomFromText(%s, 4326), {vals}) RETURNING version_id"
    ).format(
        cols=sql.SQL(", ").join(map(sql.Identifier, columns)),
        vals=sql.SQL(", ").join(sql.Placeholder() * len(columns)),
    )
    return conn.execute(query, [feature_id, row["geom"], *(row[c] for c in columns)]).fetchone()[0]


def rejects(conn, constraint, **overrides):
    with pytest.raises(psycopg.errors.CheckViolation) as excinfo:
        with conn.transaction():
            insert(conn, **overrides)
    assert excinfo.value.diag.constraint_name == constraint


def test_valid_rows_insert(conn):
    insert(conn)
    insert(conn, evidence_class="reconstruction", reconstruction_id="test-recon")
    insert(conn, evidence_class="derived_estimate", reconstruction_id="test-recon")
    insert(conn, uncertainty_state="quantified", uncertainty_kind="sigma1",
           uncertainty_value=12.0, uncertainty_unit="m")
    insert(conn, uncertainty_state="quantified", uncertainty_kind="minmax",
           uncertainty_min=-130.0, uncertainty_max=-110.0, uncertainty_unit="m")
    insert(conn, uncertainty_state="qualitative", uncertainty_text="poorly constrained")


def test_uncalibrated_age_has_no_year_range(conn):
    version_id = insert(conn, chronology_status="uncalibrated", valid_from=None, valid_to=None,
                        original_date="12400 ± 80", original_unit="14C yr BP", original_epoch=None)
    (valid_years,) = conn.execute(
        "SELECT valid_years FROM atlas.feature_version WHERE version_id = %s", (version_id,)
    ).fetchone()
    assert valid_years is None
    (matches,) = conn.execute(
        "SELECT count(*) FROM atlas.feature_version WHERE valid_years @> 0"
    ).fetchone()
    assert matches == 0


def test_year_range_query_spans_year_zero(conn):
    insert(conn, valid_from=-5, valid_to=5)
    (matches,) = conn.execute(
        "SELECT count(*) FROM atlas.feature_version WHERE valid_years @> 0 AND valid_years @> 5"
    ).fetchone()
    assert matches == 1


def test_converted_needs_years(conn):
    rejects(conn, "valid_time_matches_status", valid_from=None, valid_to=None)
    rejects(conn, "valid_time_matches_status", valid_to=None)


def test_unconverted_has_no_years(conn):
    rejects(conn, "valid_time_matches_status", chronology_status="no_epoch")


def test_valid_time_ordered(conn):
    rejects(conn, "valid_time_ordered", valid_from=-100, valid_to=-200)


def test_evidence_class_matches_reconstruction(conn):
    rejects(conn, "evidence_matches_reconstruction", reconstruction_id="test-recon")
    rejects(conn, "evidence_matches_reconstruction", evidence_class="reconstruction")


def test_uncertainty_matches_state(conn):
    rejects(conn, "uncertainty_matches_state", uncertainty_value=5.0)
    rejects(conn, "uncertainty_matches_state", uncertainty_state="quantified")
    rejects(conn, "uncertainty_matches_state", uncertainty_state="quantified",
            uncertainty_kind="sigma1", uncertainty_value=5.0)
    rejects(conn, "uncertainty_matches_state", uncertainty_state="quantified",
            uncertainty_kind="minmax", uncertainty_min=5.0, uncertainty_max=1.0, uncertainty_unit="m")
    rejects(conn, "uncertainty_matches_state", uncertainty_state="qualitative")


def test_invalid_geometry_rejected(conn):
    rejects(conn, "geom_valid", geom="POLYGON((0 0, 1 1, 1 0, 0 1, 0 0))")
