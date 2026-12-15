import {
  useAuth,
  SignInButton,
  SignUpButton,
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

            <SignUpButton mode="modal">
              <button className="btn btn-primary">
                Get Started
              </button>
            </SignUpButton>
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