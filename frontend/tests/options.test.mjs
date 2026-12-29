import test from 'node:test'
import assert from 'node:assert/strict'
import { EMPTY_FILTERS, TICKERS, TABLE_HEADERS, validateFilters, buildRequest, quotesToCsv } from '../src/options.ts'

// Unit tests for the pure functions in options.ts (validation logic, CSV generation). Uses Node's test runner.

test('coverage has the 20 supported tickers alphabetically', () => {
    assert.equal(TICKERS.length, 20)
    assert.equal(new Set(TICKERS).size, 20)
    assert.deepEqual([...TICKERS].sort(), [...TICKERS])
})
test('empty filters and zero strike are preserved correctly', () => {
    assert.deepEqual(validateFilters(EMPTY_FILTERS), {})
    assert.deepEqual(buildRequest(EMPTY_FILTERS), {})
    assert.deepEqual(buildRequest({ ...EMPTY_FILTERS, minStrike: '0', maxStrike: '1.25', ticker: 'SPY', optionType: 'PUT', expiration: '2026-12-18' }), { ticker: 'SPY', optionType: 'PUT', expiration: '2026-12-18', minStrike: 0, maxStrike: 1.25 })
})
test('rejects reversed dates, invalid calendar dates, negative and nonfinite strikes', () => {
    assert.ok(validateFilters({ ...EMPTY_FILTERS, startDate: '2026-11-20', endDate: '2026-11-19' }).endDate)
    assert.ok(validateFilters({ ...EMPTY_FILTERS, expiration: '2026-02-30' }).expiration)
    for (const value of ['-1', 'Infinity', 'NaN']) {
        assert.ok(validateFilters({ ...EMPTY_FILTERS, minStrike: value }).minStrike)
    }
    assert.ok(validateFilters({ ...EMPTY_FILTERS, minStrike: '10', maxStrike: '0' }).maxStrike)
})
test('allows equal dates and strike boundaries', () => {
    assert.deepEqual(validateFilters({ ...EMPTY_FILTERS, startDate: '2026-11-20', endDate: '2026-11-20', minStrike: '0', maxStrike: '0' }), {})
})
test('empty CSV contains exactly the eight headers', () => {
    assert.equal(quotesToCsv([]), TABLE_HEADERS.join(',') + '\r\n')
})
test('CSV exports records in column order and escapes quotes, commas, newlines and formulas', () => {
    const record = { quoteTime: '2026-11-20', contract: 'A,"B"\nC', type: 'CALL', expiration: '2026-12-18', strike: 0, bid: 1.5, ask: 2, iv: null }
    assert.equal(quotesToCsv([record]).split('\r\n')[1], '2026-11-20,"A,""B""\nC",CALL,2026-12-18,0,1.5,2,')
    assert.ok(quotesToCsv([{ ...record, contract: '=1+1' }]).includes("'=1+1"))
})
