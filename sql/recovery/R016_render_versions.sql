-- Superseded render versions, separate from asset revision history.
CREATE TABLE recovery_render_versions (
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
 receipt_json TEXT NOT NULL CHECK(json_valid(receipt_json)),
 mp4 BLOB NOT NULL CHECK(length(mp4) BETWEEN 1 AND 67108864),
 created_at TEXT NOT NULL,
 PRIMARY KEY(project_id,receipt_sha256)
);
CREATE TRIGGER recovery_render_version_no_update BEFORE UPDATE ON recovery_render_versions BEGIN SELECT RAISE(ABORT,'Immutable render version'); END;
CREATE TRIGGER recovery_render_version_no_delete BEFORE DELETE ON recovery_render_versions BEGIN SELECT RAISE(ABORT,'Immutable render version'); END;
