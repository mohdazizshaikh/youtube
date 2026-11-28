-- Source-bound sport calculations and append-only owner hardware quote records.
CREATE TABLE IF NOT EXISTS launch_sport_calculations (
 calculation_id TEXT PRIMARY KEY,
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 source_version_id TEXT NOT NULL REFERENCES source_versions(source_version_id),
 source_sha256 TEXT NOT NULL CHECK(length(source_sha256)=64),
 claim_id TEXT NOT NULL UNIQUE REFERENCES claims(claim_id),
 calculation_json TEXT NOT NULL CHECK(json_valid(calculation_json)),
 created_at TEXT NOT NULL,
 UNIQUE(project_id,source_version_id)
);
CREATE TABLE IF NOT EXISTS launch_hardware_quotes (
 quote_id TEXT PRIMARY KEY,
 channel_id TEXT NOT NULL REFERENCES channels(channel_id),
 currency TEXT NOT NULL CHECK(length(currency)=3),
 amount_minor_units INTEGER NOT NULL CHECK(amount_minor_units>0),
 quote_date TEXT NOT NULL,
 source_reference TEXT NOT NULL,
 note TEXT NOT NULL,
 created_at TEXT NOT NULL,
 UNIQUE(channel_id,currency,source_reference)
);
