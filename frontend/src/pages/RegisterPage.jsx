import { useState } from 'react'
import { useAuth } from '@clerk/react'

import {
  Tractor,
  ShoppingBasket,
  ArrowRight,
  ArrowLeft,
  LoaderCircle,
  AlertCircle
} from 'lucide-react'

import {
  registerUser,
  getErrorMessage
} from '../services/api'

export default function RegisterPage({ onRegistered }) {

  const { getToken } = useAuth()

  const [role, setRole] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    farm_name: '',
    location: '',
    description: '',
    delivery_address: '',
    city: '',
    postal_code: ''
  })

  const updateField = (event) => {
    const { name, value } = event.target

    setForm(previous => ({
      ...previous,
      [name]: value
    }))

    setError('')
  }

  const selectRole = (selectedRole) => {
    setRole(selectedRole)
    setError('')
  }

  const handleSubmit = async (event) => {

    event.preventDefault()

    if (loading) return

    if (!role) {
      setError('Please select an account type.')
      return
    }

    setLoading(true)
    setError('')

    try {

      const payload = role === 'farmer'
        ? {
            role,
            farm_name: form.farm_name.trim(),
            location: form.location.trim(),
            description: form.description.trim()
          }
        : {
            role,
            delivery_address: form.delivery_address.trim(),
            city: form.city.trim(),
            postal_code: form.postal_code.trim()
          }

      const response = await registerUser(
        getToken,
        payload
      )

      if (!response.success) {
        throw new Error(
          response.error || 'Registration failed.'
        )
      }

      await onRegistered()

    } catch (error) {

      setError(getErrorMessage(error))

    } finally {

      setLoading(false)

    }
  }

  return (
    <main className="registration-page">

      <div className="registration-container">

        <div className="section-heading">

          <span className="eyebrow">
            Account setup
          </span>

          <h1>Welcome to Farmers Market!</h1>

          <p>
            Choose how you would like to use
            our marketplace.
          </p>

        </div>

        {!role && (

          <div className="role-grid">

            <button
              className="role-card"
              onClick={() => selectRole('farmer')}
            >

              <div className="role-icon">
                <Tractor size={42} />
              </div>

              <h2>I'm a Farmer</h2>

              <p>
                Sell your produce directly,
                manage inventory and grow
                your farm business.
              </p>

              <span className="role-link">
                Register as Farmer
                <ArrowRight size={18} />
              </span>

            </button>

            <button
              className="role-card"
              onClick={() => selectRole('consumer')}
            >

              <div className="role-icon consumer-icon">
                <ShoppingBasket size={42} />
              </div>

              <h2>I'm a Consumer</h2>

              <p>
                Discover fresh produce,
                compare prices and support
                local farmers.
              </p>

              <span className="role-link">
                Register as Consumer
                <ArrowRight size={18} />
              </span>

            </button>

          </div>

        )}

        {role && (

          <form
            className="registration-form"
            onSubmit={handleSubmit}
          >

            <button
              type="button"
              className="back-button"
              disabled={loading}
              onClick={() => selectRole('')}
            >
              <ArrowLeft size={18} />
              Change account type
            </button>

            <h2>
              {role === 'farmer'
                ? 'Farm Registration'
                : 'Consumer Registration'}
            </h2>

            <p className="form-description">
              Complete your profile to get started.
            </p>

            <fieldset
              disabled={loading}
              className="form-fields"
            >

              {role === 'farmer' ? (

                <>

                  <label>
                    Farm Name *

                    <input
                      name="farm_name"
                      value={form.farm_name}
                      onChange={updateField}
                      placeholder="Enter your farm name"
                      maxLength={150}
                      required
                    />
                  </label>

                  <label>
                    Farm Location *

                    <input
                      name="location"
                      value={form.location}
                      onChange={updateField}
                      placeholder="Village, district or city"
                      maxLength={200}
                      required
                    />
                  </label>

                  <label>
                    Farm Description

                    <textarea
                      name="description"
                      value={form.description}
                      onChange={updateField}
                      placeholder="Tell consumers about your farm"
                      maxLength={2000}
                      rows={4}
                    />
                  </label>

                </>

              ) : (

                <>

                  <label>
                    Delivery Address

                    <textarea
                      name="delivery_address"
                      value={form.delivery_address}
                      onChange={updateField}
                      placeholder="Enter your delivery address"
                      maxLength={500}
                      rows={3}
                    />
                  </label>

                  <label>
                    City

                    <input
                      name="city"
                      value={form.city}
                      onChange={updateField}
                      placeholder="Enter your city"
                      maxLength={100}
                    />
                  </label>

                  <label>
                    Postal Code

                    <input
                      name="postal_code"
                      value={form.postal_code}
                      onChange={updateField}
                      placeholder="Enter postal code"
                      maxLength={15}
                      inputMode="numeric"
                    />
                  </label>

                </>

              )}

            </fieldset>

            <div className="info-box">
              Your selected account type will remain
              fixed in this version of Farmers Market.
              Farmer registration does not constitute
              official farmer verification.
            </div>

            {error && (

              <div className="error-box" role="alert">
                <AlertCircle size={18} />
                {error}
              </div>

            )}

            <button
              type="submit"
              disabled={loading}
              className="btn btn-primary full-width"
            >

              {loading ? (

                <>
                  <LoaderCircle
                    size={20}
                    className="spinner"
                  />
                  Creating Account...
                </>

              ) : (

                <>
                  Complete Registration
                  <ArrowRight size={18} />
                </>

              )}

            </button>

          </form>

        )}

      </div>

    </main>
  )
}