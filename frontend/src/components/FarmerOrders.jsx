import ProduceArt from './ProduceArt'
import { useState, useEffect, useCallback } from 'react'
import { useAuth } from '@clerk/react'

import {
  ShoppingBag,
  X,
  LoaderCircle
} from 'lucide-react'

import {
  getFarmerOrders,
  updateOrderStatus,
  getErrorMessage
} from '../services/api'

export default function FarmerOrders({ onClose, onChanged }) {

  const { getToken } = useAuth()

  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const loadOrders = useCallback(async () => {

    setLoading(true)

    try {
      const response = await getFarmerOrders(getToken)
      setOrders(response.data || [])
    } catch (error) {
      setError(getErrorMessage(error))
    } finally {
      setLoading(false)
    }

  }, [getToken])

  useEffect(() => {
    loadOrders()
  }, [loadOrders])

  async function changeStatus(id, status) {

    if (busy) return

    if (!window.confirm(`Mark this order as ${status}?`)) return

    setBusy(true)
    setError('')

    try {

      await updateOrderStatus(getToken, id, status)

      await loadOrders()

      onChanged?.()

    } catch (error) {

      setError(getErrorMessage(error))

    } finally {

      setBusy(false)

    }
  }

  return (

    <div className="market-modal-backdrop">

      <section
        className="market-modal order-modal"
        role="dialog"
        aria-modal="true"
        aria-label="Incoming orders"
      >

        <div className="market-section-header">

          <h2>Incoming Orders</h2>

          <button
            className="icon-button"
            aria-label="Close orders"
            disabled={busy}
            onClick={onClose}
          >
            <X />
          </button>

        </div>

        {error && (
          <div className="error-box">{error}</div>
        )}

        {loading ? (

          <div className="market-empty">
            <LoaderCircle className="spinner" />
            <p>Loading incoming orders...</p>
          </div>

        ) : orders.length === 0 ? (

          <div className="market-empty">
            <ShoppingBag size={42} />
            <h3>No incoming orders</h3>
          </div>

        ) : (

          <div className="order-list">

            {orders.map(order => (

              <article className="order-card" key={order.id}>

                <div className="order-heading">

                  <strong>Order #{order.id}</strong>

                  <span className={`order-status ${order.status}`}>
                    {order.status}
                  </span>

                </div>

                <h3>{order.customer_name}</h3>

                <p>{order.delivery_address}</p>

                <p>
                  {new Date(order.created_at).toLocaleString('en-IN')}
                </p>

                {order.items.map((item, index) => (

                  <div className="order-item-row" key={index}>

                    <span>
                      <ProduceArt small name={item.product_name}/> {item.product_name}
                      {' × '}{item.quantity} {item.unit}
                    </span>

                    <strong>
                      ₹{Number(item.subtotal).toFixed(2)}
                    </strong>

                  </div>

                ))}

                <div className="cart-total">

                  <span>Order Value</span>

                  <strong>
                    ₹{Number(order.total_amount).toFixed(2)}
                  </strong>

                </div>

                <div className="market-actions">

                  {order.status === 'pending' && (

                    <button
                      className="btn btn-primary"
                      disabled={busy}
                      onClick={() =>
                        changeStatus(order.id, 'confirmed')
                      }
                    >
                      Confirm Order
                    </button>

                  )}

                  {order.status === 'confirmed' && (

                    <button
                      className="btn btn-primary"
                      disabled={busy}
                      onClick={() =>
                        changeStatus(order.id, 'completed')
                      }
                    >
                      Complete Order
                    </button>

                  )}

                  {['pending', 'confirmed'].includes(order.status) && (

                    <button
                      className="btn btn-outline"
                      disabled={busy}
                      onClick={() =>
                        changeStatus(order.id, 'cancelled')
                      }
                    >
                      Cancel
                    </button>

                  )}

                </div>

              </article>

            ))}

          </div>

        )}

      </section>

    </div>

  )
}