import { api } from './client'

export const authApi = {
  async login(credentials) {
    const { data } = await api.post('/token/', credentials)
    return data
  },
  async register(details) {
    const { data } = await api.post('/register/', details)
    return data
  },
  async requestPasswordReset(email) {
    const { data } = await api.post('/account/auth/password-reset/request/', { email })
    return data
  },
  async completePasswordReset(token, password) {
    const { data } = await api.post('/account/auth/password-reset/confirm/', { token, password })
    return data
  },
  async google(credential) {
    const { data } = await api.post('/auth/google/', { credential })
    return data
  },
}
