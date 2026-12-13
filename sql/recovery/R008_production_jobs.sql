-- Separate staged production queue; no original numbered migration is replaced.
CREATE TABLE recovery_production_jobs (
 job_id TEXT PRIMARY KEY,
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 kind TEXT NOT NULL CHECK(kind IN ('NARRATION','RENDER')),
 command_json TEXT NOT NULL CHECK(json_valid(command_json)),
 command_sha256 TEXT NOT NULL CHECK(length(command_sha256)=64),
 status TEXT NOT NULL CHECK(status IN ('QUEUED','RUNNING','SUCCEEDED','FAILED','CANCELLED','INTERRUPTED')),
 attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
 result_sha256 TEXT,
 error TEXT,
 created_at TEXT NOT NULL,
 updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX recovery_production_active ON recovery_production_jobs(project_id,kind) WHERE status IN ('QUEUED','RUNNING');
CREATE TABLE recovery_production_events (
 event_id INTEGER PRIMARY KEY,
 job_id TEXT NOT NULL REFERENCES recovery_production_jobs(job_id),
 status TEXT NOT NULL,
 detail TEXT NOT NULL,
 created_at TEXT NOT NULL
);
CREATE TRIGGER recovery_production_event_update BEFORE UPDATE ON recovery_production_events BEGIN SELECT RAISE(ABORT,'immutable job event'); END;
CREATE TRIGGER recovery_production_event_delete BEFORE DELETE ON recovery_production_events BEGIN SELECT RAISE(ABORT,'immutable job event'); END;
