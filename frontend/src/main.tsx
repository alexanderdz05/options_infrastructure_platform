import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { loadQuotes } from './api.ts'

// Connect UI to the backend
createRoot(document.getElementById('root')!).render(
    <StrictMode>
        <App loadQuotes={loadQuotes} />
    </StrictMode>,
)