'use strict';

// Original buggy version kept for the before/after demo.
function parseAmount(input) {
  const n = parseFloat(String(input).replace(/[$,]/g, ''));
  return n;
}

function roundMoney(value) {
  return Math.round(value * 100) / 100;
}

function allocate(totalCents, weights) {
  const sum = weights.reduce((a, b) => a + b, 0);
  return weights.map((w) => Math.floor((totalCents * w) / sum));
}

module.exports = { parseAmount, roundMoney, allocate };
