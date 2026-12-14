-- Copy all rows exactly; expand only bounded visual BLOB storage.
BEGIN IMMEDIATE;
ALTER TABLE recovery_visual_assets RENAME TO r013_old_assets;
CREATE TABLE recovery_visual_assets (
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 scene_id TEXT NOT NULL REFERENCES scenes(scene_id),
 receipt_json TEXT NOT NULL CHECK(json_valid(receipt_json)),
 receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
 media BLOB NOT NULL CHECK(length(media) BETWEEN 1 AND 8388608),
 PRIMARY KEY(project_id,scene_id)
);
INSERT INTO recovery_visual_assets(rowid,project_id,scene_id,receipt_json,receipt_sha256,media) SELECT rowid,* FROM r013_old_assets;
DROP TABLE r013_old_assets;
DROP TRIGGER recovery_revision_no_update;
DROP TRIGGER recovery_revision_no_delete;
DROP INDEX recovery_revision_project;
ALTER TABLE recovery_visual_revisions RENAME TO r013_old_revisions;
CREATE TABLE recovery_visual_revisions (
 revision_id TEXT PRIMARY KEY,
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 scene_id TEXT NOT NULL REFERENCES scenes(scene_id),
 record_json TEXT NOT NULL CHECK(json_valid(record_json)),
 record_sha256 TEXT NOT NULL CHECK(length(record_sha256)=64),
 prior_asset BLOB NOT NULL CHECK(length(prior_asset) BETWEEN 1 AND 8388608),
 prior_mp4 BLOB CHECK(prior_mp4 IS NULL OR length(prior_mp4) BETWEEN 1 AND 67108864)
);
CREATE INDEX recovery_revision_project ON recovery_visual_revisions(project_id);
CREATE TRIGGER recovery_revision_no_update BEFORE UPDATE ON recovery_visual_revisions BEGIN SELECT RAISE(ABORT,'Immutable revision'); END;
CREATE TRIGGER recovery_revision_no_delete BEFORE DELETE ON recovery_visual_revisions BEGIN SELECT RAISE(ABORT,'Immutable revision'); END;
INSERT INTO recovery_visual_revisions(rowid,revision_id,project_id,scene_id,record_json,record_sha256,prior_asset,prior_mp4) SELECT rowid,* FROM r013_old_revisions;
DROP TABLE r013_old_revisions;
COMMIT;
