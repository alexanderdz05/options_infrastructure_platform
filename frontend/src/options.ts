// Shared constants. Contains the ticker list, table headers, the OptionQuote/Filters/PreviewRequest TypeScript types, filter validation logic, buildRequest(), and quotesToCsv() for CSV export. No React, simply data and types here.

export const API_ENDPOINT = '/api/v1/options'
export const TICKERS = [
    'AAPL', 'AMD', 'AMZN', 'BAC', 'GLD', 'GOOGL', 'GS', 'INTC', 'IWM', 'JPM',
    'META', 'MSFT', 'NFLX', 'NVDA', 'PLTR', 'QQQ', 'SPY', 'TLT', 'TSLA', 'XLF',
] as const
export const TABLE_HEADERS = ['Quote Time (ET)', 'Contract', 'Type', 'Expiration', 'Strike', 'Underlying Price', 'Bid', 'Ask', 'IV', 'Delta', 'Volume']
export type OptionQuote = {
    quoteTime: string
    contract: string
    type: 'CALL' | 'PUT'
    expiration: string
    strike: number
    underlyingPrice: number
    bid: number
    ask: number
    iv: number | null
    delta: number | null
    volume: number | null
}
export type Filters = {
    ticker: string
    startDate: string
    endDate: string
    optionType: string
    minStrike: string
    maxStrike: string
    expiration: string
}
export const EMPTY_FILTERS: Filters = {
    ticker: '', startDate: '', endDate: '', optionType: '', minStrike: '', maxStrike: '', expiration: '',
}
// Frontend request model. Map these fields to FastAPI parameters in the adapter.
export type PreviewRequest = {
    ticker?: string
    startDate?: string
    endDate?: string
    optionType?: string
    minStrike?: number
    maxStrike?: number
    expiration?: string
}
export function validateFilters(filters: Filters): Partial<Record<keyof Filters, string>> {
    const errors: Partial<Record<keyof Filters, string>> = {}
    for (const key of ['startDate', 'endDate', 'expiration'] as const) {
        const value = filters[key]
        if (value && (!/^\d{4}-\d{2}-\d{2}$/.test(value) || !Number.isFinite(Date.parse(value)) || new Date(value).toISOString().slice(0, 10) !== value)) {
        errors[key] = 'Enter a valid date.'
        }
    }
    if (!errors.startDate && !errors.endDate && filters.startDate && filters.endDate && filters.endDate < filters.startDate) {
        errors.endDate = 'End date must be on or after the start date.'
    }
    for (const key of ['minStrike', 'maxStrike'] as const) {
        if (filters[key] && (!Number.isFinite(Number(filters[key])) || Number(filters[key]) < 0)) {
        errors[key] = 'Enter a nonnegative strike price.'
        }
    }
    if (!errors.minStrike && !errors.maxStrike && filters.minStrike !== '' && filters.maxStrike !== '' && Number(filters.minStrike) > Number(filters.maxStrike)) {
        errors.maxStrike = 'Maximum strike must be at least the minimum strike.'
    }
    return errors
}
export function buildRequest(filters: Filters): PreviewRequest {
    const request: PreviewRequest = {}
    for (const key of ['ticker', 'startDate', 'endDate', 'optionType', 'expiration'] as const) {
        if (filters[key]) request[key] = filters[key]
    }
    for (const key of ['minStrike', 'maxStrike'] as const) {
        if (filters[key] !== '') request[key] = Number(filters[key])
    }
    return request
}
export function quotesToCsv(quotes: OptionQuote[]): string {
    const escapeCell = (value: string | number | null) => {
        let text = String(value ?? '')
        // Prevent spreadsheet applications from interpreting external text as formulas.
        if (typeof value === 'string' && /^[=+\-@\t\r\n]/.test(text)) text = `'${text}`
        return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text
    }
    return [TABLE_HEADERS, ...quotes.map(q => [q.quoteTime, q.contract, q.type, q.expiration, q.strike, q.underlyingPrice, q.bid, q.ask, q.iv, q.delta, q.volume])]
        .map(row => row.map(escapeCell).join(',')).join('\r\n') + '\r\n'
}