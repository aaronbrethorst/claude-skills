import './App.css'

const features = [
  { icon: '🚀', tag: 'SPEED', title: 'Blazing Fast Performance', body: 'Experience lightning-fast task management powered by modern React hooks and an optimized virtual DOM.' },
  { icon: '✨', tag: 'AI-READY', title: 'Smart Workflows', body: 'Unleash intuitive workflows that seamlessly adapt to the way your team works.' },
  { icon: '🔒', tag: 'PRIVACY', title: '100% Client-Side', body: 'All tasks are processed locally in your browser using localStorage. No backend required.' },
  { icon: '📊', tag: 'INSIGHTS', title: 'Powerful Analytics', body: 'Unlock actionable insights and transform the way you understand your productivity.' },
  { icon: '🤝', tag: 'TEAMS', title: 'Seamless Collaboration', body: 'Empower your team to streamline communication and elevate every project.' },
  { icon: '💡', tag: 'PRO TIP', title: 'Effortless Organization', body: "It's not just a todo list — it's your productivity command center." },
]

const plans = [
  { name: 'Free', price: '$0', per: '/mo', items: ['Up to 3 projects', '100 tasks', 'Single device'], cta: 'Get Started Free 🎉' },
  { name: 'Pro', price: '$8', per: '/mo', items: ['Unlimited projects', 'Due dates & reminders', 'Sync across devices', 'Priority support'], cta: 'Unlock Pro ⚡', popular: true },
  { name: 'Team', price: '$12', per: '/user/mo', items: ['Everything in Pro', 'Shared projects', 'Assign tasks', 'Admin controls'], cta: 'Empower Your Team 🚀' },
]

export default function App() {
  return (
    <div className="page">
      <div className="aurora aurora-1" />
      <div className="aurora aurora-2" />
      <nav className="nav glass">
        <div className="logo">✅ Punchlist <span className="pill verified">VERIFIED</span></div>
        <div className="links">
          <a href="#features">✨ Features</a>
          <a href="#pricing">💎 Pricing</a>
          <a href="#login">🔑 Log in</a>
        </div>
        <div className="status"><span className="dot" /> ALL SYSTEMS OPERATIONAL</div>
      </nav>

      <header className="hero">
        <div className="eyebrow">// 01 — NEXT-GENERATION TASK MANAGEMENT · V2.0 LIVE</div>
        <h1>Supercharge Your Productivity with <span className="grad">Punchlist</span></h1>
        <p className="sub">Experience the power of task management with our cutting-edge, intuitive interface. Welcome to the future of getting things done. ✨</p>
        <div className="cta-row">
          <button className="btn primary">🚀 Start Your Journey</button>
          <button className="btn ghost glass">▶ Watch Demo</button>
        </div>
        <p className="trust">Trusted by 10,000+ teams worldwide · ⭐⭐⭐⭐⭐ 4.9/5</p>
      </header>

      <section id="features" className="section">
        <div className="eyebrow">// 02 — FEATURES · 6 MODULES ACTIVE</div>
        <h2>Everything You Need to <span className="grad">Unleash</span> Your Potential</h2>
        <div className="grid">
          {features.map((f) => (
            <div className="card glass" key={f.title}>
              <div className="fingernail">{f.tag}</div>
              <div className="inner-card">
                <div className="icon">{f.icon}</div>
                <h3>{f.title}</h3>
                <p>{f.body}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section id="pricing" className="section">
        <div className="eyebrow">// 03 — PRICING · SIMPLE, TRANSPARENT</div>
        <h2>Plans That <span className="grad">Scale</span> With You</h2>
        <div className="grid">
          {plans.map((p) => (
            <div className={'card glass' + (p.popular ? ' popular' : '')} key={p.name}>
              {p.popular && <div className="fingernail hot">🔥 MOST POPULAR</div>}
              <div className="inner-card">
                <h3>{p.name}</h3>
                <div className="price">{p.price}<span>{p.per}</span></div>
                <ul>{p.items.map((i) => <li key={i}>✅ {i}</li>)}</ul>
                <button className="btn primary">{p.cta}</button>
              </div>
            </div>
          ))}
        </div>
      </section>

      <footer className="footer">
        <div className="eyebrow">// SYSTEM STATUS: OPTIMAL</div>
        <p>Built with ❤️ using React + Vite. 100% client-side. No mocks, real components.</p>
        <p>© 2026 Punchlist. Elevate your everyday.</p>
      </footer>
    </div>
  )
}
