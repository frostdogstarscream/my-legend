import { describe, expect, it } from 'vitest'
import { choicesToReset, nextChoice } from '../src/utils/interactive-playback'
import type { InteractiveChoice } from '../src/types/interactive'

const choice = (id: string, at_frame: number): InteractiveChoice => ({
  id, at_frame, prompt: id, options: [],
})

describe('interactive playback', () => {
  it('opens a choice once the frame enters its window', () => {
    const choices = [choice('c1', 1000)]
    expect(nextChoice(choices, new Set(), 999, 400)).toBeUndefined()
    expect(nextChoice(choices, new Set(), 1000, 400)?.id).toBe('c1')
    expect(nextChoice(choices, new Set(), 1399, 400)?.id).toBe('c1')
    expect(nextChoice(choices, new Set(), 1400, 400)).toBeUndefined()
  })

  it('never reopens a resolved choice', () => {
    const choices = [choice('c1', 1000)]
    expect(nextChoice(choices, new Set(['c1']), 1100, 400)).toBeUndefined()
  })

  it('skips a passed window and opens the next one', () => {
    const choices = [choice('c1', 1000), choice('c2', 5000)]
    expect(nextChoice(choices, new Set(), 4000, 400)).toBeUndefined()
    expect(nextChoice(choices, new Set(), 5000, 400)?.id).toBe('c2')
  })

  it('resets only choices after the new position', () => {
    const choices = [choice('c1', 1000), choice('c2', 5000)]
    expect(choicesToReset(choices, 0)).toEqual(['c1', 'c2'])
    expect(choicesToReset(choices, 2000)).toEqual(['c2'])
    expect(choicesToReset(choices, 6000)).toEqual([])
  })
})
