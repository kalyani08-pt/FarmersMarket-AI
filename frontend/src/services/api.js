import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

export async function authenticatedRequest(getToken, config) {

  const token = await getToken()

  if (!token) {
    throw new Error('Please sign in again.')
  }

  const response = await api.request({
    ...config,
    headers: {
      ...config.headers,
      Authorization: `Bearer ${token}`
    }
  })

  return response.data
}

export function getCurrentUser(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/me'
  })
}

export function registerUser(getToken, data) {
  return authenticatedRequest(getToken, {
    method: 'POST',
    url: '/register',
    data
  })
}

export function getFarmerProfile(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/farmer/profile'
  })
}

export function getConsumerProfile(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/consumer/profile'
  })
}

export async function getCategories() {
  return (await api.get('/categories')).data
}

export async function getProducts(getToken, params = {}) {
  return authenticatedRequest(getToken, { method: 'GET', url: '/products', params })
}

export function getFarmerProducts(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/farmer/products'
  })
}

export function createProduct(getToken, data) {
  return authenticatedRequest(getToken, {
    method: 'POST',
    url: '/farmer/products',
    data
  })
}

export function updateProduct(getToken, id, data) {
  return authenticatedRequest(getToken, {
    method: 'PUT',
    url: `/farmer/products/${id}`,
    data
  })
}

export function updateProductStatus(getToken, id, is_active) {
  return authenticatedRequest(getToken, {
    method: 'PATCH',
    url: `/farmer/products/${id}/status`,
    data: { is_active }
  })
}

export function getFarmerStatistics(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/farmer/statistics'
  })
}

export function getErrorMessage(error) {
  return (
    error.response?.data?.error ||
    error.message ||
    'Something went wrong.'
  )
}

export default api

// ==========================================
// SHOPPING CART
// ==========================================

export function getCart(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/cart'
  })
}

export function addToCart(getToken, product_id, quantity = 1) {
  return authenticatedRequest(getToken, {
    method: 'POST',
    url: '/cart',
    data: { product_id, quantity }
  })
}

export function updateCartItem(getToken, id, quantity) {
  return authenticatedRequest(getToken, {
    method: 'PUT',
    url: `/cart/${id}`,
    data: { quantity }
  })
}

export function removeCartItem(getToken, id) {
  return authenticatedRequest(getToken, {
    method: 'DELETE',
    url: `/cart/${id}`
  })
}

export function checkout(getToken, delivery_address) {
  return authenticatedRequest(getToken, {
    method: 'POST',
    url: '/checkout',
    data: { delivery_address }
  })
}

// ==========================================
// ORDER MANAGEMENT
// ==========================================

export function getConsumerOrders(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/consumer/orders'
  })
}

export function getFarmerOrders(getToken) {
  return authenticatedRequest(getToken, {
    method: 'GET',
    url: '/farmer/orders'
  })
}

export function updateOrderStatus(getToken, id, status) {
  return authenticatedRequest(getToken, {
    method: 'PATCH',
    url: `/farmer/orders/${id}/status`,
    data: { status }
  })
}

export function cancelOrder(getToken, id) {
  return authenticatedRequest(getToken, {
    method: 'PATCH',
    url: `/consumer/orders/${id}/cancel`
  })
}