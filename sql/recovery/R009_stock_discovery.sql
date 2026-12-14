-- Staged-only discovery receipts; owner-supplied provider results, no external calls.
CREATE TABLE recovery_stock_discoveries (
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 scene_id TEXT NOT NULL REFERENCES scenes(scene_id),
 discovery_id TEXT PRIMARY KEY,
 record_json TEXT NOT NULL CHECK(json_valid(record_json)),
 record_sha256 TEXT NOT NULL CHECK(length(record_sha256)=64)
);
CREATE INDEX recovery_stock_project ON recovery_stock_discoveries(project_id);
CREATE TRIGGER recovery_stock_no_update BEFORE UPDATE ON recovery_stock_discoveries BEGIN SELECT RAISE(ABORT,'Immutable discovery'); END;
CREATE TRIGGER recovery_stock_no_delete BEFORE DELETE ON recovery_stock_discoveries BEGIN SELECT RAISE(ABORT,'Immutable discovery'); END;
