import { Sprout, MapPin, Package, ShoppingCart, Edit } from 'lucide-react'

export default function ProductCard({
  product,
  farmer = false,
  onEdit,
  onToggle,
  onAddToCart,
  busy = false
}) {
  const stock = Number(product.stock_quantity)
  const available = stock > 0 && product.is_active !== false

  return (
    <article className="product-card">

      <div className="product-image">
        <Sprout size={65} strokeWidth={1.3} />

        {product.image_url && (
          <img
            src={product.image_url}
            alt={product.name}
            loading="lazy"
            referrerPolicy="no-referrer"
            onError={event => {
              event.currentTarget.style.display = 'none'
            }}
          />
        )}

        <span className="product-category">
          {product.category_name}
        </span>
      </div>

      <div className="product-content">

        <h3>{product.name}</h3>

        <p className="product-description">
          {product.description || 'Fresh farm produce'}
        </p>

        {!farmer && (
          <div className="farmer-details">
            <strong>{product.farm_name}</strong>
            <span>
              <MapPin size={14} />
              {product.location}
            </span>
          </div>
        )}

        <div className="product-price">
          ₹{Number(product.unit_price).toFixed(2)}
          <small> / {product.unit}</small>
        </div>

        <div className="stock-information">
          <Package size={16} />
          {stock} {product.unit} available
        </div>

        <span className={
          !available
            ? 'stock-badge stock-out'
            : stock <= 5
              ? 'stock-badge stock-low'
              : 'stock-badge stock-available'
        }>
          {product.is_active === false
            ? 'Inactive'
            : stock === 0
              ? 'Out of Stock'
              : stock <= 5
                ? 'Low Stock'
                : 'In Stock'}
        </span>

        {farmer ? (
          <div className="product-actions">

            <button
              className="btn btn-outline"
              disabled={busy}
              onClick={() => onEdit(product)}
            >
              <Edit size={16} />
              Edit
            </button>

            <button
              className="btn btn-outline"
              disabled={busy}
              onClick={() => onToggle(product)}
            >
              {product.is_active
                ? 'Deactivate'
                : 'Activate'}
            </button>

          </div>
        ) : (
          <button
            className="btn btn-primary full-width"
            disabled={!available || !onAddToCart || busy}
            onClick={() => onAddToCart?.(product)}
          >
            <ShoppingCart size={18} />
            {!available
              ? 'Unavailable'
              : onAddToCart
                ? 'Add to Cart'
                : 'Cart Coming Soon'}
          </button>
        )}

      </div>

    </article>
  )
}