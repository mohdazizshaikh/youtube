-- New staged-only storage, not a recovered numbered migration.
CREATE TABLE recovery_fresh_narration (
 project_id TEXT PRIMARY KEY REFERENCES content_projects(project_id),
 receipt_json TEXT NOT NULL CHECK(json_valid(receipt_json)),
 receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
 wav BLOB NOT NULL CHECK(length(wav) BETWEEN 44 AND 33554432),
 captions BLOB NOT NULL CHECK(length(captions) BETWEEN 1 AND 100000),
 created_at TEXT NOT NULL
);
