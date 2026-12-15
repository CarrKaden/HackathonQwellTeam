/* Pure functions for the gift-notice demo. No AI, no network. */
(function (root) {
  var MONTHS = { jan:1, feb:2, mar:3, apr:4, may:5, jun:6, jul:7, aug:8, sep:9, oct:10, nov:11, dec:12 };
  var FIELDS = ['date', 'donor', 'amount', 'purpose', 'reference'];
  var EXAMPLE = 'Dec 10, 2026. Juniper Circle gave $250 for volunteer training. Gift reference DEMO-017.';

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function validDate(y, m, d) {
    var dt = new Date(Date.UTC(y, m - 1, d));
    return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d;
  }
  function iso(y, m, d) { return validDate(y, m, d) ? y + '-' + pad(m) + '-' + pad(d) : null; }

  function normalizeRef(ref) {
    return String(ref || '').replace(/\s+/g, ' ').trim().toUpperCase();
  }

  // Returns { values: {date,donor,amount,purpose,reference}, spans: {field:[start,end]}, missing: [field] }
  function extractGift(text) {
    text = String(text || '');
    var values = { date: '', donor: '', amount: '', purpose: '', reference: '' };
    var spans = {};
    var m, v;

    // Date
    if ((m = /\b(\d{4})-(\d{2})-(\d{2})\b/.exec(text)) && (v = iso(+m[1], +m[2], +m[3]))) {
      values.date = v; spans.date = [m.index, m.index + m[0].length];
    } else if ((m = /\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b/i.exec(text)) &&
               (v = iso(+m[3], MONTHS[m[1].toLowerCase()], +m[2]))) {
      values.date = v; spans.date = [m.index, m.index + m[0].length];
    } else if ((m = /\b(\d{1,2})\/(\d{1,2})\/(\d{4})\b/.exec(text)) && (v = iso(+m[3], +m[1], +m[2]))) {
      values.date = v; spans.date = [m.index, m.index + m[0].length];
    }

    // Amount
    var amtEnd = -1;
    m = /\$\s?(\d[\d,]*(?:\.\d{1,2})?)/.exec(text);
    if (m) {
      var n = parseFloat(m[1].replace(/,/g, ''));
      if (isFinite(n) && n > 0) {
        values.amount = n; spans.amount = [m.index, m.index + m[0].length]; amtEnd = m.index + m[0].length;
      }
    }

    // Donor: capitalized words before "gave/donated/contributed"
    m = /([A-Z][^.$\n]*?)\s+(?:gave|donated|contributed)\b/.exec(text);
    if (m) {
      var donor = m[1].trim();
      var start = m.index + m[0].indexOf(m[1]);
      if (donor) { values.donor = donor; spans.donor = [start, start + m[1].length]; }
    }

    // Purpose: "for ..." right after the amount, up to a sentence end
    if (amtEnd >= 0) {
      var rest = text.slice(amtEnd);
      m = /^\s+for\s+(.+?)\s*(?:\.(?=\s|$)|$)/i.exec(rest);
      if (m && m[1]) {
        var ps = amtEnd + rest.indexOf(m[1]);
        values.purpose = m[1].trim(); spans.purpose = [ps, ps + m[1].length];
      }
    }

    // Source reference: needs at least one digit
    m = /\b(?:gift\s+)?(?:reference|ref)\b\.?\s*(?:#|:|no\.?|number)?\s*((?=[A-Za-z0-9-]*\d)[A-Za-z0-9][A-Za-z0-9-]*)/i.exec(text);
    if (m) {
      var rs = m.index + m[0].lastIndexOf(m[1]);
      values.reference = m[1]; spans.reference = [rs, rs + m[1].length];
    }

    var missing = FIELDS.filter(function (f) { return values[f] === '' || values[f] === null; });
    return { values: values, spans: spans, missing: missing };
  }

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  // Returns HTML with <mark data-field="..."> around extracted pieces.
  function highlight(text, spans) {
    text = String(text || '');
    var list = Object.keys(spans).map(function (f) { return { f: f, s: spans[f][0], e: spans[f][1] }; })
      .sort(function (a, b) { return a.s - b.s; });
    var out = '', pos = 0;
    list.forEach(function (x) {
      if (x.s < pos) return; // skip overlaps
      out += esc(text.slice(pos, x.s)) + '<mark data-field="' + x.f + '">' + esc(text.slice(x.s, x.e)) + '</mark>';
      pos = x.e;
    });
    return out + esc(text.slice(pos));
  }

  function money(n) {
    var x = Number(n);
    return '$' + (x % 1 === 0 ? x.toLocaleString('en-US') : x.toFixed(2));
  }

  function draftThankYou(row) {
    return 'Hello ' + row.donor + ',\n\n' +
      'Thank you for your ' + money(row.amount) + ' gift for ' + row.purpose + '. ' +
      'We will use it for ' + row.purpose + ', just as you asked.\n\n' +
      'This note is from QWELL Community Foundation. ' +
      'Reply STOP to opt out of thank-you notes.';
  }

  function createState() { return { rows: [], duplicatesFlagged: 0 }; }

  function findDuplicate(state, reference) {
    var key = normalizeRef(reference);
    if (!key) return null;
    for (var i = 0; i < state.rows.length; i++) {
      if (normalizeRef(state.rows[i].reference) === key) return state.rows[i];
    }
    return null;
  }

  // Approve a row. Duplicates (same normalized reference) are never added.
  function approveRow(state, values, draft) {
    var dup = findDuplicate(state, values.reference);
    if (dup) { state.duplicatesFlagged++; return { ok: false, duplicate: true, original: dup }; }
    var missing = FIELDS.filter(function (f) { return values[f] === '' || values[f] === null || values[f] === undefined; });
    if (missing.length) return { ok: false, duplicate: false, missing: missing };
    var amount = Number(values.amount);
    if (!isFinite(amount) || amount <= 0) return { ok: false, duplicate: false, missing: ['amount'] };
    var row = {
      date: values.date, donor: values.donor, amount: amount, purpose: values.purpose,
      reference: values.reference, thankYou: draft || draftThankYou(values), status: 'approved'
    };
    state.rows.push(row);
    return { ok: true, duplicate: false, row: row };
  }

  function total(state) {
    var cents = state.rows.reduce(function (s, r) { return s + Math.round(r.amount * 100); }, 0);
    return cents / 100;
  }

  function csvCell(v) {
    var s = String(v === null || v === undefined ? '' : v);
    if (/^[=+\-@\t\r]/.test(s) && typeof v !== 'number') s = "'" + s; // spreadsheet formula guard
    return '"' + s.replace(/"/g, '""') + '"';
  }

  function toCSV(state) {
    var head = ['date', 'donor', 'amount', 'purpose', 'source_reference', 'thank_you_draft', 'status'];
    var lines = [head.join(',')];
    state.rows.forEach(function (r) {
      lines.push([r.date, r.donor, r.amount, r.purpose, r.reference, r.thankYou, r.status].map(csvCell).join(','));
    });
    return lines.join('\r\n') + '\r\n';
  }

  /* ---------- Queue: paste -> needs a check -> approve, with a duplicate check at both ends ---------- */

  function normName(s) { return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim(); }
  function dayNum(iso) { return iso ? Math.round(Date.parse(iso + 'T00:00:00Z') / 86400000) : NaN; }

  // Compare a gift's values with one other gift (a card or an approved row).
  // 'exact'    = same source reference. 'possible' = same donor and amount, dates within 3 days.
  function compareGifts(a, b) {
    if (normalizeRef(a.reference) && normalizeRef(a.reference) === normalizeRef(b.reference)) {
      return { level: 'exact', why: 'Same source reference ' + normalizeRef(a.reference) + '.' };
    }
    var sameDonor = normName(a.donor) && normName(a.donor) === normName(b.donor);
    var sameAmount = Number(a.amount) > 0 && Math.round(Number(a.amount) * 100) === Math.round(Number(b.amount) * 100);
    var gap = Math.abs(dayNum(a.date) - dayNum(b.date));
    if (sameDonor && sameAmount && gap <= 3) {
      return { level: 'possible', why: 'Same donor and amount, ' + (gap === 0 ? 'same date' : gap + ' day(s) apart') + ', different or missing reference.' };
    }
    return null;
  }

  // Check values against every approved gift and every other open card. Returns the strongest match or null.
  function checkDuplicates(state, values, selfId) {
    var best = null;
    function consider(other, label, id) {
      var r = compareGifts(values, other);
      if (!r) return;
      if (!best || (r.level === 'exact' && best.level !== 'exact')) best = { level: r.level, why: r.why, against: label, matchId: id, match: other };
    }
    state.rows.forEach(function (r) { consider(r, 'an approved gift', r.cardId); });
    (state.cards || []).forEach(function (c) {
      // Only earlier notices still waiting for a check count. A held duplicate must not block its original.
      if (c.id === selfId || c.stage !== 'needs_check' || (selfId && c.id > selfId)) return;
      consider(c.values, 'another notice in the queue (#' + c.id + ')', c.id);
    });
    return best;
  }

  function ensureQueue(state) { if (!state.cards) { state.cards = []; state.nextId = 1; } }

  // A pasted notice becomes a card. A person has to check it; a suspected duplicate is held apart.
  function submitNotice(state, text) {
    ensureQueue(state);
    var ex = extractGift(text);
    var card = { id: state.nextId++, text: String(text), values: ex.values, spans: ex.spans, missing: ex.missing,
                 stage: 'needs_check', dup: null, thankYou: '', note: '' };
    card.dup = checkDuplicates(state, card.values, card.id);
    if (card.dup) { card.stage = 'possible_duplicate'; state.duplicatesFlagged = (state.duplicatesFlagged || 0) + 1; }
    state.cards.push(card);
    return card;
  }

  function getCard(state, id) {
    ensureQueue(state);
    for (var i = 0; i < state.cards.length; i++) if (state.cards[i].id === id) return state.cards[i];
    return null;
  }

  // Approve after a person's edits. The duplicate check runs again here, on the edited values.
  // opts.notDuplicate: the person says a 'possible' match is a different gift. An exact match can't be overridden.
  function approveCard(state, id, values, draft, opts) {
    opts = opts || {};
    var card = getCard(state, id);
    if (!card) return { ok: false, error: 'No such notice.' };
    if (card.stage === 'approved' || card.stage === 'rejected') return { ok: false, error: 'Already ' + card.stage + '.' };
    card.values = values;
    var dup = checkDuplicates(state, values, card.id);
    card.dup = dup;
    if (dup && (dup.level === 'exact' || !opts.notDuplicate)) {
      if (card.stage !== 'possible_duplicate') state.duplicatesFlagged = (state.duplicatesFlagged || 0) + 1;
      card.stage = 'possible_duplicate';
      return { ok: false, duplicate: true, dup: dup };
    }
    var missing = FIELDS.filter(function (f) { return values[f] === '' || values[f] === null || values[f] === undefined; });
    if (missing.length) return { ok: false, duplicate: false, missing: missing };
    var amount = Number(values.amount);
    if (!isFinite(amount) || amount <= 0) return { ok: false, duplicate: false, missing: ['amount'] };
    var row = { cardId: card.id, date: values.date, donor: values.donor, amount: amount, purpose: values.purpose,
                reference: values.reference, thankYou: draft || draftThankYou(values), status: 'approved' };
    state.rows.push(row);
    card.stage = 'approved'; card.thankYou = row.thankYou; card.dup = null;
    return { ok: true, row: row };
  }

  function rejectCard(state, id, note) {
    var card = getCard(state, id);
    if (!card || card.stage === 'approved') return false;
    card.stage = 'rejected'; card.note = note || '';
    return true;
  }

  var api = {
    EXAMPLE: EXAMPLE, FIELDS: FIELDS, normalizeRef: normalizeRef, extractGift: extractGift,
    highlight: highlight, money: money, draftThankYou: draftThankYou, createState: createState,
    findDuplicate: findDuplicate, approveRow: approveRow, total: total, toCSV: toCSV,
    compareGifts: compareGifts, checkDuplicates: checkDuplicates, submitNotice: submitNotice,
    getCard: getCard, approveCard: approveCard, rejectCard: rejectCard
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.QwellGift = api;
})(typeof window !== 'undefined' ? window : this);
