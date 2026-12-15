import ProduceArt from './ProduceArt'
import { useEffect, useState, useCallback } from 'react'
import { useAuth } from '@clerk/react'
import { PackageCheck, X, LoaderCircle } from 'lucide-react'

import {
  getConsumerOrders,
  cancelOrder,
  getErrorMessage
} from '../services/api'

export default function ConsumerOrders({ onClose, onChanged }) {

  const { getToken } = useAuth()

  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const loadOrders = useCallback(async () => {

    setLoading(true)

    try {
      const response = await getConsumerOrders(getToken)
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

  async function cancel(id) {

    if (busy) return

    if (!window.confirm('Cancel this order?')) return

    setBusy(true)
    setError('')

    try {
      await cancelOrder(getToken, id)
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
        aria-label="My orders"
      >

        <div className="market-section-header">

          <h2>My Orders</h2>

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
            <p>Loading orders...</p>
          </div>

        ) : orders.length === 0 ? (

          <div className="market-empty">
            <PackageCheck size={42} />
            <h3>No orders yet</h3>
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

                <h3>{order.farm_name}</h3>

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

                  <span>Total</span>

                  <strong>
                    ₹{Number(order.total_amount).toFixed(2)}
                  </strong>

                </div>

                {order.status === 'pending' && (

                  <button
                    className="btn btn-outline full-width"
                    disabled={busy}
                    onClick={() => cancel(order.id)}
                  >
                    Cancel Order
                  </button>

                )}

              </article>

            ))}

          </div>

        )}

      </section>

    </div>

  )
}