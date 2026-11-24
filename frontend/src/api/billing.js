import { api } from './client'

export const billingApi = {
  async getSubscription() {
    const { data } = await api.get('/billing/subscription/')
    return data
  },
  async submitManualPayment(payload) {
    const { data } = await api.post('/billing/manual-payment/', payload, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return data
  },
}
