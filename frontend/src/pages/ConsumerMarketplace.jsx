import {
  useState,
  useEffect,
  useRef
} from 'react'

import { useAuth } from '@clerk/react'

import {
  ShoppingBasket, Apple, Milk, Wheat, Leaf, Carrot, Flower2, Bean, Flame, ArrowRight,
  ShoppingCart as CartIcon,
  PackageCheck,
  Search,
  LoaderCircle,
  RefreshCw
} from 'lucide-react'

import ProductCard from '../components/ProductCard'
import MarketplaceFilters from '../components/MarketplaceFilters'
import ShoppingCart from '../components/ShoppingCart'
import ConsumerOrders from '../components/ConsumerOrders'

import {
  getProducts,
  getCategories,
  addToCart,
  getErrorMessage
} from '../services/api'

import '../marketplace.css'


const symbols = { Fruits: Apple, Dairy: Milk, Grains: Wheat, Vegetables: Carrot,
  'Organic Produce': Leaf, Pulses: Bean, Spices: Flame }

const initialFilters = {
  search: '',
  category: '',
  sort: 'newest'
}

export default function ConsumerMarketplace({ profile }) {

  const { getToken } = useAuth()

  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [filters, setFilters] = useState(initialFilters)

  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)

  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const [cartOpen, setCartOpen] = useState(false)
  const [ordersOpen, setOrdersOpen] = useState(false)

  const requestId = useRef(0)
  const addLock = useRef(false)

  async function loadProducts(params) {

    const currentRequest = ++requestId.current

    setLoading(true)
    setError('')

    try {

      const response = await getProducts(getToken, params)

      if (currentRequest === requestId.current) {
        setProducts(response.data || [])
      }

    } catch (error) {

      if (currentRequest === requestId.current) {
        setError(getErrorMessage(error))
      }

    } finally {

      if (currentRequest === requestId.current) {
        setLoading(false)
      }

    }
  }

  useEffect(() => {

    loadProducts(initialFilters)

    getCategories()
      .then(response => {
        setCategories(response.data || [])
      })
      .catch(error => {
        setError(getErrorMessage(error))
      })

    return () => {
      requestId.current += 1
    }

  }, [])

  async function handleAddToCart(product) {

    if (addLock.current) return

    addLock.current = true

    setBusy(true)
    setError('')
    setMessage('')

    try {

      await addToCart(
        getToken,
        Number(product.id),
        1
      )

      setMessage(`${product.name} added to your cart.`)

    } catch (error) {

      setError(getErrorMessage(error))

    } finally {

      setBusy(false)
      addLock.current = false

    }
  }

  return (

    <main className="journal">
      <div className="journal-tools">
        <span>Welcome, {profile.full_name}</span>
        <button className="btn btn-outline" onClick={() => setOrdersOpen(true)}>
          <PackageCheck size={17} /> My Orders
        </button>
        <button className="btn btn-primary" onClick={() => setCartOpen(true)}>
          <CartIcon size={17} /> Shopping Cart
        </button>
      </div>
      <div className="journal-layout">
        <aside>
          <h2>Freshness<br/>you can see.</h2>
          <nav aria-label="Browse categories">
            {[{ id: '', name: 'All produce' }, ...categories].map(({ id, name }) => {
              const Icon = id === '' ? ShoppingBasket : symbols[name] || Flower2
              return <button key={id} aria-pressed={filters.category === String(id)}
                onClick={() => {
                  const next = { ...filters, category: String(id) }
                  setFilters(next)
                  setMessage('')
                  loadProducts(next)
                }}>
                <Icon size={19} strokeWidth={1.6} /> {name}
              </button>
            })}
          </nav>
          <div className="journal-herbs" aria-hidden="true"><Wheat/><Flower2/><Leaf/></div>
        </aside>
        <div className="journal-body">
          <section className="journal-hero">
            <h1>Straight from<br/>the <em>farm.</em></h1>
            <a className="btn btn-primary" href="#produce">Shop now <ArrowRight size={17}/></a>
          </section>
          <section id="produce" tabIndex={-1} aria-label="Shop produce">
      <MarketplaceFilters
        filters={filters}
        categories={categories}
        onChange={setFilters}
        onSearch={() => loadProducts(filters)}
      />

      <div className="market-section-header">

        <div>
          <h2>Explore Produce</h2>

          <p>
            {products.length} {products.length === 1 ? 'listing' : 'listings'} shown.
            Prices are displayed per listed unit.
          </p>
        </div>

        <button
          className="btn btn-outline"
          onClick={() => loadProducts(filters)}
          disabled={loading}
        >
          <RefreshCw size={17} />
          Refresh
        </button>

      </div>

      {message && (
        <div className="success-box" role="status">
          {message}
        </div>
      )}

      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}

      {loading ? (

        <div className="market-empty">

          <LoaderCircle className="spinner" size={36} />
          <p>Discovering fresh produce...</p>

        </div>

      ) : products.length ? (

        <div className="product-grid journal-products">

          {products.map(product => (

            <ProductCard
              key={product.id}
              product={product}
              busy={busy}
              onAddToCart={handleAddToCart}
            />

          ))}

        </div>

      ) : (

        <div className="market-empty">

          <Search size={45} />

          <h3>No products found</h3>

          <button
            className="btn btn-primary"
            onClick={() => {
              setFilters(initialFilters)
              loadProducts(initialFilters)
            }}
          >
            Clear Filters
          </button>

        </div>

      )}

          </section>
        </div>
      </div>

      {cartOpen && (

        <ShoppingCart

          onClose={() => setCartOpen(false)}

          onCheckout={() => {
            setCartOpen(false)
            setOrdersOpen(true)
            setMessage('Your order has been placed successfully.')
            loadProducts(filters)
          }}

        />

      )}

      {ordersOpen && (

        <ConsumerOrders
          onClose={() => setOrdersOpen(false)}
          onChanged={() => loadProducts(filters)}
        />

      )}

    </main>

  )
}