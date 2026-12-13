-- Reconstructed local-only review ledger. NOT original migration 029.
-- Never consumed by upload adapters. Original numbered migrations stay untouched.
CREATE TABLE recovery_localized_candidates (
    candidate_id TEXT PRIMARY KEY,
    preview_id TEXT NOT NULL REFERENCES m25_localized_previews(preview_id),
    project_id TEXT NOT NULL REFERENCES content_projects(project_id),
    revision INTEGER NOT NULL CHECK(revision BETWEEN 1 AND 20),
    artifact_pin TEXT NOT NULL CHECK(length(artifact_pin)=64),
    record_json TEXT NOT NULL CHECK(json_valid(record_json) AND length(record_json)<=20000),
    candidate_pin TEXT NOT NULL CHECK(length(candidate_pin)=64),
    created_at TEXT NOT NULL,
    UNIQUE(preview_id,revision),
    UNIQUE(preview_id,candidate_pin)
);
CREATE INDEX recovery_localized_candidates_project ON recovery_localized_candidates(project_id,preview_id,revision);
CREATE TRIGGER recovery_localized_candidate_insert BEFORE INSERT ON recovery_localized_candidates BEGIN
    SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM m25_localized_previews WHERE preview_id=NEW.preview_id AND project_id=NEW.project_id) THEN RAISE(ABORT,'Preview project mismatch') END;
    SELECT CASE WHEN NEW.revision<>COALESCE((SELECT MAX(revision) FROM recovery_localized_candidates WHERE preview_id=NEW.preview_id),0)+1 THEN RAISE(ABORT,'Candidate revision out of order') END;
END;
CREATE TRIGGER recovery_localized_candidate_no_update BEFORE UPDATE ON recovery_localized_candidates BEGIN
    SELECT RAISE(ABORT,'Recovery candidate immutable');
END;
CREATE TRIGGER recovery_localized_candidate_no_delete BEFORE DELETE ON recovery_localized_candidates BEGIN
    SELECT RAISE(ABORT,'Recovery candidate immutable');
END;
