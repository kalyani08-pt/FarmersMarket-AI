import { useState } from 'react'
import ProduceArt from './ProduceArt'
import PuneOutlook from './PuneOutlook'
import './forecast.css'
import './showcase.css'

const samples = [
  ['Tomatoes', 36, 'kg', 18], ['Spinach', 20, 'bunch', 12],
  ['Cow Milk', 57, 'litre', 38], ['Potatoes', 32, 'kg', 25]
]

export default function Showcase({ restricted }) {
  const [view, setView] = useState('Market')
  const [query, setQuery] = useState('')
  const items = samples.filter(([name]) => name.toLowerCase().includes(query.trim().toLowerCase()))
  return <section id="showcase" aria-label="Read-only showcase">
    <div id="access" role={restricted ? 'status' : undefined}>
      <strong>{restricted ? 'This account has preview access only.' : 'Explore without an account'}</strong>
      <p>Listings and orders here are fictional. For full access, message Kalyani Patil privately on LinkedIn for an invitation. Never share passwords or codes.</p>
      <a href="https://github.com/kalyani08-pt" target="_blank" rel="noreferrer">Developer profile ↗</a>
    </div>
    <div className="show-options">
      {['Market', 'Farmer dashboard', 'Price forecasts'].map(label =>
        <button key={label} aria-pressed={view === label} onClick={() => setView(label)}>{label}</button>)}
    </div>
    {view === 'Price forecasts' ? <PuneOutlook /> : view === 'Market' ? <>
      <input type="search" aria-label="Search sample products" placeholder="Search sample products" value={query} onChange={e => setQuery(e.target.value)} />
      <div className="show-grid">
        {items.map(([name, price, unit]) => <article key={name}>
          <div className="show-photo"><ProduceArt name={name} /></div>
          <h3>{name}</h3><p>₹{price} / {unit}</p>
        </article>)}
      </div>
      {!items.length && <p role="status">No matches. Try milk or spinach.</p>}
    </> : <div className="show-farm">
      <h2>Meadow Farm · Sample inventory</h2>
      {samples.map(([name, price, unit, stock]) => <p key={name}><strong>{name}</strong>
        <span>{stock} {unit} · ₹{price} per {unit}</span></p>)}
      <h3>Sample order · Pending</h3><p>Cow Milk · 2 litres <strong>₹114</strong></p>
    </div>}
  </section>
}
