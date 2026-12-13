CREATE TABLE production_stock_video_discoveries (
 search_id TEXT PRIMARY KEY,
 source_project_id TEXT NOT NULL REFERENCES content_projects(project_id),
 target_project_id TEXT NOT NULL REFERENCES canonical_production_lineage(target_project_id),
 source_sha256 TEXT NOT NULL CHECK(length(source_sha256)=64),
 created_at TEXT NOT NULL,
 record_json TEXT NOT NULL CHECK(json_valid(record_json) AND length(record_json)<=131072),
 record_sha256 TEXT NOT NULL CHECK(length(record_sha256)=64)
);
CREATE INDEX idx_stock_video_discoveries_project ON production_stock_video_discoveries(source_project_id,target_project_id);
CREATE TRIGGER stock_video_discovery_no_update BEFORE UPDATE ON production_stock_video_discoveries BEGIN SELECT RAISE(ABORT,'Immutable stock video discovery'); END;
CREATE TRIGGER stock_video_discovery_no_delete BEFORE DELETE ON production_stock_video_discoveries BEGIN SELECT RAISE(ABORT,'Immutable stock video discovery'); END;
