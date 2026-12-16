import {
  useState,
  useEffect,
  useCallback
} from 'react'

import { useAuth } from '@clerk/react'
import FarmerOrders from '../components/FarmerOrders'

import {
  Tractor,
  Package,
  Plus,
  AlertTriangle,
  IndianRupee,
  PackageX,
  ShoppingBag,
  TrendingUp,
  RefreshCw,
  LoaderCircle
} from 'lucide-react'

import ProductCard from '../components/ProductCard'
import ProductForm from '../components/ProductForm'

import {
  getCategories,
  getFarmerProfile,
  getFarmerProducts,
  getFarmerStatistics,
  createProduct,
  updateProduct,
  updateProductStatus,
  getErrorMessage
} from '../services/api'

import '../marketplace.css'

export default function FarmerDashboard({ profile }) {

  const { getToken } = useAuth()
  const [ordersOpen, setOrdersOpen] = useState(false)
  const [farm, setFarm] = useState(null)
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [stats, setStats] = useState({})

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [busy, setBusy] = useState(false)

  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [message, setMessage] = useState('')

  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState(null)

  const [search, setSearch] = useState('')

  const loadDashboard = useCallback(async () => {

    setLoading(true)
    setError('')

    try {

      const [farmResult, productResult, categoryResult, statsResult] =
        await Promise.all([
          getFarmerProfile(getToken),
          getFarmerProducts(getToken),
          getCategories(),
          getFarmerStatistics(getToken)
        ])

      setFarm(farmResult.data)
      setProducts(productResult.data || [])
      setCategories(categoryResult.data || [])
      setStats(statsResult.data || {})

    } catch (error) {

      setError(getErrorMessage(error))

    } finally {

      setLoading(false)

    }

  }, [getToken])

  useEffect(() => {
    loadDashboard()
  }, [loadDashboard])

  function openForm(product = null) {

    setEditing(product)
    setFormError('')
    setMessage('')
    setModalOpen(true)

  }

  async function saveProduct(data) {

    if (saving) return

    setSaving(true)
    setFormError('')

    try {

      if (editing) {

        await updateProduct(
          getToken,
          editing.id,
          data
        )

      } else {

        await createProduct(getToken, data)

      }

      setMessage(
        editing
          ? 'Product updated successfully.'
          : 'Product added successfully.'
      )

      setModalOpen(false)
      setEditing(null)

      await loadDashboard()

    } catch (error) {

      setFormError(getErrorMessage(error))

    } finally {

      setSaving(false)

    }
  }

  async function toggleProduct(product) {

    if (busy) return

    const action = product.is_active
      ? 'deactivate'
      : 'activate'

    if (!window.confirm(
      `Are you sure you want to ${action} ${product.name}?`
    )) return

    setBusy(true)
    setError('')
    setMessage('')

    try {

      await updateProductStatus(
        getToken,
        product.id,
        !product.is_active
      )

      setMessage('Product status updated.')

      await loadDashboard()

    } catch (error) {

      setError(getErrorMessage(error))

    } finally {

      setBusy(false)

    }
  }

  const visibleProducts = products.filter(product =>
    product.name.toLowerCase().includes(
      search.trim().toLowerCase()
    )
  )

  return (
    <main className="dashboard-page market-dashboard">

      <div className="dashboard-welcome">

        <span className="eyebrow">
          <Tractor size={18} />
          Farmer Workspace
        </span>

        <h1>
          {farm?.farm_name || profile.full_name}
        </h1>

        <p>
          {farm?.location || 'Manage your agricultural business'}
        </p>

      </div>

      <div className="statistics-grid">

        <article className="statistics-card">
          <Package />
          <span>Total Products</span>
          <strong>{stats.total_products ?? '—'}</strong>
        </article>

        <article className="statistics-card warning-stat">
          <AlertTriangle />
          <span>Low Stock</span>
          <strong>{stats.low_stock ?? '—'}</strong>
        </article>

        <article className="statistics-card danger-stat">
          <PackageX />
          <span>Out of Stock</span>
          <strong>{stats.out_of_stock ?? '—'}</strong>
        </article>

        <article className="statistics-card">
          <IndianRupee />
          <span>Inventory Value</span>
          <strong>
            {stats.inventory_value == null
              ? '—'
              : `₹${Number(stats.inventory_value).toLocaleString('en-IN')}`}
          </strong>
        </article>

      </div>

      <section className="inventory-section">

        <div className="market-section-header">

          <div>
            <h2>My Products</h2>
            <p>Manage produce, prices and stock.</p>
          </div>

          <div className="market-actions">

            <button
              className="btn btn-outline"
              onClick={loadDashboard}
              disabled={loading || busy}
            >
              <RefreshCw size={17} />
              Refresh
            </button>

            <button
              className="btn btn-primary"
              disabled={loading || !categories.length}
              onClick={() => openForm()}
            >
              <Plus size={19} />
              Add Product
            </button>

          </div>

        </div>

        <input
          className="inventory-search"
          placeholder="Search your products..."
          aria-label="Search your products"
          value={search}
          onChange={event => setSearch(event.target.value)}
        />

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
            <LoaderCircle className="spinner" size={35} />
            <p>Loading inventory...</p>
          </div>

        ) : visibleProducts.length ? (

          <div className="product-grid">

            {visibleProducts.map(product => (
              <ProductCard
                key={product.id}
                product={product}
                farmer
                onEdit={openForm}
                onToggle={toggleProduct}
                busy={busy}
              />
            ))}

          </div>

        ) : (

          <div className="market-empty">

            <Package size={45} />

            <h3>
              {search ? 'No matching products' : 'No products yet'}
            </h3>

            <p>
              {search
                ? 'Try a different search.'
                : 'Add your first agricultural product to the marketplace.'}
            </p>

          </div>

        )}

      </section>

      <div className="market-secondary-grid">

        <article className="feature-card">

          <div className="feature-icon">
            <ShoppingBag size={28} />
          </div>

          <h3>Incoming Orders</h3>

          <p>Manage customer orders and purchase history.</p>

          <button
           className="btn btn-primary"
           onClick={() => setOrdersOpen(true)}
           >
             Manage Orders
            </button>

        </article>

        <article className="feature-card">

          <div className="feature-icon">
            <TrendingUp size={28} />
          </div>

          <h3>Price Intelligence</h3>

          <p>Explore Pune crop projections and compare historical Lasalgaon onion prices.</p>
          <button aria-controls="forecast" className="btn btn-primary" onClick={() => {
            const panel = document.querySelector('details.fm-trend')
            if (!panel) return
            panel.open = true
            panel.querySelector('summary')?.focus({ preventScroll: true })
            panel.scrollIntoView({ block: 'start' })
          }}>View Price Forecast</button>

        </article>

      </div>

      {modalOpen && (
        <ProductForm
          key={editing?.id || 'new'}
          product={editing}
          categories={categories}
          saving={saving}
          error={formError}
          onSave={saveProduct}
          onClose={() => {
            if (!saving) setModalOpen(false)
          }}
        />
      )}
    {ordersOpen && (
  <FarmerOrders
    onClose={() => setOrdersOpen(false)}
    onChanged={loadDashboard}
  />
)}
    </main>
  )
}