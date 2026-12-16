import {useState, useEffect} from 'react'
import bundled from './pune.json'

const money = n => '₹' + n.toLocaleString('en-IN',{maximumFractionDigits:2})
const date = d => new Date(d+'T00:00:00Z').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'})
const day = d => Date.parse(d)/86400000

const reportUrl = 'https://raw.githubusercontent.com/kalyani08-pt/FarmersMarket-AI/main/frontend/src/components/pune.json'
const validDay = d => typeof d==='string' && /^\d{4}-\d{2}-\d{2}$/.test(d) && Number.isFinite(day(d))

function newer(report, previous) {
  const next = {...previous}
  const today = Math.floor((Date.now()+19800000)/86400000)
  for (const crop of Object.keys(previous)) {
    const {history,outlook} = report?.[crop] ?? {}
    if (!Array.isArray(history) || !history.length || history.length>61 ||
        !history.every((row,i)=>Array.isArray(row) && validDay(row[0]) &&
          Number.isFinite(row[1]) && row[1]>0 && (!i || row[0]>history[i-1][0]))) continue
    const latest = history.at(-1)[0]
    if (latest<=previous[crop].history.at(-1)[0] || day(latest)>today) continue
    if (!Array.isArray(outlook) || outlook.length!==2 ||
        !outlook.every((f,i)=>validDay(f?.date) && day(f.date)-day(latest)===[7,30][i] &&
          (f.estimate===null || (Number.isFinite(f.estimate) && f.estimate>=0)) &&
          Number.isFinite(f.radius) && f.radius>=0 && Number.isFinite(f.coverage) &&
          Number.isInteger(f.n) && typeof f.model==='string' && f.metrics?.[f.model] &&
          Object.values(f.metrics).every(m=>Array.isArray(m) && m.length===3 && m.every(Number.isFinite)))) continue
    next[crop] = {history,outlook}
  }
  return next
}

export default function PuneOutlook(){
  const [data,setData] = useState(bundled)
  useEffect(()=>{
    const controller = new AbortController()
    const update = async () => {
      try {
        const response = await fetch(reportUrl,{credentials:'omit',referrerPolicy:'no-referrer',
          signal:controller.signal,cache:'no-cache'})
        if (!response.ok) return
        const report = await response.json()
        if (!controller.signal.aborted) setData(old=>newer(report,old))
      } catch {
        // Preserve the last validated report when the public feed is offline.
      }
    }
    update()
    const timer = setInterval(update, 3600000)
    return ()=>{ clearInterval(timer); controller.abort() }
  },[])
  const [crop, select] = useState('Onion')
  const [index, horizon] = useState(0)
  const [cursor, inspect] = useState(null)
  const {history,outlook} = data[crop]
  const [asOf,last] = history.at(-1)
  const [when,value] = history[Math.min(cursor ?? history.length-1,history.length-1)]
  const f = outlook[index]
  const price = f.estimate
  const age = Math.floor((Date.now()+19800000)/86400000)-day(asOf)
  const stale = age>3 || age<0
  const cap = Math.max(...history.map(r=>r[1]),price+f.radius)
  const start = day(history[0][0])
  const x = d => 12+572*(day(d)-start)/(day(f.date)-start)
  const y = v => 143-130*v/cap
  return <details className="fm-trend" open>
    <summary>Pune mandi outlook <span>{stale?'Archive':'Recent data'} · {date(asOf)}</span></summary>
    <div style={{display:'flex',gap:12,flexWrap:'wrap',marginBlock:14}}>
      <select aria-label="Crop" style={{width:'auto'}} value={crop} onChange={e=>{select(e.target.value);inspect(null)}}>
        {Object.keys(data).map(c=><option key={c}>{c}</option>)}
      </select>
      <select aria-label="Forecast horizon" style={{width:'auto'}} value={index} onChange={e=>horizon(Number(e.target.value))}>
        <option value="0">7 days ahead</option><option value="1">30 days ahead</option>
      </select>
    </div>
    <p>Local variety · Wholesale modal price per quintal · AGMARKNET / Market Bhav</p>
    {stale && <p><strong>Historical projection only.</strong> Latest observation is outside the three-day freshness window.</p>}
    <p>{date(asOf)} · {money(last)} → {date(f.date)} · <strong>{price==null?'Insufficient recent data':money(price)}</strong>
      {price!=null && ' ('+(price>last?'+':'')+((price/last-1)*100).toFixed(1)+'%)'}</p>
    {price!=null && <>
      <svg viewBox="0 0 600 158" role="img" aria-label="Green dots show reported trading dates. Dashed line leads to the estimate. Vertical bar shows the empirical range.">
        <path d="M12 143H590" stroke="#ced9ca"/>
        {history.map(([d,v])=><circle key={d} cx={x(d)} cy={y(v)} r="3" fill="#225b40"/>)}
        <path d={'M'+x(asOf)+' '+y(last)+' L584 '+y(price)} stroke="#ac5215" strokeWidth="2" strokeDasharray="5 4"/>
        <path d={'M584 '+y(price+f.radius)+' V'+y(Math.max(0,price-f.radius))} stroke="#ac5215" strokeWidth="8" opacity=".35"/>
        <circle cx="584" cy={y(price)} r="5" fill="#ac5215"/>
        <circle cx={x(when)} cy={y(value)} r="6" fill="white" stroke="#225b40" strokeWidth="3"/>
      </svg>
      <label>Reported · {date(when)} · {money(value)}
        <input style={{width:'100%'}} type="range" min="0" max={history.length-1} value={Math.min(cursor ?? history.length-1,history.length-1)} onChange={e=>inspect(+e.target.value)}/>
      </label>
      <p>Dashed line to estimate · Empirical range {money(Math.max(0,price-f.radius))} – {money(price+f.radius)}. It covered {Math.round(f.coverage*100)}% of test prices.</p>
    </>}
    <p>Lowest validation MAE · <strong>{f.model}</strong></p>
    {f.metrics[f.model][2]<0 && <p>Weak test result. Squared error exceeded that of the test mean. Treat this estimate as experimental.</p>}
    <details><summary>Compare methods · {f.n} test dates</summary>
      <div style={{overflowX:'auto'}}><table><thead><tr><th>Method</th><th>MAE</th><th>RMSE</th><th>R²</th></tr></thead>
        <tbody>{Object.entries(f.metrics).map(([name,m])=><tr key={name}><th scope="row">{name}</th>{m.map((n,i)=><td key={i}>{n.toFixed(i===2?3:2)}</td>)}</tr>)}</tbody>
      </table></div>
      <p>July 2025 – April 2026 · Exact calendar dates with recorded prices. Lower MAE and RMSE are better. Last price repeats the latest observation.</p>
    </details>
  </details>
}
