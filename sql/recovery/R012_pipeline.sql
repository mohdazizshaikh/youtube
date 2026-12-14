-- Owner-approved exact commands may be scheduled later by the local worker.
CREATE TABLE recovery_pipeline_steps (
 step_id TEXT PRIMARY KEY,
 project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 kind TEXT NOT NULL CHECK(kind IN ('NARRATION','RENDER')),
 command_json TEXT NOT NULL CHECK(json_valid(command_json)),
 command_sha256 TEXT NOT NULL CHECK(length(command_sha256)=64),
 created_at TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','LINKED','CANCELLED')),
 job_id TEXT UNIQUE REFERENCES recovery_production_jobs(job_id),
 CHECK((status='LINKED' AND job_id IS NOT NULL) OR (status!='LINKED' AND job_id IS NULL))
);
CREATE UNIQUE INDEX recovery_pipeline_pending ON recovery_pipeline_steps(project_id,kind) WHERE status='PENDING';
CREATE TRIGGER recovery_pipeline_update BEFORE UPDATE ON recovery_pipeline_steps
WHEN OLD.status!='PENDING' OR NEW.status NOT IN ('LINKED','CANCELLED') OR NEW.step_id!=OLD.step_id OR NEW.project_id!=OLD.project_id OR NEW.kind!=OLD.kind OR NEW.command_json!=OLD.command_json OR NEW.command_sha256!=OLD.command_sha256 OR NEW.created_at!=OLD.created_at
BEGIN SELECT RAISE(ABORT,'immutable pipeline checkpoint'); END;
CREATE TRIGGER recovery_pipeline_delete BEFORE DELETE ON recovery_pipeline_steps BEGIN SELECT RAISE(ABORT,'immutable pipeline checkpoint'); END;
