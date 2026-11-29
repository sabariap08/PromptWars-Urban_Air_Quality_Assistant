import { AppHeader } from './components/AppHeader'
import { AppNotices } from './components/AppNotices'
import { AppPanels } from './components/AppPanels'
import { OnboardingForm } from './features/onboarding/OnboardingForm'
import { useAppSession } from './hooks/useAppSession'
import { useSectionAnnouncements } from './hooks/useSectionAnnouncements'

/**
 * Root application shell handling onboarding, status messaging and tabbed panels.
 * @returns The app layout; API failures are surfaced as banners and loading is announced politely.
 */
export function App() {
  const {
    session,
    household,
    forecast,
    plan,
    status,
    tab,
    setTab,
    question,
    setQuestion,
    error,
    loading,
    handleCreated,
    handleReset,
    handleWhy,
    focusRequest,
  } = useAppSession()
  const ready = household !== null && session !== null
  useSectionAnnouncements({ ready, tab, focusRequest })

  return (
    <div className="app">
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>
      <AppHeader status={status} ready={ready} onReset={handleReset} />
      <AppNotices error={error} loading={loading} />

      {household && session ? (
        <AppPanels
          tab={tab}
          session={session}
          household={household}
          forecast={forecast}
          plan={plan}
          question={question}
          loading={loading}
          setTab={setTab}
          setQuestion={setQuestion}
          onWhy={handleWhy}
        />
      ) : (
        <main id="main-content" tabIndex={-1}>
          <OnboardingForm existing={null} onCreated={handleCreated} />
        </main>
      )}
    </div>
  )
}
