'use strict';

/** Parse a human money string: "$1,234.50", "($12.30)", " 12.30 ", "12,30 EUR"? -> number | NaN */
function parseAmount(input) {
  if (typeof input === 'number') return Number.isFinite(input) ? input : NaN;
  if (typeof input !== 'string') return NaN;
  let s = input.trim();
  if (!s) return NaN;
  let negative = false;
  if (/^\(.*\)$/.test(s)) { negative = true; s = s.slice(1, -1); }
  s = s.replace(/[$\s]/g, '').replace(/,/g, '');
  if (s.startsWith('+')) s = s.slice(1);
  if (!/^-?\d+(\.\d+)?$/.test(s)) return NaN;
  const n = Number(s);
  return negative ? -Math.abs(n) : n;
}

/** Round to 2 decimals using decimal-string scaling to avoid 1.005 -> 1.00 style errors. */
function roundMoney(value) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return NaN;
  const sign = value < 0 ? -1 : 1;
  const rounded = Math.round(Number(`${Math.abs(value)}e2`));
  return sign * Number(`${rounded}e-2`);
}

/** Split total cents across weights (largest remainder) so the parts always sum to total. */
function allocate(totalCents, weights) {
  const total = Math.round(totalCents);
  const sumW = weights.reduce((a, b) => a + b, 0);
  if (!Number.isFinite(total) || sumW <= 0) {
    throw new Error('total must be finite and weights must sum to > 0');
  }
  const exact = weights.map((w) => (total * w) / sumW);
  const base = exact.map((x) => Math.floor(x));
  let remainder = total - base.reduce((a, b) => a + b, 0);
  const order = exact
    .map((x, i) => ({ i, frac: x - Math.floor(x) }))
    .sort((a, b) => b.frac - a.frac || a.i - b.i);
  for (let k = 0; remainder > 0; k += 1, remainder -= 1) {
    base[order[k % order.length].i] += 1;
  }
  return base;
}

module.exports = { parseAmount, roundMoney, allocate };
