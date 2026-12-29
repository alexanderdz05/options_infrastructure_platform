import { useEffect, useRef, useState } from 'react'
import './App.css'

import { API_ENDPOINT, TICKERS, TABLE_HEADERS, EMPTY_FILTERS, validateFilters, buildRequest, quotesToCsv } from './options'
import type { Filters, OptionQuote, PreviewRequest } from './options'

type Theme = 'dark' | 'light'
type PreviewStatus = 'idle' | 'loading' | 'empty' | 'success' | 'error'

type AppProps = {
    loadQuotes?: (request: PreviewRequest) => Promise<OptionQuote[]>
    expirationDates?: string[]
}

function App({ loadQuotes, expirationDates = [] }: AppProps) {
    const [theme, setTheme] = useState<Theme>('dark')
    const [activeSection, setActiveSection] = useState('data-explorer')
    const [previewStatus, setPreviewStatus] = useState<PreviewStatus>('idle')
    const [quotes, setQuotes] = useState<OptionQuote[]>([])
    const [filters, setFilters] = useState<Filters>({ ...EMPTY_FILTERS })
    const [expirationMode, setExpirationMode] = useState('all')
    const [submitted, setSubmitted] = useState(false)
    const [request, setRequest] = useState<PreviewRequest | null>(null)
    const [copyStatus, setCopyStatus] = useState<'idle' | 'copied' | 'error'>('idle')
    const requestVersion = useRef(0)
    const copyTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
    const errors = validateFilters(filters)

    useEffect(() => () => {
        requestVersion.current += 1
        if (copyTimer.current) clearTimeout(copyTimer.current)
    }, [])

    function updateFilter(key: keyof Filters, value: string) {
        setFilters(current => ({ ...current, [key]: value }))
    }

    function reset() {
        requestVersion.current += 1
        setFilters({ ...EMPTY_FILTERS })
        setExpirationMode('all')
        setSubmitted(false)
        setQuotes([])
        setRequest(null)
        setPreviewStatus('idle')
    }

    async function preview(event: React.SubmitEvent<HTMLFormElement>) {
        event.preventDefault()
        setSubmitted(true)
        if (Object.keys(errors).length) return
        const nextRequest = buildRequest(filters)
        const version = ++requestVersion.current
        setRequest(nextRequest)
        setQuotes([])
        if (!loadQuotes) {
            setPreviewStatus('empty')
            return
        }
        setPreviewStatus('loading')
        try {
            const records = await loadQuotes(nextRequest)
            if (version !== requestVersion.current) return
            setQuotes(records)
            setPreviewStatus(records.length ? 'success' : 'empty')
        } catch {
            if (version === requestVersion.current) setPreviewStatus('error')
        }
    }

    function downloadCsv() {
        const url = URL.createObjectURL(new Blob([quotesToCsv(quotes)], { type: 'text/csv;charset=utf-8;' }))
        const link = document.createElement('a')
        link.href = url
        link.download = `options-${request?.ticker || 'all'}.csv`
        document.body.appendChild(link)
        link.click()
        link.remove()
        setTimeout(() => URL.revokeObjectURL(url), 1000)
    }

    async function copyEndpoint() {
        if (copyTimer.current) clearTimeout(copyTimer.current)
        try {
            await navigator.clipboard.writeText(API_ENDPOINT)
            setCopyStatus('copied')
            copyTimer.current = setTimeout(() => setCopyStatus('idle'), 2000)
        } catch {
            setCopyStatus('error')
        }
    }

    function fieldError(key: keyof Filters) {
        return submitted && errors[key]
            ? <span className="field-error" id={`${key}-error`}>{errors[key]}</span>
            : null
    }

    function errorAttributes(key: keyof Filters) {
        return {
            'aria-invalid': submitted && Boolean(errors[key]),
            'aria-describedby': submitted && errors[key] ? `${key}-error` : undefined,
        }
    }

    // Apply light/dark theme
    useEffect(() => {
        document.documentElement.setAttribute('data-theme', theme)
    }, [theme])

    // Highlight the navigation link for the visible section
    useEffect(() => {
        const updateActiveSection = () => {
            const apiSection = document.getElementById('api-access')
            if (!apiSection) return
            const apiPosition = apiSection.getBoundingClientRect().top
            if (apiPosition <= window.innerHeight * 0.6) {
                setActiveSection('api-access')
            } else {
                setActiveSection('data-explorer')
            }
        }
        window.addEventListener('scroll', updateActiveSection, { passive: true })
        updateActiveSection()
        return () => {
            window.removeEventListener('scroll', updateActiveSection)
        }
    }, [])

    return (
        <div className="shell">

            {/* NAVIGATION BAR */}
            <header className="topbar">
                <div className="brand">
                    <strong>FQE</strong>
                    <span>
                        Financial Quants<br />
                        &amp; Engineers
                    </span>
                </div>

                <nav aria-label="Platform">
                    <a
                        href="#data-explorer"
                        className={activeSection === 'data-explorer' ? 'active' : ''}
                        aria-current={activeSection === 'data-explorer' ? 'location' : undefined}
                    >
                        Data Explorer
                    </a>

                    <a
                        href="#api-access"
                        className={activeSection === 'api-access' ? 'active' : ''}
                        aria-current={activeSection === 'api-access' ? 'location' : undefined}
                    >
                        API Access
                    </a>

                    <button
                        type="button"
                        className="theme-toggle"
                        aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
                        onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
                    >
                        {theme === 'dark' ? '☀ Light Mode' : '☾ Dark Mode'}
                    </button>
                </nav>
            </header>{/* END NAVIGATION BAR */}

            <main>

                {/* DATA EXPLORER HEADING */}
                <div className="hero" id="data-explorer">
                    <p className="eyebrow">
                        Engineering &amp; Infrastructure / Data Platform
                    </p>
                    <h1>
                        Options Data Explorer
                    </h1>
                    <p>
                        Explore, preview, and export historical options data.
                    </p>
                </div>{/* END DATA EXPLORER HEADING */}

                {/* AVAILABLE UNDERLYINGS */}
                <section className="panel coverage" aria-label="Available underlyings">
                    <div className="eyebrow">Available underlyings</div>
                    <span>{TICKERS.join(' · ')}</span>
                </section>{/* END AVAILABLE UNDERLYINGS */}

                {/* MAIN DASHBOARD */}
                <div className="workspace">

                    {/* DATASET FILTERS */}
                    <section className="panel">
                        <div className="panel-heading">
                            <h2>Find a Dataset</h2>
                            <span className="eyebrow">01 / Filter data</span>
                        </div>

                        <form className="filters" aria-label="Dataset filters" onSubmit={preview} noValidate>
                            <label>
                                Underlying Ticker
                                <select value={filters.ticker} onChange={event => updateFilter('ticker', event.target.value)}>
                                    <option value="">All Underlyings</option>
                                    {TICKERS.map(ticker => (
                                        <option key={ticker} value={ticker}>{ticker}</option>
                                    ))}
                                </select>
                            </label>

                            <label>
                                Start Quote Date
                                <input
                                    type="date"
                                    value={filters.startDate}
                                    max={filters.endDate || undefined}
                                    onChange={event => updateFilter('startDate', event.target.value)}
                                    {...errorAttributes('startDate')}
                                />
                                {fieldError('startDate')}
                            </label>

                            <label>
                                End Quote Date
                                <input
                                    type="date"
                                    value={filters.endDate}
                                    min={filters.startDate || undefined}
                                    onChange={event => updateFilter('endDate', event.target.value)}
                                    {...errorAttributes('endDate')}
                                />
                                {fieldError('endDate')}
                            </label>

                            <label>
                                Option Type
                                <select value={filters.optionType} onChange={event => updateFilter('optionType', event.target.value)}>
                                    <option value="">All Types</option>
                                    <option value="CALL">Call</option>
                                    <option value="PUT">Put</option>
                                </select>
                            </label>

                            <label>
                                Min Strike ($)
                                <input
                                    type="number"
                                    min="0"
                                    step="any"
                                    placeholder="Any"
                                    value={filters.minStrike}
                                    onChange={event => updateFilter('minStrike', event.target.value)}
                                    {...errorAttributes('minStrike')}
                                />
                                {fieldError('minStrike')}
                            </label>

                            <label>
                                Max Strike ($)
                                <input
                                    type="number"
                                    min={filters.minStrike || '0'}
                                    step="any"
                                    placeholder="Any"
                                    value={filters.maxStrike}
                                    onChange={event => updateFilter('maxStrike', event.target.value)}
                                    {...errorAttributes('maxStrike')}
                                />
                                {fieldError('maxStrike')}
                            </label>

                            <label>
                                Expiration
                                <select
                                    value={expirationMode}
                                    onChange={event => {
                                        const value = event.target.value
                                        setExpirationMode(value)
                                        updateFilter('expiration', value === 'all' || value === 'custom' ? '' : value)
                                    }}
                                >
                                    <option value="all">All Expirations</option>
                                    {[...new Set(expirationDates)].sort().map(date => (
                                        <option key={date} value={date}>{date}</option>
                                    ))}
                                    <option value="custom">Choose a date…</option>
                                </select>
                            </label>

                            {expirationMode === 'custom' && (
                                <label>
                                    Expiration Date
                                    <input
                                        type="date"
                                        value={filters.expiration}
                                        onChange={event => updateFilter('expiration', event.target.value)}
                                        {...errorAttributes('expiration')}
                                    />
                                    {fieldError('expiration')}
                                </label>
                            )}

                            {submitted && Object.keys(errors).length > 0 && (
                                <p className="field-error" role="alert">
                                    Correct the highlighted filters before previewing.
                                </p>
                            )}

                            <div className="actions">
                                <button type="button" className="secondary" onClick={reset}>
                                    Reset
                                </button>
                                <button type="submit" className="primary" disabled={previewStatus === 'loading'}>
                                    {previewStatus === 'loading' ? 'Loading…' : 'Preview Data'}
                                </button>
                            </div>
                        </form>
                    </section>{/* END DATASET FILTERS */}

                    {/* DATA PREVIEW */}
                    <section className="panel preview">
                        <div className="panel-heading">
                            <h2>Data Preview</h2>
                            <span className="eyebrow">02 / Inspect &amp; export</span>
                        </div>

                        <div className="preview-toolbar">
                            <div className="formats" role="group" aria-label="Quote format">
                                <span>Historical Options Quotes</span>
                            </div>
                            <button type="button" className="primary" onClick={downloadCsv}>
                                Download CSV
                            </button>
                        </div>

                        {/* DATA TABLE */}
                        <div className="table-container" role="region" aria-label="Options quotes table" tabIndex={0}>
                            <table className="quotes-table" aria-label="Historical options quotes">
                                <thead>
                                    <tr>
                                        {TABLE_HEADERS.map((header) => (
                                            <th key={header} scope="col">
                                                {header}
                                            </th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {quotes.map((quote) => (
                                        <tr key={`${quote.contract}-${quote.quoteTime}`}>
                                            <td>{new Date(quote.quoteTime).toLocaleString('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).replace(',', '')}</td>
                                            <td>{quote.contract}</td>
                                            <td>{quote.type}</td>
                                            <td>{quote.expiration}</td>
                                            <td>{quote.strike}</td>
                                            <td>{quote.underlyingPrice != null ? `$${Number(quote.underlyingPrice).toFixed(2)}` : 'N/A'}</td>
                                            <td>{quote.bid != null ? `$${Number(quote.bid).toFixed(2)}` : 'N/A'}</td>
                                            <td>{quote.ask != null ? `$${Number(quote.ask).toFixed(2)}` : 'N/A'}</td>
                                            <td>{quote.iv != null ? `${(quote.iv * 100).toFixed(2)}%` : 'N/A'}</td>
                                            <td>{quote.delta != null ? quote.delta.toFixed(4) : 'N/A'}</td>
                                            <td>{quote.volume != null ? quote.volume.toLocaleString() : 'N/A'}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>{/* END DATA TABLE */}

                        {/* DATA STATES */}
                        {quotes.length === 0 && (
                            <div className="preview-placeholder" role="status" aria-live="polite">
                                {previewStatus === 'idle' &&
                                    'Select your filters to preview historical options quotes.'}
                                {previewStatus === 'loading' &&
                                    'Loading options quotes...'}
                                {previewStatus === 'empty' &&
                                    (loadQuotes
                                        ? 'No quotes found for the selected filters.'
                                        : 'Filters are ready. Preview data will be available when the data service is connected.')}
                                {previewStatus === 'error' &&
                                    'Unable to load options quotes. Please try again.'}
                                {previewStatus === 'success' && quotes.length === 0 &&
                                    'No quotes found for the selected filters.'}
                            </div>
                        )}{/* END DATA STATES */}

                        <p className="preview-summary muted" role="status">
                            {quotes.length > 0 ? `${quotes.length} quotes displayed.` : ''}
                        </p>
                    </section>{/* END DATA PREVIEW */}

                </div>{/* END MAIN DASHBOARD */}

                {/* API ACCESS */}
                <section className="api-section" id="api-access" aria-labelledby="api-title">
                    <h2 id="api-title">API Access</h2>

                    <div className="api-grid">

                        {/* DEVELOPER API */}
                        <section className="panel">
                            <div className="panel-heading">
                                <h3>Developer API</h3>
                                <span className="eyebrow">Endpoint preview</span>
                            </div>
                            <div className="panel-body">
                                <p>
                                    Query 256,000+ normalized options quotes across 20 tickers
                                    via REST or the <code>fqe</code> Python SDK. Supports filtering
                                    by ticker, date range, option type, strike range, and expiration.
                                    Live quotes refresh every 15 minutes during market hours.
                                </p>
                                <div className="endpoint">
                                    <code>
                                        <strong>GET</strong> {API_ENDPOINT}
                                    </code>
                                    <button type="button" className="secondary" onClick={copyEndpoint}>
                                        {copyStatus === 'copied' ? 'Copied!' : 'Copy'}
                                    </button>
                                </div>
                                <p className="muted" role="status">
                                    {copyStatus === 'copied'
                                        ? 'Endpoint copied to clipboard.'
                                        : copyStatus === 'error'
                                            ? 'Could not copy. Select and copy the endpoint above.'
                                            : 'Returns { data: [...], total: N } — paginated, all 15 quote fields.'}
                                </p>
                            </div>
                        </section>{/* END DEVELOPER API */}

                        {/* HOW IT WORKS */}
                        <section className="panel">
                            <div className="panel-heading">
                                <h3>How It Works</h3>
                                <span className="eyebrow">Platform overview</span>
                            </div>
                            <div className="panel-body">
                                <ol>
                                    <li>
                                        256,000+ Black-Scholes-priced quotes across 20 tickers,
                                        Aug–Nov 2026. Live data added every 15 min during market hours.
                                    </li>
                                    <li>
                                        Filter by ticker, date range, option type, strike, and
                                        expiration. All 15 quote fields returned, paginated.
                                    </li>
                                    <li>
                                        Preview and export CSV from this UI, or query directly
                                        with the <code>fqe</code> Python SDK.
                                    </li>
                                </ol>
                            </div>
                        </section>{/* END HOW IT WORKS */}

                    </div>
                </section>{/* END API ACCESS */}

            </main>

            {/* FOOTER */}
            <footer className="eyebrow">
                <span>FQE // Engineering &amp; Infrastructure</span>
                <span>Options Data Platform · Fall 2026</span>
            </footer>{/* END FOOTER */}

        </div> /* END shell */
    )
}

export default App
