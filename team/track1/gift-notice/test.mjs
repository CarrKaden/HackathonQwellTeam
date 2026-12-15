import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
const L = createRequire(import.meta.url)('./logic.js');

// 1. Example extracts the 5 fields
const r = L.extractGift(L.EXAMPLE);
assert.deepEqual(r.values, {
  date: '2026-12-10', donor: 'Juniper Circle', amount: 250,
  purpose: 'volunteer training', reference: 'DEMO-017'
});
assert.deepEqual(r.missing, []);
assert.equal(L.EXAMPLE.slice(...r.spans.reference), 'DEMO-017');
console.log('ok 1: example notice extracts date, donor, amount, purpose, reference');

// missing fields are left empty, not guessed
const m = L.extractGift('Someone gave money last week.');
assert.equal(m.values.amount, '');
assert.ok(m.missing.includes('amount') && m.missing.includes('reference') && m.missing.includes('date'));
console.log('ok 2: missing fields stay empty and are flagged');

// 2. Approve once, then duplicate detected (case/whitespace normalized)
const state = L.createState();
assert.equal(L.approveRow(state, r.values).ok, true);
const again = L.extractGift('  dec 10, 2026. Juniper Circle gave $250 for volunteer training. gift reference  demo-017 ');
const dup = L.approveRow(state, again.values);
assert.equal(dup.duplicate, true);
assert.equal(dup.ok, false);
console.log('ok 3: duplicate detected');

// 3. Total stays 250, one draft
assert.equal(L.total(state), 250);
assert.equal(state.rows.length, 1);
assert.equal(L.toCSV(state).trim().split('\r\n').length, 2);
assert.match(state.rows[0].thankYou, /Reply STOP to opt out/);
assert.match(state.rows[0].thankYou, /volunteer training/);
console.log('ok 4: total stays 250, one row, one thank-you draft');


// ---- Queue flow: paste -> needs a check -> approve, duplicate check at both ends ----
{
  const st = L.createState();
  const c1 = L.submitNotice(st, L.EXAMPLE);
  assert.equal(c1.stage, 'needs_check');
  assert.equal(L.total(st), 0);                       // nothing counts until a person approves
  // the same notice pasted again, before the first is approved: held as a duplicate
  const c2 = L.submitNotice(st, '  dec 10, 2026. Juniper Circle gave $250 for volunteer training. gift reference  demo-017 ');
  assert.equal(c2.stage, 'possible_duplicate');
  assert.equal(c2.dup.level, 'exact');
  console.log('ok 5: same notice pasted twice is held as a duplicate while the first waits for a check');

  const a1 = L.approveCard(st, c1.id, c1.values);
  assert.equal(a1.ok, true);
  assert.equal(L.total(st), 250);
  // the held duplicate cannot be approved, and an exact match cannot be overridden
  const a2 = L.approveCard(st, c2.id, c2.values, '', { notDuplicate: true });
  assert.equal(a2.ok, false); assert.equal(a2.duplicate, true);
  assert.equal(L.total(st), 250); assert.equal(st.rows.length, 1);
  console.log('ok 6: approved once, duplicate cannot be approved even with override; total stays 250');

  // no reference, same donor/amount/date: only a possible duplicate, a person decides
  const c3 = L.submitNotice(st, 'Dec 11, 2026. Juniper Circle gave $250 for volunteer training.');
  assert.equal(c3.stage, 'possible_duplicate');
  assert.equal(c3.dup.level, 'possible');
  const noRef = Object.assign({}, c3.values, { reference: 'MANUAL-1' });
  const a3 = L.approveCard(st, c3.id, noRef);
  assert.equal(a3.duplicate, true);                   // still held without the person's decision
  assert.equal(L.total(st), 250);
  const a4 = L.approveCard(st, c3.id, noRef, '', { notDuplicate: true });
  assert.equal(a4.ok, true); assert.equal(L.total(st), 500);
  console.log('ok 7: a possible (not exact) duplicate needs a person to say it is a different gift');

  // a different donor is not flagged; editing a value re-runs the check at approval
  const c4 = L.submitNotice(st, 'Dec 12, 2026. Pecan Street Fund gave $100 for youth events. Gift reference DEMO-018.');
  assert.equal(c4.stage, 'needs_check');
  const edited = Object.assign({}, c4.values, { reference: 'DEMO-017' });
  assert.equal(L.approveCard(st, c4.id, edited).duplicate, true);
  assert.equal(L.rejectCard(st, c2.id, 'duplicate of DEMO-017'), true);
  assert.equal(L.getCard(st, c2.id).stage, 'rejected');
  assert.equal(L.toCSV(st).trim().split('\r\n').length, 3);   // header + 2 approved
  console.log('ok 8: a different gift passes; an edit that creates a duplicate is caught at approval; reject works');
}
console.log('ALL TESTS PASSED');
