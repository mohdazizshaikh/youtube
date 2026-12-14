-- Staged-only revision history: preserve superseded inputs and output bytes.
CREATE TABLE recovery_visual_revisions (
 revision_id TEXT PRIMARY KEY,
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 scene_id TEXT NOT NULL REFERENCES scenes(scene_id),
 record_json TEXT NOT NULL CHECK(json_valid(record_json)),
 record_sha256 TEXT NOT NULL CHECK(length(record_sha256)=64),
 prior_asset BLOB NOT NULL CHECK(length(prior_asset) BETWEEN 1 AND 2097152),
 prior_mp4 BLOB CHECK(prior_mp4 IS NULL OR length(prior_mp4) BETWEEN 1 AND 67108864)
);
CREATE INDEX recovery_revision_project ON recovery_visual_revisions(project_id);
CREATE TRIGGER recovery_revision_no_update BEFORE UPDATE ON recovery_visual_revisions BEGIN SELECT RAISE(ABORT,'Immutable revision'); END;
CREATE TRIGGER recovery_revision_no_delete BEFORE DELETE ON recovery_visual_revisions BEGIN SELECT RAISE(ABORT,'Immutable revision'); END;
