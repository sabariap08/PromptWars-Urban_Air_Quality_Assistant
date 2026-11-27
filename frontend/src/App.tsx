import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, createPlan, getForecast, getHousehold, getStatus } from './api/client'
import { Banner } from './components/Banner'
import { AssistantView } from './features/assistant/AssistantView'
import { CommunityView } from './features/community/CommunityView'
import { IndoorView } from './features/indoor/IndoorView'
import { OnboardingForm } from './features/onboarding/OnboardingForm'
import { PlanView } from './features/plan/PlanView'
import { SimulatorView } from './features/simulate/SimulatorView'
import { useSession } from './hooks/useSession'
import type { Forecast, Household, Plan, Recommendation, Status } from './types/api'

type Tab = 'plan' | 'simulate' | 'indoor' | 'community' | 'assistant'

const TABS: Array<{ id: Tab; label: string }> = [
  { id: 'plan', label: 'Today' },
  { id: 'simulate', label: 'Simulator' },
  { id: 'indoor', label: 'Indoor' },
  { id: 'community', label: 'Community' },
  { id: 'assistant', label: 'Assistant' },
]

export function App() {
  const { session, save, clear } = useSession()
  const [household, setHousehold] = useState<Household | null>(null)
  const [forecast, setForecast] = useState<Forecast | null>(null)
  const [plan, setPlan] = useState<Plan | null>(null)
  const [status, setStatus] = useState<Status | null>(null)
  const [tab, setTab] = useState<Tab>('plan')
  const [question, setQuestion] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const loadedKey = useRef<string | null>(null)
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([])

  useEffect(() => {
    getStatus().then(setStatus).catch(() => setStatus(null))
  }, [])

  const loadFor = useCallback(async (id: string, token: string) => {
    setLoading(true)
    setError('')
    try {
      const loaded = await getHousehold(id, token)
      setHousehold({ ...loaded, token })
      const [loadedForecast, loadedPlan] = await Promise.all([
        getForecast(loaded.location.lat, loaded.location.lon),
        createPlan(id, token),
      ])
      setForecast(loadedForecast)
      setPlan(loadedPlan)
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'Could not load this household.')
      setHousehold(null)
      setPlan(null)
      setForecast(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!session) { loadedKey.current = null; return }
    const key = `${session.id}:${session.token}`
    if (loadedKey.current === key) return
    loadedKey.current = key
    void loadFor(session.id, session.token)
  }, [session, loadFor])

  function handleCreated(created: Household) {
    if (!created.token) { setError('The service did not return an access token. Please try again.'); return }
    save({ id: created.id, token: created.token })
    loadedKey.current = null
  }

  function handleReset() {
    clear(); setHousehold(null); setForecast(null); setPlan(null); setTab('plan'); setQuestion(''); loadedKey.current = null
  }

  function handleWhy(item: Recommendation) {
    setQuestion(`Why this recommendation? ${item.action}`)
    setTab('assistant')
  }

  function onTabKeyDown(event: React.KeyboardEvent<HTMLButtonElement>, index: number) {
    if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return
    event.preventDefault()
    const dir = event.key === 'ArrowRight' ? 1 : -1
    const next = (index + dir + TABS.length) % TABS.length
    setTab(TABS[next].id)
    tabRefs.current[next]?.focus()
  }

  const ready = household !== null && session !== null

  return (
    <div className="app">
      <a href="#main-content" className="skip-link">Skip to content</a>
      <header className="topbar">
        <div>
          <h1>Urban Air Quality Assistant</h1>
          <p>Household decisions for winter smog, with ranges and evidence.</p>
        </div>
        <div className="row">
          {status?.demo_mode ? <span className="pill pill--warning">demo mode</span> : null}
          {status?.ai === 'fallback' ? <span className="pill">no AI configured</span> : null}
          {ready ? <button type="button" onClick={handleReset}>New household</button> : null}
        </div>
      </header>

      <Banner title="Decision support, not medical advice" tone="info">
        This app uses modeled outdoor data and stated assumptions. It does not diagnose conditions,
        measure indoor air, or promise health outcomes.
      </Banner>

      <div aria-live="polite" className="sr-only">{loading ? 'Loading plan data' : ''}</div>
      {error ? <Banner title="Something needs attention" tone="warning">{error}</Banner> : null}

      {!ready ? (
        <main id="main-content" tabIndex={-1}>
          <OnboardingForm existing={null} onCreated={handleCreated} />
        </main>
      ) : (
        <>
          <nav className="tabs" aria-label="Sections" role="tablist">
            {TABS.map((item, index) => (
              <button
                key={item.id}
                ref={(el) => { tabRefs.current[index] = el }}
                id={`tab-${item.id}`}
                type="button"
                role="tab"
                aria-selected={tab === item.id}
                aria-controls={`panel-${item.id}`}
                tabIndex={tab === item.id ? 0 : -1}
                className={tab === item.id ? 'active' : ''}
                onClick={() => setTab(item.id)}
                onKeyDown={(e) => onTabKeyDown(e, index)}
              >
                {item.label}
              </button>
            ))}
          </nav>
          <main id="main-content" tabIndex={-1}>
            {loading ? <p className="muted" role="status" aria-live="polite">Building a fresh plan from the latest forecast...</p> : null}
            <section id="panel-plan" role="tabpanel" aria-labelledby="tab-plan" hidden={tab !== 'plan'}>
              {plan ? <PlanView plan={plan} forecast={forecast} household={household} onWhy={handleWhy} /> : null}
            </section>
            <section id="panel-simulate" role="tabpanel" aria-labelledby="tab-simulate" hidden={tab !== 'simulate'}>
              <SimulatorView householdId={session.id} token={session.token} routines={household.routines} />
            </section>
            <section id="panel-indoor" role="tabpanel" aria-labelledby="tab-indoor" hidden={tab !== 'indoor'}>
              <IndoorView household={household} />
            </section>
            <section id="panel-community" role="tabpanel" aria-labelledby="tab-community" hidden={tab !== 'community'}>
              <CommunityView householdId={session.id} token={session.token} householdCode={household.community_code} />
            </section>
            <section id="panel-assistant" role="tabpanel" aria-labelledby="tab-assistant" hidden={tab !== 'assistant'}>
              <AssistantView householdId={session.id} token={session.token} question={question} onQuestionChange={setQuestion} />
            </section>
          </main>
        </>
      )}
    </div>
  )
}
