-- Staged-only correction storage. Never a recovered numbered migration.
CREATE TABLE recovery_narration_candidates (
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 candidate_sha256 TEXT NOT NULL CHECK(length(candidate_sha256)=64),
 source_receipt_sha256 TEXT NOT NULL CHECK(length(source_receipt_sha256)=64),
 archive BLOB NOT NULL CHECK(length(archive) BETWEEN 1 AND 33554432),
 created_at TEXT NOT NULL,
 PRIMARY KEY(project_id,candidate_sha256)
);
CREATE TABLE recovery_narration_versions (
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
 receipt_json TEXT NOT NULL CHECK(json_valid(receipt_json)),
 wav BLOB NOT NULL CHECK(length(wav) BETWEEN 44 AND 33554432),
 captions BLOB NOT NULL CHECK(length(captions) BETWEEN 1 AND 100000),
 created_at TEXT NOT NULL,
 PRIMARY KEY(project_id,receipt_sha256)
);
CREATE TABLE recovery_narration_invalidated_assets (
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 narration_sha256 TEXT NOT NULL CHECK(length(narration_sha256)=64),
 scene_id TEXT NOT NULL REFERENCES scenes(scene_id),
 receipt_json TEXT NOT NULL CHECK(json_valid(receipt_json)),
 receipt_sha256 TEXT NOT NULL CHECK(length(receipt_sha256)=64),
 media BLOB NOT NULL CHECK(length(media) BETWEEN 1 AND 8388608),
 PRIMARY KEY(project_id,narration_sha256,scene_id)
);
CREATE TRIGGER recovery_narration_candidate_no_update BEFORE UPDATE ON recovery_narration_candidates BEGIN SELECT RAISE(ABORT,'Immutable correction candidate'); END;
CREATE TRIGGER recovery_narration_candidate_no_delete BEFORE DELETE ON recovery_narration_candidates BEGIN SELECT RAISE(ABORT,'Immutable correction candidate'); END;
CREATE TRIGGER recovery_narration_version_no_update BEFORE UPDATE ON recovery_narration_versions BEGIN SELECT RAISE(ABORT,'Immutable narration version'); END;
CREATE TRIGGER recovery_narration_version_no_delete BEFORE DELETE ON recovery_narration_versions BEGIN SELECT RAISE(ABORT,'Immutable narration version'); END;
CREATE TRIGGER recovery_narration_asset_no_update BEFORE UPDATE ON recovery_narration_invalidated_assets BEGIN SELECT RAISE(ABORT,'Immutable invalidated asset'); END;
CREATE TRIGGER recovery_narration_asset_no_delete BEFORE DELETE ON recovery_narration_invalidated_assets BEGIN SELECT RAISE(ABORT,'Immutable invalidated asset'); END;
