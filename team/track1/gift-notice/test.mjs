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
console.log('ALL TESTS PASSED');
