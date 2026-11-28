export type Tab = 'plan' | 'simulate' | 'indoor' | 'community' | 'assistant'

export const TABS: Array<{ id: Tab; label: string }> = [
  { id: 'plan', label: 'Today' },
  { id: 'simulate', label: 'Simulator' },
  { id: 'indoor', label: 'Indoor' },
  { id: 'community', label: 'Community' },
  { id: 'assistant', label: 'Assistant' },
]
