import {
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

import Showcase from '../components/Showcase'

export default function LandingPage({restricted = false, onRetry}) {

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
            Browse a sample market and explore Pune wholesale forecasts. Only approved members can trade.
          </p>

          <div className="hero-actions">

            <a href="#showcase" className="btn btn-primary btn-large">
              Explore demo <ArrowRight size={19} />
            </a>
            {restricted ? <button className="btn btn-outline" onClick={onRetry}>Check approval</button> :
              <SignInButton mode="modal">
                <button className="btn btn-outline btn-large">Member sign in</button>
              </SignInButton>}

          </div>

        </div>

      </section>

      <Showcase restricted={restricted} />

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
              Compare 7-day and 30-day estimates with past wholesale prices.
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