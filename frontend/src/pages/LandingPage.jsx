import {
  SignUpButton,
  SignInButton
} from '@clerk/react'

import {
  Sprout,
  ShoppingBasket,
  TrendingUp,
  Tractor,
  ArrowRight,
  Leaf,
  Users,
  BarChart3
} from 'lucide-react'

export default function LandingPage() {

  return (
    <main className="landing-page">

      <section className="hero">

        <div className="hero-content">

          <div className="eyebrow">
            <Leaf size={16} />
            A smarter agricultural marketplace
          </div>

          <h1>
            Fresh from the farm.
            <br />
            <span>Fair for everyone.</span>
          </h1>

          <p className="hero-description">
            Connecting local farmers directly with
            consumers through transparent pricing,
            fresh produce and intelligent agricultural
            insights.
          </p>

          <div className="hero-actions">

            <SignUpButton mode="modal">

              <button className="btn btn-primary btn-large">
                Join Marketplace
                <ArrowRight size={19} />
              </button>

            </SignUpButton>

            <SignInButton mode="modal">

              <button className="btn btn-outline btn-large">
                Sign In
              </button>

            </SignInButton>

          </div>

        </div>

        <div className="hero-visual">

          <div className="hero-illustration">
            <Sprout size={120} strokeWidth={1.2} />
          </div>

          <div className="floating-card">
            <Tractor size={24} />
            <div>
              <strong>Local Farmers</strong>
              <small>Direct connections</small>
            </div>
          </div>

          <div className="floating-card">
            <ShoppingBasket size={24} />
            <div>
              <strong>Fresh Produce</strong>
              <small>Transparent pricing</small>
            </div>
          </div>

        </div>

      </section>

      <section className="feature-section">

        <div className="section-heading">

          <span className="eyebrow">
            Our marketplace
          </span>

          <h2>
            Designed for both sides of the market
          </h2>

        </div>

        <div className="feature-grid">

          <article className="feature-card">

            <div className="feature-icon">
              <Tractor size={28} />
            </div>

            <h3>For Farmers</h3>

            <p>
              List your agricultural produce,
              manage inventory and connect directly
              with consumers.
            </p>

          </article>

          <article className="feature-card">

            <div className="feature-icon">
              <ShoppingBasket size={28} />
            </div>

            <h3>For Consumers</h3>

            <p>
              Discover local produce, compare prices
              and order directly from farmers.
            </p>

          </article>

          <article className="feature-card">

            <div className="feature-icon">
              <TrendingUp size={28} />
            </div>

            <h3>Price Intelligence</h3>

            <p>
              Planned machine learning forecasts
              and agricultural market insights.
            </p>

          </article>

        </div>

      </section>

      <section className="benefits-section">

        <div className="benefit">
          <Users size={24} />
          Direct farmer-consumer connections
        </div>

        <div className="benefit">
          <Sprout size={24} />
          Support local agriculture
        </div>

        <div className="benefit">
          <BarChart3 size={24} />
          Data-driven decision making
        </div>

      </section>

      <footer className="footer">

        <strong>Farmers Market</strong>

        <p>
          Connecting farms, communities and technology.
        </p>

      </footer>

    </main>
  )
}