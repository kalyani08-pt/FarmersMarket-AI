import { useState } from 'react'
import { Sprout } from 'lucide-react'
import milk from '../assets/journal-milk.jpg'
import produce from '../assets/journal-produce.jpg'

// Row-major positions in the four-column photo sheet.
const matches = [
  /^tomato(es)?$/, /^(spinach|palak)$/, /^(capsicum|bell peppers?)$/, /^(red )?onions?$/,
  /^potato(es)?$/, /^carrots?$/, /^cucumbers?$/, /^cauliflowers?$/,
  /^apples?$/, /^bananas?$/, /^(green )?grapes?$/, /^mango(es|s)?$/,
  /^(white |basmati )?rice$/, /^wheat( grain)?$/, /^(yellow lentils|toor dal|tur dal)$/, /^red chill?i powder$/
]

export default function ProduceArt({ name, url, small = false }) {
  const [failed, setFailed] = useState(null)
  const key = (name || '').trim().toLowerCase().replace(/^(fresh |organic )+/, '')
  const tile = matches.findIndex(pattern => pattern.test(key))
  const isMilk = /^(cow'?s? )?milk$/.test(key)
  const photo = url && url !== failed
  const sample = !photo && (tile >= 0 || isMilk)
  const style = isMilk ? { backgroundImage: 'url(' + milk + ')' } : {
    backgroundImage: 'url(' + produce + ')',
    backgroundSize: '408% 408%',
    backgroundPosition: ((2 + 102 * (tile % 4)) / 3.08) + '% ' +
      ((2 + 102 * Math.floor(tile / 4)) / 3.08) + '%'
  }
  return <span className={small ? 'produce-art mini-art' : 'produce-art'}>
    {photo ? <img src={url} alt={name} referrerPolicy="no-referrer" loading="lazy"
      onError={() => setFailed(url)} /> : sample ?
      <span className="art-tile" role="img" aria-label={'Illustrative image of ' + name} style={style}/> :
      <Sprout size={small ? 22 : 52} strokeWidth={1.3} aria-hidden="true" />}
    {sample && !small && <small className="journal-sample">Illustration</small>}
  </span>
}
