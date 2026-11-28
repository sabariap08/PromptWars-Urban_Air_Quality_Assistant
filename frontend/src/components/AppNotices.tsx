import { Banner } from './Banner'

type Props = { error: string; loading: boolean }

/**
 * Renders the fixed disclaimer plus dynamic error and loading notices.
 * @param error - Error banner text, shown only when non-empty.
 * @param loading - Whether plan data is being fetched.
 * @returns A disclaimer banner, an optional error banner, and a polite loading announcement.
 */
export function AppNotices({ error, loading }: Props) {
  return (
    <>
      <Banner title="Decision support, not medical advice" tone="info">
        This app uses modeled outdoor data and stated assumptions. It does not diagnose conditions,
        measure indoor air, or promise health outcomes.
      </Banner>
      <div aria-live="polite" className="sr-only">
        {loading ? 'Loading plan data' : ''}
      </div>
      {error ? (
        <Banner title="Something needs attention" tone="warning">
          {error}
        </Banner>
      ) : null}
    </>
  )
}
