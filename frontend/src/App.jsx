import PriceForecast from './components/PriceForecast'
import { useState, useEffect, useCallback } from 'react'
import { useAuth } from '@clerk/react'

import {
  LoaderCircle,
  AlertCircle,
  RefreshCw
} from 'lucide-react'

import Navbar from './components/Navbar'
import LandingPage from './pages/LandingPage'
import RegisterPage from './pages/RegisterPage'
import FarmerDashboard from './pages/FarmerDashboard'
import ConsumerMarketplace from './pages/ConsumerMarketplace'

import {
  getCurrentUser,
  getErrorMessage
} from './services/api'

export default function App() {

  const {
    isLoaded,
    isSignedIn,
    userId,
    getToken
  } = useAuth()

  const [account, setAccount] = useState(null)
  const [restricted, setRestricted] = useState(null)
  const [error, setError] = useState('')

  const loadProfile = useCallback(async () => {

    if (!isSignedIn || !userId) return

    const requestedUser = userId

    setError('')

    try {

      const response = await getCurrentUser(getToken)

      if (!response.success) {
        throw new Error(
          response.error || 'Unable to load account.'
        )
      }

      setRestricted(null)
      setAccount({
        userId: requestedUser,
        registered: response.registered,
        profile: response.data
      })

    } catch (error) {

      if (error.response?.data?.code === 'approval_required') {
        setAccount(null)
        setRestricted(requestedUser)
      } else {
        setError(getErrorMessage(error))
      }

    }

  }, [isSignedIn, userId, getToken])

  useEffect(() => {

    if (!isLoaded) return

    if (!isSignedIn) {

      setAccount(null)
      setRestricted(null)
      setError('')

      return
    }

    loadProfile()

  }, [isLoaded, isSignedIn, loadProfile])

  const currentAccount =
    account?.userId === userId
      ? account
      : null

  const profile =
    isSignedIn ? currentAccount?.profile : null

  const loading =
    isLoaded && isSignedIn && !currentAccount && !error

  return (

    <div className="app">

      <Navbar profile={profile} />

      {!isLoaded ? <LandingPage /> : isSignedIn && restricted === userId ? (
        <LandingPage restricted onRetry={loadProfile} />
      ) : loading ? (

        <div className="loading-page">

          <LoaderCircle
            size={44}
            className="spinner"
          />

          <h3>Loading your marketplace...</h3>

        </div>

      ) : !isSignedIn ? (

        <LandingPage />

      ) : error ? (

        <div className="loading-page">

          <AlertCircle size={42} />

          <h3>Unable to load your account</h3>

          <p>{error}</p>

          <button
            className="btn btn-primary"
            onClick={loadProfile}
          >

            <RefreshCw size={18} />
            Try Again

          </button>

        </div>

      ) : !currentAccount?.registered ? (

        <RegisterPage
          key={userId}
          onRegistered={loadProfile}
        />

      ) : profile?.role === 'farmer' ? (

        <><FarmerDashboard profile={profile} /><PriceForecast key={userId} /></>

      ) : profile?.role === 'consumer' ? (

        <ConsumerMarketplace profile={profile} />

      ) : (

        <div className="loading-page">

          <AlertCircle size={42} />

          <h3>Unsupported account role</h3>

          <p>
            Your account role could not be identified.
          </p>

        </div>

      )}

    </div>

  )
}