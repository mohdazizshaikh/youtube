"""R005: fresh-project scene assembly from the exact R004 reviewed script."""
import json
from fastapi import Response
from . import db, local_jobs, recovery_research as research


def inspect(c, pid):
    from .localized_scene_execution import segment
    from .production_narrative import build
    v = research.state(c, pid)
    p = v['project']
    if p['status'] not in ('SCRIPTING', 'PRODUCING') or p['channel_status'] == 'PAUSED' or v['plan']['status'] != 'SUFFICIENT_FOR_DRAFT':
        research.fail('Project must have current reviewed research and script')
    if set(v['draft_blockers']) - {'PROJECT_NOT_EDITABLE'} or len(v['scripts']) != 1:
        research.fail('Exactly one supported reviewed first script required')
    script = db.one(c, 'SELECT * FROM scripts WHERE project_id=?', (pid,))
    text = script['script_text']; sid = script['script_version_id']
    try:
        meta = json.loads(script['narrative_plan_json'])
        if (meta['origin'] != 'R004_FRESH_PROJECT_OWNER_REVIEWED_DRAFT' or not meta['reviewer'].strip() or not meta['note'].strip() or meta['publication_authorized'] is not False or meta['human_review_required'] is not True or script['revision'] != 1 or script['original_language'] != p['locale'] or research.sha(text) != script['content_sha256']):
            raise ValueError('script identity')
        plan = build({'first_script_blockers': [], 'title': p['editorial_angle'], 'source_script_locale': p['locale'], 'snapshot_sha256': meta['evidence_snapshot_sha256']}, {'claims': v['claims'], 'edges': v['edges'], 'plan_sha256': research.sha(v['plan']['plan_json'])}, p['format'], 'RESEARCH_ORDER')
        if meta['editorial_sequence'] != plan or plan['text'] != text:
            raise ValueError('evidence or plan changed')
        expected = [{k: beat[k] for k in ('claim_id', 'span_start', 'span_end')} for beat in plan['beats']]
        links = db.many(c, 'SELECT claim_id,span_start,span_end FROM script_claim_links WHERE script_version_id=? ORDER BY span_start,claim_id', (sid,))
        if links != expected:
            raise ValueError('claim spans changed')
        parts = segment(text, links)
    except (ValueError, KeyError, TypeError, AttributeError):
        research.fail('Script, reviewed evidence or claim spans changed')
    # Bind the actual evidence and script, not mutable project status/revision.
    pin = research.sha(research.canon({'script': script, 'plan': v['plan'], 'claims': v['claims'], 'edges': v['edges'], 'sources': v['sources']}))
    roles = {beat['claim_id']: beat['role'] for beat in plan['beats']}
    proposed = [{**part, 'narrative_role': roles[part['claim_ids'][0]], 'prototype_type': 'MANUAL_ORIGINAL_TEXT_SCENE', 'visual_type': 'TEXT_MOTION', 'rights': 'ORIGINAL_ONLY', 'not_a_complete_v3_ShotPlan': True, 'duration_provenance': 'ESTIMATED_120_WHITESPACE_WORDS_PER_MINUTE', 'human_review_required': True, 'publication_authorized': False, 'recovery_input_sha256': pin} for part in parts]
    scenes = db.many(c, 'SELECT * FROM scenes WHERE project_id=? OR script_version_id=? ORDER BY order_index LIMIT 21', (pid, sid))
    if scenes:
        if len(scenes) != len(proposed) or p['status'] != 'PRODUCING':
            research.fail('Existing or incomplete scenes will not be overwritten')
        for order, (row, part) in enumerate(zip(scenes, proposed)):
            try:
                spec = json.loads(row['spec_json'])
                review = spec.pop('assembly_review')
                if (not review['reviewer'].strip() or len(review['note'].strip()) < 5 or review['owner_confirmed'] is not True or spec != part or row['project_id'] != pid or row['script_version_id'] != sid or row['order_index'] != order or row['status'] != 'DRAFT' or research.sha(row['spec_json']) != row['spec_sha256']):
                    raise ValueError('scene mismatch')
                if db.one(c, 'SELECT asset_id FROM scene_assets WHERE scene_id=? LIMIT 1', (row['scene_id'],)):
                    raise ValueError('unexpected scene assets')
            except (ValueError, KeyError, TypeError, AttributeError):
                research.fail('Existing scene integrity or source binding changed')
    elif p['status'] != 'SCRIPTING':
        research.fail('Project is not awaiting scene assembly')
    return {'project_id': pid, 'script_version_id': sid, 'locale': p['locale'], 'snapshot_sha256': research.sha(research.canon({'research': v['snapshot_sha256'], 'input': pin, 'scenes': scenes})), 'proposed_scenes': proposed if not scenes else [], 'scenes': scenes, 'estimated_duration_seconds': sum(x['duration_seconds'] for x in proposed), 'timing': 'ESTIMATED_NOT_ALIGNED', 'publication_authorized': False, 'human_review_required': True}, p


def assemble(pid, body):
    if not body.owner_confirmed or not body.reviewer.strip() or len(body.note.strip()) < 5:
        research.fail('Explicit owner confirmation, reviewer and note required')
    with db.transaction() as c:
        v, p = inspect(c, pid)
        if v['snapshot_sha256'] != body.expected_snapshot_sha256 or not v['proposed_scenes']:
            research.fail('Scene inputs changed or already assembled')
        for order, part in enumerate(v['proposed_scenes']):
            spec = research.canon({**part, 'assembly_review': {'reviewer': body.reviewer, 'note': body.note, 'owner_confirmed': True}})
            c.execute('INSERT INTO scenes(scene_id,project_id,script_version_id,order_index,spec_json,spec_sha256,status) VALUES(?,?,?,?,?,?,?)', (research.uid(), pid, v['script_version_id'], order, spec, research.sha(spec), 'DRAFT'))
        if c.execute("UPDATE content_projects SET status='PRODUCING',revision=revision+1,updated_at=? WHERE project_id=? AND revision=? AND status='SCRIPTING'", (local_jobs.now(), pid, p['revision'])).rowcount != 1:
            research.fail('Project changed')
        return inspect(c, pid)[0]


def register(app):
    root = '/api/recovery/projects/{project_id}/scenes'
    @app.get(root)
    def get(project_id: str, response: Response):
        response.headers['Cache-Control'] = 'no-store'
        with db.read() as c:
            c.execute('BEGIN'); return inspect(c, project_id)[0]
    @app.post(root)
    def post(project_id: str, body: research.Command, response: Response):
        response.headers['Cache-Control'] = 'no-store'
        return assemble(project_id, body)
