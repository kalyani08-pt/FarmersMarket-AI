import { Search, SlidersHorizontal } from 'lucide-react'

export default function MarketplaceFilters({
  filters,
  categories,
  onChange,
  onSearch
}) {
  function update(event) {
    const { name, value } = event.target

    onChange(previous => ({
      ...previous,
      [name]: value
    }))
  }

  return (
    <form
      className="marketplace-filters"
      onSubmit={event => {
        event.preventDefault()
        onSearch()
      }}
    >

      <div className="search-field">
        <Search size={20} />

        <input
          name="search"
          aria-label="Search products"
          placeholder="Search products, farms or locations..."
          value={filters.search}
          onChange={update}
        />
      </div>

      <select
        name="category"
        aria-label="Filter by category"
        value={filters.category}
        onChange={update}
      >
        <option value="">All Categories</option>

        {categories.map(category => (
          <option
            key={category.id}
            value={category.id}
          >
            {category.name}
          </option>
        ))}
      </select>

      <select
        name="sort"
        aria-label="Sort products"
        value={filters.sort}
        onChange={update}
      >
        <option value="newest">Newest First</option>
        <option value="price_low">Price: Low to High</option>
        <option value="price_high">Price: High to Low</option>
        <option value="name">Name: A–Z</option>
      </select>

      <button className="btn btn-primary" type="submit">
        <SlidersHorizontal size={17} />
        Apply
      </button>

    </form>
  )
}