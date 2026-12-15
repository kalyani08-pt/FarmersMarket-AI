import { useState } from 'react'
import { X, Save, LoaderCircle } from 'lucide-react'

const units = [
  'kg',
  'gram',
  'litre',
  'piece',
  'dozen',
  'bunch'
]

export default function ProductForm({
  product,
  categories,
  onSave,
  onClose,
  saving,
  error
}) {
  const [form, setForm] = useState({
    name: product?.name || '',
    description: product?.description || '',
    category_id: product?.category_id || '',
    unit_price: product?.unit_price ?? '',
    stock_quantity: product?.stock_quantity ?? '',
    unit: product?.unit || 'kg',
    image_url: product?.image_url || ''
  })

  function updateField(event) {
    const { name, value } = event.target

    setForm(previous => ({
      ...previous,
      [name]: value
    }))
  }

  function submit(event) {
    event.preventDefault()

    if (saving) return

    onSave({
      ...form,
      name: form.name.trim(),
      description: form.description.trim(),
      image_url: form.image_url.trim(),
      category_id: Number(form.category_id),
      stock_quantity: Number(form.stock_quantity)
    })
  }

  return (
    <div className="market-modal-backdrop">

      <section
        className="market-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="product-form-title"
      >

        <div className="market-section-header">

          <h2 id="product-form-title">
            {product ? 'Edit Product' : 'Add New Product'}
          </h2>

          <button
            className="icon-button"
            aria-label="Close product form"
            disabled={saving}
            onClick={onClose}
          >
            <X size={24} />
          </button>

        </div>

        <form onSubmit={submit}>

          <fieldset
            className="form-fields"
            disabled={saving}
          >

            <label>
              Product Name *

              <input
                name="name"
                value={form.name}
                onChange={updateField}
                maxLength={150}
                placeholder="e.g. Fresh Tomatoes"
                required
              />
            </label>

            <label>
              Category *

              <select
                name="category_id"
                value={form.category_id}
                onChange={updateField}
                required
              >
                <option value="">Select category</option>

                {categories.map(category => (
                  <option
                    key={category.id}
                    value={category.id}
                  >
                    {category.name}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Description

              <textarea
                name="description"
                value={form.description}
                onChange={updateField}
                rows={3}
                maxLength={2000}
                placeholder="Describe your produce"
              />
            </label>

            <div className="form-row">

              <label>
                Price (₹) *

                <input
                  type="number"
                  name="unit_price"
                  min="0.01"
                  max="999999.99"
                  step="0.01"
                  value={form.unit_price}
                  onChange={updateField}
                  required
                />
              </label>

              <label>
                Unit

                <select
                  name="unit"
                  value={form.unit}
                  onChange={updateField}
                >
                  {units.map(unit => (
                    <option key={unit} value={unit}>
                      {unit}
                    </option>
                  ))}
                </select>
              </label>

            </div>

            <label>
              Available Stock *

              <input
                type="number"
                name="stock_quantity"
                min="0"
                max="1000000"
                step="1"
                value={form.stock_quantity}
                onChange={updateField}
                required
              />
            </label>

            <label>
              Product Image URL (optional)

              <input
                type="url"
                name="image_url"
                value={form.image_url}
                onChange={updateField}
                placeholder="https://..."
                maxLength={2000}
                pattern="https://.+"
              />
            </label>

          </fieldset>

          {error && (
            <div className="error-box" role="alert">
              {error}
            </div>
          )}

          <button
            className="btn btn-primary full-width"
            disabled={saving}
            type="submit"
          >
            {saving
              ? <LoaderCircle className="spinner" size={18} />
              : <Save size={18} />}

            {saving ? 'Saving...' : 'Save Product'}
          </button>

        </form>

      </section>

    </div>
  )
}