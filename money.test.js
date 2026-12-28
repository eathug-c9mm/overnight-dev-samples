'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');

const modPath = process.env.MONEY_MODULE || '../src/money.js';
const { parseAmount, roundMoney, allocate } = require(path.resolve(__dirname, modPath));

test('parseAmount handles currency symbols and thousands separators', () => {
  assert.equal(parseAmount('$1,234.50'), 1234.5);
  assert.equal(parseAmount(' 12.30 '), 12.3);
});

test('parseAmount handles accounting negatives', () => {
  assert.equal(parseAmount('($12.30)'), -12.3);
});

test('parseAmount rejects junk', () => {
  assert.ok(Number.isNaN(parseAmount('abc')));
  assert.ok(Number.isNaN(parseAmount('')));
});

test('roundMoney rounds half cents up (1.005 -> 1.01)', () => {
  assert.equal(roundMoney(1.005), 1.01);
});

test('roundMoney handles binary float traps (2.675 -> 2.68)', () => {
  assert.equal(roundMoney(2.675), 2.68);
});

test('allocate never loses cents', () => {
  assert.deepEqual(allocate(100, [1, 1, 1]), [34, 33, 33]);
  assert.deepEqual(allocate(5, [1, 1]), [3, 2]);
  assert.equal(allocate(101, [2, 3, 5]).reduce((a, b) => a + b, 0), 101);
});
