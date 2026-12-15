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
  Store,
  BarChart3
} from 'lucide-react'

export default function LandingPage() {

  return (
    <main className="landing-page">

      <section className="hero">

        <div className="hero-content">

          <div className="eyebrow">
            <Leaf size={16} />
            FarmersMarket • Local produce
          </div>

          <h1>
            Fresh from the farm.
            <br />
            <span>Fair for everyone.</span>
          </h1>

          <p className="hero-description">
            Shop by farm, compare prices by the kilo or litre, and order your weekly groceries directly from growers.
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

      </section>

      <section className="feature-section">

        <div className="section-heading">

          <span className="eyebrow">
            Our marketplace
          </span>

          <h2>
            From field to kitchen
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
              Compare historical onion prices with one-month-ahead forecasts.
            </p>

          </article>

        </div>

      </section>

      <section className="benefits-section">

        <div className="benefit">
          <Store size={24} />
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
          Fresh produce. Local farms. Transparent prices.
        </p>

      </footer>

    </main>
  )
}