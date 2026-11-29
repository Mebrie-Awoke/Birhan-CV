import { describe, expect, it } from 'vitest'
import { getApiError } from './apiErrors'

describe('getApiError', () => {
  it('does not expose server exception details', () => {
    expect(getApiError({
      response: {
        status: 500,
        data: { detail: 'Traceback: database password unavailable' },
      },
    })).toBe('Prospira is temporarily unavailable. Please try again in a few moments.')
  })

  it('explains duplicate email registration clearly', () => {
    expect(getApiError({
      response: {
        status: 400,
        data: { email: ['A user with this email already exists.'] },
      },
    })).toBe('Email address: An account with this email address already exists. Try signing in instead.')
  })

  it('provides a useful message when the API cannot be reached', () => {
    expect(getApiError({ code: 'ERR_NETWORK' })).toBe(
      'We could not connect to Prospira. Check your internet connection and try again.',
    )
  })

  it('explains when the free PDF export allowance is exhausted', () => {
    expect(getApiError({
      response: {
        status: 429,
        data: {
          code: 'free_tier_limit',
          detail: 'Your free PDF export has been used. Upgrade to Prospira Premium.',
        },
      },
    })).toBe('Your free PDF export has been used. Upgrade to Prospira Premium.')
  })

  it('keeps genuine request throttling separate from plan limits', () => {
    expect(getApiError({
      response: { status: 429, data: { detail: 'Internal rate limit metadata' } },
    })).toBe('You are making requests too quickly. Please wait a moment and try again.')
  })
})
