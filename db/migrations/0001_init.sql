-- Core data model. Rules: docs/spec.md section 5, plus the chronology and
-- uncertainty-display skills. Constraints enforce those rules so that an
-- import script cannot write a record that breaks them.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE SCHEMA atlas;

CREATE TYPE atlas.layer AS ENUM (
  'terrain', 'coastline', 'ice', 'inland_water', 'biome', 'landscape_change'
);
CREATE TYPE atlas.evidence_class AS ENUM ('observation', 'reconstruction', 'derived_estimate');
-- converted: valid_from and valid_to hold astronomical years.
-- uncalibrated: a radiocarbon age waiting for calibration. No calendar year yet.
-- no_epoch: a BP age whose source names no reference epoch. No calendar year.
CREATE TYPE atlas.chronology_status AS ENUM ('converted', 'uncalibrated', 'no_epoch');
CREATE TYPE atlas.uncertainty_state AS ENUM ('quantified', 'qualitative', 'unknown');
CREATE TYPE atlas.uncertainty_kind AS ENUM ('sigma1', 'sigma2', 'range95', 'minmax');

CREATE DOMAIN atlas.slug AS text CHECK (VALUE ~ '^[a-z0-9][a-z0-9._-]*$');

-- One row per upstream source version. `record` holds the validated source
-- record from sources/<source_id>.yaml (see pipeline/src/atlas/sources.py).
CREATE TABLE atlas.source (
  source_id atlas.slug PRIMARY KEY,
  name text NOT NULL,
  version text NOT NULL,
  record jsonb NOT NULL,
  loaded_at timestamptz NOT NULL DEFAULT now()
);

-- A published reconstruction, such as one ICE-6G_C or GLAC-1D run. Features
-- from different reconstructions are alternatives and are never mixed.
CREATE TABLE atlas.reconstruction (
  reconstruction_id atlas.slug PRIMARY KEY,
  source_id atlas.slug NOT NULL REFERENCES atlas.source,
  name text NOT NULL,
  description text NOT NULL
);

CREATE TABLE atlas.release (
  release_id text PRIMARY KEY,
  built_at timestamptz NOT NULL,
  manifest_sha256 text NOT NULL CHECK (manifest_sha256 ~ '^[0-9a-f]{64}$')
);

-- A feature's identity. Its geometry and dates live in feature_version.
CREATE TABLE atlas.feature (
  feature_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  layer atlas.layer NOT NULL,
  kind text NOT NULL CHECK (kind <> ''),
  created_at timestamptz NOT NULL DEFAULT now()
);

-- Names in any language, for search. `lang` is a BCP 47 tag.
CREATE TABLE atlas.feature_name (
  feature_id uuid NOT NULL REFERENCES atlas.feature ON DELETE CASCADE,
  lang text NOT NULL CHECK (lang <> ''),
  name text NOT NULL CHECK (name <> ''),
  PRIMARY KEY (feature_id, lang, name)
);
CREATE INDEX feature_name_trgm ON atlas.feature_name USING gin (name gin_trgm_ops);

CREATE TABLE atlas.feature_version (
  version_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  feature_id uuid NOT NULL REFERENCES atlas.feature,
  source_id atlas.slug NOT NULL REFERENCES atlas.source,
  reconstruction_id atlas.slug REFERENCES atlas.reconstruction,
  evidence_class atlas.evidence_class NOT NULL,
  method text NOT NULL CHECK (method <> ''),

  -- Valid time: the interval the feature describes, as inclusive astronomical
  -- years. valid_years mirrors it as a range for indexed overlap queries.
  chronology_status atlas.chronology_status NOT NULL,
  valid_from integer,
  valid_to integer,
  valid_years int4range GENERATED ALWAYS AS (
    -- Without the CASE, int4range(NULL, NULL) is unbounded and would match every
    -- date, and a reversed interval would raise before valid_time_ordered runs.
    CASE WHEN valid_from <= valid_to THEN int4range(valid_from, valid_to, '[]') END
  ) STORED,
  -- The date or age exactly as the source gives it.
  original_date text NOT NULL CHECK (original_date <> ''),
  original_unit text NOT NULL CHECK (original_unit <> ''),
  -- The CE year the source calls "present", when it states one.
  original_epoch integer,

  -- NULL means the source does not state a resolution.
  spatial_resolution_m double precision CHECK (spatial_resolution_m > 0),

  -- Uncertainty of the geometry or of the main value in `attributes`.
  -- Date uncertainty stays in original_date.
  uncertainty_state atlas.uncertainty_state NOT NULL,
  uncertainty_kind atlas.uncertainty_kind,
  uncertainty_value double precision,
  uncertainty_min double precision,
  uncertainty_max double precision,
  uncertainty_unit text,
  uncertainty_text text,

  geom geometry(Geometry, 4326) NOT NULL,
  -- True when import repaired the geometry with make_valid.
  geom_repaired boolean NOT NULL DEFAULT false,
  attributes jsonb NOT NULL DEFAULT '{}',

  -- Record time: when this version entered the database and when a newer
  -- version replaced it.
  recorded_at timestamptz NOT NULL DEFAULT now(),
  superseded_at timestamptz,
  supersedes uuid REFERENCES atlas.feature_version,
  first_release text REFERENCES atlas.release,

  CONSTRAINT valid_time_matches_status CHECK (
    (valid_from IS NULL) = (valid_to IS NULL)
    AND (chronology_status = 'converted') = (valid_from IS NOT NULL)
  ),
  CONSTRAINT valid_time_ordered CHECK (valid_from <= valid_to),
  CONSTRAINT evidence_matches_reconstruction CHECK (
    CASE evidence_class
      WHEN 'observation' THEN reconstruction_id IS NULL
      WHEN 'reconstruction' THEN reconstruction_id IS NOT NULL
      ELSE true
    END
  ),
  CONSTRAINT uncertainty_matches_state CHECK (
    CASE uncertainty_state
      WHEN 'quantified' THEN
        uncertainty_kind IS NOT NULL AND uncertainty_unit IS NOT NULL AND uncertainty_text IS NULL
        AND CASE
          WHEN uncertainty_kind = 'minmax' THEN
            uncertainty_value IS NULL
            AND uncertainty_min IS NOT NULL AND uncertainty_max IS NOT NULL
            AND uncertainty_min <= uncertainty_max
          ELSE
            uncertainty_value IS NOT NULL AND uncertainty_value >= 0
            AND uncertainty_min IS NULL AND uncertainty_max IS NULL
        END
      WHEN 'qualitative' THEN
        uncertainty_text IS NOT NULL
        AND num_nonnulls(uncertainty_kind, uncertainty_value, uncertainty_min,
                         uncertainty_max, uncertainty_unit) = 0
      WHEN 'unknown' THEN
        num_nonnulls(uncertainty_kind, uncertainty_value, uncertainty_min,
                     uncertainty_max, uncertainty_unit, uncertainty_text) = 0
    END
  ),
  CONSTRAINT geom_valid CHECK (ST_IsValid(geom)),
  CONSTRAINT record_time_ordered CHECK (superseded_at > recorded_at)
);

CREATE INDEX feature_version_geom ON atlas.feature_version USING gist (geom);
CREATE INDEX feature_version_valid_years ON atlas.feature_version USING gist (valid_years);
CREATE INDEX feature_version_feature ON atlas.feature_version (feature_id);

CREATE VIEW atlas.current_feature_version AS
  SELECT * FROM atlas.feature_version WHERE superseded_at IS NULL;
