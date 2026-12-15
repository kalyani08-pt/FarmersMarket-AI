import {
  useState,
  useEffect,
  useRef
} from 'react'

import { useAuth } from '@clerk/react'

import {
  ShoppingBasket,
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

      const response = await getProducts(params)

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

    <main className="dashboard-page market-dashboard">

      <div className="dashboard-welcome">

        <span className="eyebrow">
          <ShoppingBasket size={18} />
          Consumer Marketplace
        </span>

        <h1>Fresh produce, directly from farmers.</h1>

        <p>
          Welcome, {profile.full_name}.
          Discover local farms and fresh produce.
        </p>

      </div>

      <div className="consumer-shortcuts">

        <button
          className="btn btn-primary"
          onClick={() => setCartOpen(true)}
        >
          <CartIcon size={20} />
          Shopping Cart
        </button>

        <button
          className="btn btn-outline"
          onClick={() => setOrdersOpen(true)}
        >
          <PackageCheck size={20} />
          My Orders
        </button>

      </div>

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
            {products.length} listings shown.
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

        <div className="product-grid">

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