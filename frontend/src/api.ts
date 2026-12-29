import { API_ENDPOINT } from './options'
import type { OptionQuote, PreviewRequest } from './options'

// This is the bridge between the frontend and the FastAPI backend. Defines what a raw backend response looks like (BackendQuote), maps snake_case backend fields to camelCase frontend fields (toOptionQuote), and exports loadQuotes() which is the actual fetch() call the app makes.

type BackendQuote = {
    option_symbol: string
    underlying: string
    timestamp: string
    expiration: string
    option_type: string
    strike: number
    underlying_price: number
    bid: number
    ask: number
    mid_price: number
    implied_volatility: number
    delta: number
    volume: number
    open_interest: number
    theoretical_price: number | null
}

function toOptionQuote(q: BackendQuote): OptionQuote {
    return {
        quoteTime: q.timestamp,
        contract: q.option_symbol,
        type: q.option_type.toUpperCase() as 'CALL' | 'PUT',
        expiration: q.expiration,
        strike: Number(q.strike),
        underlyingPrice: Number(q.underlying_price),
        bid: Number(q.bid),
        ask: Number(q.ask),
        iv: q.implied_volatility != null ? Number(q.implied_volatility) : null,
        delta: q.delta != null ? Number(q.delta) : null,
        volume: q.volume != null ? Number(q.volume) : null,
    }
}

export async function loadQuotes(request: PreviewRequest): Promise<OptionQuote[]> {
    const params = new URLSearchParams()

    if (request.ticker)      params.set('underlying', request.ticker)
    if (request.startDate)   params.set('start_date', request.startDate)
    if (request.endDate)     params.set('end_date', request.endDate)
    if (request.optionType)  params.set('option_type', request.optionType.toLowerCase())
    if (request.minStrike != null) params.set('min_strike', String(request.minStrike))
    if (request.maxStrike != null) params.set('max_strike', String(request.maxStrike))
    if (request.expiration)  params.set('expiration', request.expiration)

    params.set('limit', '500')

    const url = `${import.meta.env.VITE_API_BASE ?? ''}${API_ENDPOINT}?${params.toString()}`
    const res = await fetch(url)
    if (!res.ok) throw new Error(`API error ${res.status}`)

    const json = await res.json() as { data: BackendQuote[]; total: number }
    return json.data.map(toOptionQuote)
}