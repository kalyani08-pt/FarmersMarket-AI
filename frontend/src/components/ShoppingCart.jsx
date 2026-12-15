import ProduceArt from './ProduceArt'
import { useState, useEffect, useCallback } from 'react'
import { useAuth } from '@clerk/react'

import {
  ShoppingCart as CartIcon,
  Trash2,
  Plus,
  Minus,
  LoaderCircle,
  X
} from 'lucide-react'

import {
  getCart,
  updateCartItem,
  removeCartItem,
  checkout,
  getErrorMessage
} from '../services/api'

export default function ShoppingCart({ onClose, onCheckout }) {

  const { getToken } = useAuth()

  const [cart, setCart] = useState({
    items: [],
    total: 0
  })

  const [address, setAddress] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const loadCart = useCallback(async () => {

    setLoading(true)

    try {
      const response = await getCart(getToken)
      setCart(response.data)
    } catch (error) {
      setError(getErrorMessage(error))
    } finally {
      setLoading(false)
    }

  }, [getToken])

  useEffect(() => {
    loadCart()
  }, [loadCart])

  async function changeQuantity(item, quantity) {

    if (busy || quantity < 1) return

    setBusy(true)
    setError('')

    try {

      await updateCartItem(
        getToken,
        item.id,
        quantity
      )

      await loadCart()

    } catch (error) {

      setError(getErrorMessage(error))

    } finally {

      setBusy(false)

    }
  }

  async function removeItem(id) {

    if (busy) return

    setBusy(true)
    setError('')

    try {
      await removeCartItem(getToken, id)
      await loadCart()
    } catch (error) {
      setError(getErrorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  async function placeOrder(event) {

    event.preventDefault()

    if (busy) return

    setBusy(true)
    setError('')

    try {

      await checkout(getToken, address.trim())

      onCheckout()

    } catch (error) {

      setError(getErrorMessage(error))
      await loadCart()

    } finally {

      setBusy(false)

    }
  }

  const invalidItems = cart.items.some(item =>
    !item.is_active ||
    item.quantity > item.stock_quantity
  )

  return (

    <div className="market-modal-backdrop">

      <section
        className="market-modal order-modal"
        role="dialog"
        aria-modal="true"
        aria-label="Shopping cart"
      >

        <div className="market-section-header">

          <h2>Shopping Cart</h2>

          <button
            className="icon-button"
            aria-label="Close cart"
            onClick={onClose}
            disabled={busy}
          >
            <X />
          </button>

        </div>

        {error && (
          <div className="error-box" role="alert">
            {error}
          </div>
        )}

        {loading ? (

          <div className="market-empty">
            <LoaderCircle className="spinner" />
            <p>Loading your cart...</p>
          </div>

        ) : cart.items.length === 0 ? (

          <div className="market-empty">
            <CartIcon size={42} />
            <h3>Your cart is empty</h3>
            <p>Explore the marketplace to add products.</p>
          </div>

        ) : (

          <>

            <div className="cart-items">

              {cart.items.map(item => (

                <article className="cart-item" key={item.id}>

                  <div>

                    <ProduceArt small name={item.name} url={item.image_url}/>
                    <h3>{item.name}</h3>
                    <p>{item.farm_name}</p>
                    <p>
                      ₹{Number(item.unit_price).toFixed(2)}
                      {' / '}{item.unit}
                    </p>

                    {(!item.is_active ||
                      item.quantity > item.stock_quantity) && (

                      <span className="stock-badge stock-out">
                        Unavailable quantity
                      </span>

                    )}

                  </div>

                  <div className="quantity-control">

                    <button
                      type="button"
                      aria-label="Decrease quantity"
                      disabled={busy || item.quantity <= 1}
                      onClick={() =>
                        changeQuantity(item, item.quantity - 1)
                      }
                    >
                      <Minus size={15} />
                    </button>

                    <strong>{item.quantity}</strong>

                    <button
                      type="button"
                      aria-label="Increase quantity"
                      disabled={
                        busy ||
                        !item.is_active ||
                        item.quantity >= item.stock_quantity
                      }
                      onClick={() =>
                        changeQuantity(item, item.quantity + 1)
                      }
                    >
                      <Plus size={15} />
                    </button>

                  </div>

                  <strong>
                    ₹{Number(item.subtotal).toFixed(2)}
                  </strong>

                  <button
                    className="icon-button remove-item"
                    aria-label={`Remove ${item.name}`}
                    disabled={busy}
                    onClick={() => removeItem(item.id)}
                  >
                    <Trash2 size={19} />
                  </button>

                </article>

              ))}

            </div>

            <div className="cart-total">
              <span>Order Total</span>
              <strong>₹{Number(cart.total).toFixed(2)}</strong>
            </div>

            <form onSubmit={placeOrder}>

              <label>
                Delivery Address

                <textarea
                  rows={3}
                  value={address}
                  minLength={10}
                  maxLength={1000}
                  placeholder="Enter your complete delivery address"
                  onChange={event => setAddress(event.target.value)}
                  required
                  disabled={busy}
                />
              </label>

              <p className="checkout-note">
                Demo checkout. No online payment is collected.
                Orders from different farms are placed separately.
              </p>

              <button
                className="btn btn-primary full-width"
                disabled={busy || invalidItems}
                type="submit"
              >
                {busy ? 'Processing...' : 'Place Order'}
              </button>

            </form>

          </>

        )}

      </section>

    </div>

  )
}