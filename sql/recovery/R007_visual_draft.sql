-- Staged-only owner-supplied visual draft storage, not original numbered history.
CREATE TABLE recovery_visual_assets (
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 scene_id TEXT NOT NULL REFERENCES scenes(scene_id),
 receipt_json TEXT NOT NULL CHECK(json_valid(receipt_json)),
 receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
 media BLOB NOT NULL CHECK(length(media) BETWEEN 1 AND 2097152),
 PRIMARY KEY(project_id,scene_id)
);
CREATE TABLE recovery_visual_drafts (
 project_id TEXT PRIMARY KEY REFERENCES content_projects(project_id),
 receipt_json TEXT NOT NULL CHECK(json_valid(receipt_json)),
 receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
 mp4 BLOB NOT NULL CHECK(length(mp4) BETWEEN 1 AND 67108864),
 created_at TEXT NOT NULL
);
