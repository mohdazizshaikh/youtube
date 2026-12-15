/* R022: exact candidate review and adoption in the existing local Workbench. */
(() => {
  let generation = 0, history = null;
  const $v = id => document.getElementById(id);
  const root = () => '/api/recovery/projects/' + encodeURIComponent($v('project').value) + '/narration';
  function reset() {
    generation++; history = null;
    $v('version-candidate').replaceChildren(); $v('version-downloads').replaceChildren();
    $v('version-listen').checked = false; $v('version-adopt').disabled = true;
    $v('version-result').textContent = '';
  }
  function link(parent, url, label, name) {
    const a = document.createElement('a'); a.href = url; a.textContent = label; a.download = name;
    parent.append(a, document.createElement('br'));
  }
  function selectionChanged() {
    $v('version-listen').checked = false;
    $v('version-adopt').disabled = !history || !$v('version-candidate').value;
  }
  async function load() {
    reset(); const ticket = generation, path = root();
    const data = await api(path + '/correction-history');
    if (ticket !== generation || path !== root()) return;
    history = data;
    for (const item of data.candidates) {
      const pin = encodeURIComponent(item.candidate_sha256);
      link($v('version-downloads'), path + '/correction-candidates/' + pin, 'Candidate ' + item.candidate_sha256 + ' (ZIP)', 'narration-correction.zip');
      if (item.source_receipt_sha256 !== data.active_receipt_sha256) continue;
      const option = document.createElement('option'); option.value = item.candidate_sha256;
      option.textContent = item.candidate_sha256 + ' — ' + item.created_at;
      $v('version-candidate').append(option);
    }
    for (const item of data.versions) for (const asset of ['narration.wav', 'captions.srt']) {
      link($v('version-downloads'), path + '/versions/' + encodeURIComponent(item.receipt_sha256) + '/' + asset, 'Historical ' + item.receipt_sha256 + ' ' + asset, asset);
    }
    selectionChanged();
  }
  function ownerFields() {
    const fields = {reviewer: $v('reviewer').value, note: $v('review-note').value, owner_confirmed: $v('confirm-owner').checked, voice_rights_confirmed: $v('voice-rights').checked};
    $v('confirm-owner').checked = false; $v('voice-rights').checked = false;
    return fields;
  }
  $v('project').addEventListener('change', reset);
  $v('version-candidate').addEventListener('change', selectionChanged);
  $v('version-load').onclick = () => run($v('version-load'), load);
  $v('version-stage').onclick = () => run($v('version-stage'), async () => {
    if (!narration?.receipt_sha256 || $v('correction-scene').value === '') throw Error('Inspect saved narration and select a scene');
    const path = root(), base = narration.receipt_sha256, ticket = generation;
    const body = {expected_snapshot_sha256: base, scene_index: Number($v('correction-scene').value), corrected_spoken_text: $v('correction-text').value, ...ownerFields()};
    const result = await api(path + '/correction-stage', body);
    if (ticket !== generation || path !== root()) return;
    await load();
    if (path === root() && history?.active_receipt_sha256 === base) {
      $v('version-candidate').value = result.candidate_sha256; selectionChanged();
    }
  });
  $v('version-adopt').onclick = () => run($v('version-adopt'), async () => {
    const pin = $v('version-candidate').value;
    if (!history?.active_receipt_sha256 || !history.candidates.some(x => x.candidate_sha256 === pin && x.source_receipt_sha256 === history.active_receipt_sha256)) throw Error('Load and select a current correction candidate');
    if (!$v('version-listen').checked) throw Error('Listen to the exact selected candidate first');
    const path = root(), ticket = generation;
    const body = {expected_snapshot_sha256: history.active_receipt_sha256, candidate_sha256: pin, listening_confirmed: true, captions_confirmed: true, ...ownerFields()};
    $v('version-listen').checked = false;
    const result = await api(path + '/correction-adopt', body);
    if (ticket !== generation || path !== root()) return;
    // Existing handlers clear stale narration, visual, job and pipeline views.
    $v('project').dispatchEvent(new Event('change'));
    await load();
    if (path === root()) $v('version-result').textContent = JSON.stringify(result, null, 2) + '\nReload narration and review/reassign visuals before rendering.';
  });
  reset();
})();
