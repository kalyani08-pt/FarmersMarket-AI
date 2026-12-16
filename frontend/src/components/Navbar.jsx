import {
  useAuth,
  SignInButton,
  UserButton
} from '@clerk/react'

import { Sprout } from 'lucide-react'

export default function Navbar({ profile }) {

  const { isLoaded, isSignedIn } = useAuth()

  return (
    <header className="navbar">

      <a className="brand" href="/">

        <div className="brand-icon">
          <Sprout size={27} />
        </div>

        <div>
          <span className="brand-name">
            Farmers<span>Market</span>
          </span>

          <small className="brand-tagline">
            Farm fresh. Fair trade.
          </small>
        </div>

      </a>

      <nav className="nav-actions">

        {isLoaded && !isSignedIn && (
          <>
            <SignInButton mode="modal">
              <button className="btn btn-outline">
                Sign In
              </button>
            </SignInButton>

            <a href="#access" className="btn btn-primary">Access</a>
          </>
        )}

        {isLoaded && isSignedIn && (
          <>
            {profile?.role && (
              <span className="role-badge">
                {profile.role === 'farmer'
                  ? 'Farmer Account'
                  : 'Consumer Account'}
              </span>
            )}

            <UserButton />
          </>
        )}

      </nav>

    </header>
  )
}