import {useState, useEffect} from 'react'
import {useAuth} from '@clerk/react'
import {authenticatedRequest} from '../services/api'
import './forecast.css'
import PuneOutlook from './PuneOutlook'

const rupees = new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'})
const month = s => new Date(s+'-01T00:00:00Z').toLocaleDateString('en-IN',
  {month:'short',year:'numeric',timeZone:'UTC'})

function Plot({rows,i}) {
  const max = Math.ceil(Math.max(...rows.flatMap(p=>[p.actual,p.forecast]))/2000)*2000 || 2000
  const x = n => 70 + n*660/Math.max(1,rows.length-1)
  const y = n => 226 - 200*n/max
  return <svg viewBox="0 0 760 270" role="img" aria-label="Observed and predicted monthly onion prices in rupees per quintal. Use the slider below for individual values.">
    {[0,1,2,3,4].map(k=><g key={k}>
      <line x1="70" x2="730" y1={y(k*max/4)} y2={y(k*max/4)} stroke="#dce8df"/>
      <text x="60" y={y(k*max/4)+5} textAnchor="end">{k*max/4}</text>
    </g>)}
    {rows.map((r,k)=>k%12===0 && <text key={r.month} x={x(k)} y="253">{month(r.month)}</text>)}
    <line x1={x(i)} x2={x(i)} y1="16" y2="226" stroke="#789585"/>
    {['actual','forecast'].map((key,k)=><g key={key} stroke={k?'#b45309':'#205c3f'}>
      <polyline points={rows.map((p,j)=>x(j)+','+y(p[key])).join(' ')}
        fill="none" strokeWidth="3" strokeLinejoin="round" strokeDasharray={k?'8 5':undefined}/>
      <circle cx={x(i)} cy={y(rows[i][key])} r="5" fill="white" strokeWidth="3"/>
    </g>)}
  </svg>
}

export default function PriceForecast() {
  const {getToken}=useAuth()
  const [report,setReport]=useState(null)
  const [choice,choose]=useState(null)
  const [attempt,retry]=useState(0)
  useEffect(()=>{
    let active=true
    authenticatedRequest(getToken,{method:'GET',url:'/farmer/forecast'})
      .then(({data})=>{
        if(active) setReport(data?.history?.length && data.test ? data : false)
      }).catch(()=>{if(active) setReport(false)})
    return ()=>{active=false}
  },[getToken,attempt])
  const rows=report?.history || []
  const i=Math.min(choice ?? rows.length-1,rows.length-1)
  const p=rows[i]
  const change=e=>choose(Number(e.target.value))
  return <><PuneOutlook/><details className="fm-trend" open>
    <summary>Lasalgaon onion prices <span>Historical comparison · 2018–2020</span></summary>
    {report===false ? <button type="button" onClick={()=>{setReport(null);retry(n=>n+1)}}>Report unavailable · Retry</button>
      : !p ? <p role="status">Loading prices…</p> : <>
      <div className="fm-controls">
        <p>Wholesale price per quintal · No live prices</p>
        <select aria-label="Historical month" value={i} onChange={change}>
          {rows.map((r,j)=><option key={r.month} value={j}>{month(r.month)}</option>)}
        </select>
      </div>
      <div className="fm-values" aria-live="polite">
        <div>Actual · solid<strong>{rupees.format(p.actual)}</strong></div>
        <div>Forecast · dashed<strong>{rupees.format(p.forecast)}</strong></div>
        <div>Absolute error<strong>{rupees.format(Math.abs(p.actual-p.forecast))}</strong></div>
      </div>
      <Plot rows={rows} i={i}/>
      <input type="range" aria-label="Explore monthly prices" aria-valuetext={month(p.month)}
        min="0" max={rows.length-1} value={i} onChange={change}/>
      <p>{report.selected} had the lowest validation MAE in 2015–2017. Each forecast uses only prices observed before the selected month and calendar information.</p>
      <details>
        <summary>Compare methods over {rows.length} test months</summary>
        <div className="fm-scroll"><table>
          <thead><tr><th>Method</th><th>MAE ₹</th><th>RMSE ₹</th><th>R²</th></tr></thead>
          <tbody>{Object.entries(report.test).sort((a,b)=>a[1].mae-b[1].mae).map(([name,m])=>
            <tr key={name}><th scope="row">{name}</th><td>{m.mae.toFixed(2)}</td><td>{m.rmse.toFixed(2)}</td><td>{m.r2.toFixed(3)}</td></tr>)}</tbody>
        </table></div>
        <p>Lower MAE and RMSE are better. Higher R² is better. Last month repeats the previous observed price.</p>
      </details>
    </>}
  </details></>
}
